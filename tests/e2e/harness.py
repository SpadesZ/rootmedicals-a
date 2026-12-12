"""Browser e2e harness: start the three real services with fakes, and pick a Selenium driver from the environment.

模組定位: e2e 測試與截圖腳本共用的啟動工具。
主要責任:
  1. start_stack()：找空的 port，用 launch_service.py 啟動 ebm-rag、llmebm、llmxx-server 子行程，等 health 回應。
  2. make_driver()：ROOTMEDICALS_E2E_BROWSER=chrome（CI，GitHub runner 內建 Chrome）或 webkitgtk（本機，xvfb-run）。
  3. install_error_hooks()/collected_errors()：收集 window.onerror、unhandledrejection、console.error。
  4. run_axe()：用暫存資料夾裡從 npm 官方 registry 安裝的 axe-core（固定 4.14.1）掃描目前頁面（不 commit 進 repo）。
輸入契約: 金鑰都是測試內產生的合成值；不讀 .env、不連外部 LLM。
錯誤收集的限制: Chrome 用 CDP 在頁面 script 之前裝 hook，並讀瀏覽器 log（javascript / console-api / security 來源，
  以及 5xx 的 network 失敗）；WebKitGTK 沒有對應 API，只能在 load 之後裝 hook，所以載入當下的錯誤只有 CI 的 Chrome 抓得到。
維護提醒: 新增服務時，同步 SERVICES 與 launch_service.BUILDERS。
版本: v0.3（2026-12-12 Round 3 Fix-4：llmxx-server 多兩把具名工作站金鑰（WARD_KEYS，審查 r3a H1 的跨 client 測試）；
  seed_intake 可指定金鑰；set_viewport 在 WebKitGTK 視窗不能再縮時改用 CSS 寬度模擬（審查 L7））
  v0.2（2026-12-12 Round 3 Fix-3：審查 WIP 後修正——seed 回傳伺服器 session id、Chrome 用 runner 內建
  chromedriver、axe 版本固定、服務啟動失敗時印出 log、Chrome log 只把 JS／CSP／5xx 當錯誤）
  v0.1（2026-12-11 建立，WIP 未審查）
"""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
LAUNCHER = HERE / "launch_service.py"
SERVICES = ("ebm-rag", "llmebm", "llmxx-server")
HEALTH = {"ebm-rag": "/api/v1/rag/health", "llmebm": "/api/health", "llmxx-server": "/api/health"}
KEYS = {
    "EBM_RAG_API_KEY": "synthetic-e2e-ebm-rag-key-000000",
    "LLMEBM_API_KEY": "synthetic-e2e-llmebm-key-0000000",
    "LLMXX_SERVER_API_KEY": "synthetic-e2e-llmxx-key-00000000",
}
SERVICE_KEY = {"ebm-rag": "EBM_RAG_API_KEY", "llmebm": "LLMEBM_API_KEY", "llmxx-server": "LLMXX_SERVER_API_KEY"}
# Fix-4 H1：兩個工作站各有自己的具名 llmxx-server 金鑰（合成值）；session 只屬於送出它的那把金鑰。
WARD_KEYS = {"e2e-ward-a": "synthetic-e2e-ward-a-key-0000000", "e2e-ward-b": "synthetic-e2e-ward-b-key-0000000"}


_TAKEN_PORTS: set[int] = set()


def free_port() -> int:
    # ROOTMEDICALS_E2E_PORT_RANGE="18410-18499"（Fix 6）：共用機器上每個 agent 有自己的 port 範圍；沒設時讓 OS 挑。
    port_range = os.environ.get("ROOTMEDICALS_E2E_PORT_RANGE", "").strip()
    if port_range:
        low, high = (int(part) for part in port_range.split("-", 1))
        for port in range(low, high + 1):
            if port in _TAKEN_PORTS:
                continue
            with contextlib.closing(socket.socket()) as sock:
                try:
                    sock.bind(("127.0.0.1", port))
                except OSError:
                    continue
            _TAKEN_PORTS.add(port)
            return port
        raise RuntimeError(f"no free port in ROOTMEDICALS_E2E_PORT_RANGE={port_range}")
    with contextlib.closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _wait(url: str, proc: subprocess.Popen, timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"service exited early ({proc.returncode}) while waiting for {url}")
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status < 500:
                    return
        except Exception:  # noqa: BLE001 - not up yet
            time.sleep(0.3)
    raise RuntimeError(f"timed out waiting for {url}")


class Stack:
    def __init__(self, root: pathlib.Path):
        self.root = root
        self.ports = {name: free_port() for name in SERVICES}
        self.procs: dict[str, subprocess.Popen] = {}

    def url(self, service: str, path: str = "/") -> str:
        return f"http://127.0.0.1:{self.ports[service]}{path}"

    def start(self) -> "Stack":
        env = dict(os.environ)
        env.update(KEYS)
        env.update({
            "ROOTMEDICALS_ENV": "vm",
            "ROOTMEDICALS_AUTH_DEV_BYPASS": "",
            "EBM_RAG_BASE_URL": self.url("ebm-rag", ""),
            "LLMXX_RAG_CHECK_URL": self.url("ebm-rag", "/api/v1/rag/check"),
            "LLMXX_PATIENT_HMAC_KEY": "synthetic-e2e-hmac-key-0000000000",
            "PYTHONUNBUFFERED": "1",
            "ROOTMEDICALS_CLIENT_KEYS_FILE": str(self._write_client_keys()),
        })
        self._env = env
        for name in SERVICES:
            self._spawn(name)
        try:
            for name in SERVICES:
                _wait(self.url(name, HEALTH[name]), self.procs[name])
        except RuntimeError as exc:
            self.stop()
            raise RuntimeError(f"{exc}\n{self.logs()}") from exc
        return self

    def _write_client_keys(self) -> pathlib.Path:
        import hashlib

        path = self.root / "client_keys.json"
        entries = [{"client_id": cid, "sha256": hashlib.sha256(key.encode()).hexdigest(),
                    "services": ["LLMXX_SERVER_API_KEY"], "revoked": False} for cid, key in WARD_KEYS.items()]
        path.write_text(json.dumps({"clients": entries}), encoding="utf-8")
        return path

    def _spawn(self, name: str) -> None:
        log = open(self.root / f"{name}.log", "a", encoding="utf-8")
        self.procs[name] = subprocess.Popen(
            [sys.executable, str(LAUNCHER), name, str(self.ports[name]), str(self.root / name)],
            env=self._env, stdout=log, stderr=subprocess.STDOUT,
        )

    def stop_service(self, name: str) -> None:
        """Take one service down (to show the 'service unavailable' states); start_service() brings it back."""
        proc = self.procs[name]
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()

    def start_service(self, name: str) -> None:
        self._spawn(name)
        _wait(self.url(name, HEALTH[name]), self.procs[name])

    def logs(self, tail: int = 60) -> str:
        parts = []
        for name in SERVICES:
            path = self.root / f"{name}.log"
            if path.exists():
                lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[-tail:]
                parts.append(f"--- {name}.log (last {len(lines)} lines) ---\n" + "\n".join(lines))
        return "\n".join(parts)

    def stop(self) -> None:
        for proc in self.procs.values():
            proc.terminate()
        for proc in self.procs.values():
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()

    def post_json(self, service: str, path: str, body: dict, key: str | None = None) -> dict:
        req = urllib.request.Request(self.url(service, path), data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json",
                                              "X-API-Key": key or KEYS[SERVICE_KEY[service]]})
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def seed_intake(self, case: dict, key: str | None = None) -> dict:
        """POST a synthetic intake; the server assigns its own session id (returned as session_id).
        key: a WARD_KEYS value to send it as that workstation (default: the service master key)."""
        result = self.post_json("llmxx-server", "/api/intake", case, key=key)
        assert result.get("ok") and result.get("session_id"), f"intake failed: {result.get('status')} {result.get('error_code')}"
        return result


def synthetic_intake(session_id: str, *, dx: str, icd: str, tx: str, s: str, o: str = "") -> dict:
    return {
        "schema_version": "llmxx-client-local-ocr.v0.1", "session_id": session_id, "source": "e2e", "input_origin": "e2e",
        "patient_uid": "SYNTHETIC-0001", "icd10_code": icd,
        "soap": {"S": s, "O": o, "A": dx, "P": tx},
    }


AF_BLEEDING_CASE = dict(dx="Atrial fibrillation", icd="I48.91", tx="Start apixaban 5 mg bid",
                        s="Palpitations. Active gastrointestinal bleeding, melena since yesterday.")
AR_CASE = dict(dx="Allergic rhinitis", icd="J30.9", tx="Intranasal corticosteroid spray daily", s="Sneezing, rhinorrhea for 3 weeks.")


# ---------------------------------------------------------------------------------------------
def browser_name() -> str:
    return (os.environ.get("ROOTMEDICALS_E2E_BROWSER") or "webkitgtk").strip().lower()


def browser_available() -> bool:
    name = browser_name()
    if name == "chrome":
        return bool(shutil.which("google-chrome") or shutil.which("chrome") or shutil.which("chromium"))
    return bool(shutil.which("WebKitWebDriver")) and bool(os.environ.get("DISPLAY"))


def make_driver(width: int = 1280, height: int = 800):
    from selenium import webdriver

    if browser_name() == "chrome":
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument(f"--window-size={width},{height}")
        options.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        # The GitHub ubuntu image ships a matching chromedriver in $CHROMEWEBDRIVER; use it instead of letting
        # Selenium Manager download one.
        bundled = pathlib.Path(os.environ.get("CHROMEWEBDRIVER", "")) / "chromedriver"
        service = webdriver.ChromeService(executable_path=str(bundled)) if bundled.is_file() else None
        driver = webdriver.Chrome(options=options, service=service)
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {"source": ERROR_HOOK})
    else:
        options = webdriver.WebKitGTKOptions()
        # MiniBrowser's toolbar keeps a normal window at least 447 px wide; full-screen mode has no toolbar,
        # so set_window_size() then gives an exact 390 px CSS viewport.
        binary = os.environ.get("ROOTMEDICALS_WEBKIT_BINARY") or next(
            (str(p) for p in sorted(pathlib.Path("/usr/lib").glob("*/webkit2gtk-4.*/MiniBrowser"))), "")
        if binary:
            options.binary_location = binary
            options.add_argument("--automation")
            options.add_argument("--full-screen")
        driver = webdriver.WebKitGTK(options=options)
    set_viewport(driver, width, height)
    return driver


def set_viewport(driver, width: int, height: int) -> None:
    driver.set_window_size(width, height)
    # Window chrome differs per browser; adjust so the CSS viewport is exactly width x height.
    for _ in range(2):
        inner = driver.execute_script("return [window.innerWidth, window.innerHeight]")
        dw, dh = width - inner[0], height - inner[1]
        if not dw and not dh:
            return
        size = driver.get_window_size()
        target = (max(width, size["width"] + dw), max(height, size["height"] + dh))
        try:
            driver.set_window_size(*target)
        except Exception:  # noqa: BLE001 - review r3a L7: WebKitGTK sometimes rejects a resize mid-layout
            time.sleep(0.3)
            driver.set_window_size(width, height)


ERROR_HOOK = """
if (!window.__rmErrors) {
  window.__rmErrors = [];
  window.addEventListener('error', function (e) { window.__rmErrors.push('error: ' + (e.message || e.type)); });
  window.addEventListener('unhandledrejection', function (e) {
    window.__rmErrors.push('unhandledrejection: ' + String(e.reason && (e.reason.message || e.reason)));
  });
  var original = console.error;
  console.error = function () {
    window.__rmErrors.push('console.error: ' + Array.prototype.map.call(arguments, String).join(' '));
    return original.apply(console, arguments);
  };
}
"""


def install_error_hooks(driver) -> None:
    """Chrome: make_driver() already registered the hook to run before page scripts on every document, so this only
    covers a page opened before that. WebKitGTK: no such API, so the hook goes in right after load."""
    driver.execute_script(ERROR_HOOK)


def _chrome_problem(entry: dict) -> bool:
    """JS exceptions, console.error and CSP violations count; a network 4xx (401 before sign-in, a missing
    favicon) is expected behaviour, but a 5xx is a server failure and counts."""
    if entry.get("level") != "SEVERE":
        return False
    if entry.get("source") == "network":
        return "status of 5" in str(entry.get("message"))
    return True


def collected_errors(driver) -> list[str]:
    errors = list(driver.execute_script("return window.__rmErrors || []") or [])
    if browser_name() == "chrome":
        with contextlib.suppress(Exception):
            errors += [f"{entry.get('source')}: {entry['message']}" for entry in driver.get_log("browser")
                       if _chrome_problem(entry)]
    return errors


def clear_errors(driver) -> None:
    """Drop errors collected so far (page hook and Chrome's log buffer), so the next check sees only new ones."""
    driver.execute_script("if (window.__rmErrors) window.__rmErrors.length = 0;")
    if browser_name() == "chrome":
        with contextlib.suppress(Exception):
            driver.get_log("browser")


def axe_source() -> str | None:
    """axe-core from the official npm registry, installed into a temp dir (never committed)."""
    explicit = os.environ.get("ROOTMEDICALS_AXE_JS")
    if explicit and pathlib.Path(explicit).exists():
        return pathlib.Path(explicit).read_text(encoding="utf-8")
    cache = pathlib.Path(tempfile.gettempdir()) / "rootmedicals-axe"
    target = cache / "node_modules" / "axe-core" / "axe.min.js"
    if not target.exists():
        npm = shutil.which("npm")
        if not npm:
            return None
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run([npm, "install", "--prefix", str(cache), "--no-save", "--registry", "https://registry.npmjs.org/",
                        "axe-core@4.14.1"], check=False, capture_output=True, timeout=300)
    return target.read_text(encoding="utf-8") if target.exists() else None


def run_axe(driver, source: str) -> list[dict]:
    driver.execute_script(source)
    result = driver.execute_async_script(
        "var done = arguments[arguments.length - 1];"
        "axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']}})"
        ".then(function (r) { done(r.violations.map(function (v) { return {id: v.id, impact: v.impact,"
        " help: v.help, nodes: v.nodes.slice(0, 5).map(function (n) { return n.target.join(' '); })}; })); })"
        ".catch(function (e) { done([{id: 'axe-error', impact: 'critical', help: String(e), nodes: []}]); });"
    )
    return [v for v in result if v.get("impact") in {"critical", "serious"}]
