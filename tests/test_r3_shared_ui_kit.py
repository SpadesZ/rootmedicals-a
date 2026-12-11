# 模組定位: Round 3 Fix-3 前端共用規則的回歸測試（跨 ebm-rag、llmebm、llmxx-server）。
# 主要責任: 1. 共用檔（rm_ui.css/js、auth_fetch.js、security_headers.py）三份內容相同。
#   2. 燈號與文字色票對比 >= 4.5:1（白底與各自淡色底）。
#   3. 前端不使用瀏覽器原生 prompt / confirm / alert（改用頁內對話框）。
#   4. 模板沒有 inline <script> 或 on*= 事件屬性（CSP script-src 'self' 會擋掉）。
#   5. 三個服務都掛上 SecurityHeadersMiddleware；llmebm 的 500 不回傳例外原文。
# 呼叫來源: python -m pytest tests
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import asyncio
import json
import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SERVICES = {
    "ebm-rag": {"static": REPO_ROOT / "ebm-rag/app/static", "templates": REPO_ROOT / "ebm-rag/app/template",
                "headers": REPO_ROOT / "ebm-rag/rag_core/common/security_headers.py"},
    "llmebm": {"static": REPO_ROOT / "llmebm/app/static", "templates": REPO_ROOT / "llmebm/app/templates",
               "headers": REPO_ROOT / "llmebm/app/security_headers.py"},
    "llmxx-server": {"static": REPO_ROOT / "llmxx-server/static", "templates": REPO_ROOT / "llmxx-server/static",
                     "headers": REPO_ROOT / "llmxx-server/server_app/infra/security_headers.py"},
}
SHARED = ("css/rm_ui.css", "js/rm_ui.js", "js/auth_fetch.js")


def _luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    channels = [int(value[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float:
    high, low = sorted((_luminance(foreground), _luminance(background)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def _strip_js_comments(source: str) -> str:
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return "\n".join(line for line in source.splitlines() if not line.strip().startswith("//"))


class SharedUiKitTests(unittest.TestCase):
    def test_shared_files_are_identical_in_every_service(self):
        for rel in SHARED:
            copies = {name: (cfg["static"] / rel).read_bytes() for name, cfg in SERVICES.items()}
            with self.subTest(file=rel):
                self.assertEqual(len(set(copies.values())), 1, f"{rel} differs between services")
        headers = {name: cfg["headers"].read_bytes() for name, cfg in SERVICES.items()}
        self.assertEqual(len(set(headers.values())), 1, "security_headers.py differs between services")

    def test_light_and_text_colours_meet_wcag_aa(self):
        css = (SERVICES["llmxx-server"]["static"] / "css/rm_ui.css").read_text(encoding="utf-8")
        tokens = dict(re.findall(r"--(rm-[a-z-]+):\s*(#[0-9a-fA-F]{6})", css))
        for name in ("green", "yellow", "orange", "gray"):
            for background in ("#ffffff", tokens[f"rm-{name}-tint"]):
                with self.subTest(light=name, background=background):
                    self.assertGreaterEqual(contrast(tokens[f"rm-{name}"], background), 4.5)
        for name in ("rm-text", "rm-text-muted", "rm-danger", "rm-brand"):
            with self.subTest(token=name):
                self.assertGreaterEqual(contrast(tokens[name], "#ffffff"), 4.5)
                self.assertGreaterEqual(contrast(tokens[name], tokens["rm-surface-alt"]), 4.5)
        self.assertGreaterEqual(contrast(tokens["rm-focus"], "#ffffff"), 3.0, "focus ring needs 3:1 (WCAG 1.4.11)")

    def test_no_native_browser_dialogs(self):
        pattern = re.compile(r"(?<![\w.])(?:window\.)?(prompt|confirm|alert)\s*\(")
        offenders = []
        for name, cfg in SERVICES.items():
            for path in sorted((cfg["static"] / "js").glob("*.js")):
                code = _strip_js_comments(path.read_text(encoding="utf-8"))
                for match in pattern.finditer(code):
                    offenders.append(f"{name}/{path.name}: {match.group(0)}")
        self.assertEqual(offenders, [], "use RMUI.confirm / RMUI.promptText / RMUI.notify instead of native dialogs")

    def test_templates_have_no_inline_script_or_event_handlers(self):
        offenders = []
        for name, cfg in SERVICES.items():
            for path in sorted(cfg["templates"].glob("*.html")):
                html = path.read_text(encoding="utf-8")
                for match in re.finditer(r"<script(?![^>]*\ssrc=)[^>]*>", html):
                    offenders.append(f"{name}/{path.name}: inline {match.group(0)}")
                for match in re.finditer(r"<[a-zA-Z][^>]*\s(on[a-z]+)\s*=", html):
                    offenders.append(f"{name}/{path.name}: {match.group(1)}=")
        self.assertEqual(offenders, [], "CSP script-src 'self' blocks inline scripts and handlers")

    def test_sign_in_never_uses_window_prompt_or_browser_storage(self):
        code = _strip_js_comments((SERVICES["llmebm"]["static"] / "js/auth_fetch.js").read_text(encoding="utf-8"))
        self.assertNotIn("prompt(", code)
        self.assertIn('type: "password"', code)
        for storage in ("localStorage", "sessionStorage", "document.cookie"):
            self.assertNotIn(storage, code)

    def test_upload_log_writes_text_not_html(self):
        code = (SERVICES["ebm-rag"]["static"] / "js/index.js").read_text(encoding="utf-8")
        log_body = code[code.index("const log = ("):code.index("const clearLog")]
        self.assertNotIn("insertAdjacentHTML", log_body)
        self.assertNotIn("innerHTML", log_body)
        self.assertIn("textContent", log_body)

    def test_every_service_registers_the_security_headers_middleware(self):
        sources = {
            "ebm-rag": REPO_ROOT / "ebm-rag/main_rag.py",
            "llmebm": REPO_ROOT / "llmebm/main_ebm.py",
            "llmxx-server": REPO_ROOT / "llmxx-server/server_app/api/main.py",
        }
        for name, path in sources.items():
            with self.subTest(service=name):
                self.assertIn("app.add_middleware(SecurityHeadersMiddleware)", path.read_text(encoding="utf-8"))

    def test_security_headers_middleware_sets_csp_on_any_response(self):
        sys.path.insert(0, str(REPO_ROOT / "llmxx-server"))
        from server_app.infra.security_headers import SecurityHeadersMiddleware

        async def inner(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/html")]})
            await send({"type": "http.response.body", "body": b"ok"})

        sent = []

        async def send(message):
            sent.append(message)

        async def receive():
            return {"type": "http.request", "body": b""}

        asyncio.run(SecurityHeadersMiddleware(inner)({"type": "http", "method": "GET", "path": "/", "headers": []},
                                                     receive, send))
        headers = {k.decode().lower(): v.decode() for k, v in sent[0]["headers"]}
        self.assertIn("default-src 'self'", headers["content-security-policy"])
        self.assertIn("object-src 'none'", headers["content-security-policy"])
        self.assertEqual(headers["x-frame-options"], "DENY")


class LlmebmErrorTextTests(unittest.TestCase):
    def test_500_handler_does_not_return_the_exception_text(self):
        sys.path.insert(0, str(REPO_ROOT / "llmebm"))
        try:
            import main_ebm
        except Exception as exc:  # noqa: BLE001
            self.skipTest(f"main_ebm import failed: {exc}")
        request = type("FakeRequest", (), {"url": type("FakeUrl", (), {"path": "/api/v1/x"})()})()
        response = asyncio.run(main_ebm.internal_server_error_handler(request, RuntimeError("sqlite3 at /srv/secret/db")))
        body = json.loads(response.body)
        self.assertNotIn("secret", json.dumps(body, ensure_ascii=False))
        self.assertEqual(response.status_code, 500)


if __name__ == "__main__":
    unittest.main()
