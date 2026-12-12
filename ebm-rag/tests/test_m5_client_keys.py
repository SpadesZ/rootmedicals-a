# 模組定位: Round 2 M5-6 回歸測試（審查 F5）：具名、可撤銷 client key；稽核記錄 client 身分；
#   瀏覽器不再把主金鑰放進 JS 可讀 cookie（改用伺服器簽發的 HttpOnly session cookie）。
# 主要責任: 只透過 ApiKeyAuthMiddleware 的公開 HTTP 行為測試（POST /auth/session、帶金鑰 / cookie 的請求），
#   並以 repo 內管理工具 tools/rootmedicals_client_keys.py 建立 / 撤銷 client。
# 安全邊界: 金鑰皆為測試時隨機產生；登錄檔在暫存目錄。
# ----------------------------------------------------------------------------------------------------

import asyncio
import importlib.util
import json
import pathlib
import secrets
import sys
import tempfile
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = EBM_RAG_ROOT.parent
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.common import query_audit, service_auth as sa  # noqa: E402

KEY_ENV = "EBM_RAG_API_KEY"
PUBLIC = (sa.PublicRoute("/api/v1/rag/health"),)
COOKIE_PATHS = ("/outputs/",)


def _tool():
    spec = importlib.util.spec_from_file_location("rm_client_keys", REPO_ROOT / "tools/rootmedicals_client_keys.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _call(env, method, path, headers=None):
    """Run one request through the middleware. The inner app echoes the client identity it was given."""
    seen = {}

    async def inner(scope, receive, send):
        state = scope.get("state") or {}
        seen["state_client"] = state.get("rootmedicals_client_id") if isinstance(state, dict) else None
        record = query_audit.build_query_audit_record(
            query_id="q-1", ebm_hits={"status": "ok", "light_color": "yellow"}, llm_calls=[],
            latency_ms=1.0, retrieved_chunk_count=0, demo_synthetic_fallback=False, environ=env,
        )
        seen["audit_client"] = record.get("client_id")
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    mw = sa.ApiKeyAuthMiddleware(inner, key_env=KEY_ENV, public_routes=PUBLIC, cookie_paths=COOKIE_PATHS,
                                 environ=env)
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    raw = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()]
    asyncio.run(mw({"type": "http", "method": method, "path": path, "headers": raw, "scheme": "http"},
                   receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    resp_headers = [(k.decode("latin-1").lower(), v.decode("latin-1")) for k, v in start.get("headers", [])]
    body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return start["status"], resp_headers, body, seen


def _session_cookie(resp_headers):
    for name, value in resp_headers:
        if name == "set-cookie" and value.startswith(sa.session_cookie_name(KEY_ENV) + "="):
            return value
    return None


class NamedClientKeyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.registry = str(pathlib.Path(self.tmp.name) / "client_keys.json")
        self.master = secrets.token_urlsafe(32)
        self.env = {KEY_ENV: self.master, "ROOTMEDICALS_CLIENT_KEYS_FILE": self.registry}
        self.tool = _tool()
        self.ward_key = self.tool.add(self.registry, "ward-3-workstation", [KEY_ENV])
        self.other_service_key = self.tool.add(self.registry, "llmxx-only", ["LLMXX_SERVER_API_KEY"])

    def test_named_key_is_accepted_and_identified(self):
        status, _h, _b, seen = _call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.ward_key})
        self.assertEqual(status, 200)
        self.assertEqual(seen["state_client"], "ward-3-workstation")

    def test_audit_record_names_the_client(self):
        _s, _h, _b, seen = _call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.ward_key})
        self.assertEqual(seen.get("audit_client"), "ward-3-workstation")
        _s, _h, _b, seen = _call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.master})
        self.assertEqual(seen.get("audit_client"), "service-master-key")

    def test_registry_stores_only_fingerprints(self):
        text = pathlib.Path(self.registry).read_text(encoding="utf-8")
        self.assertNotIn(self.ward_key, text)
        self.assertEqual(pathlib.Path(self.registry).stat().st_mode & 0o077, 0)

    def test_revocation_takes_effect_without_restart(self):
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.ward_key})[0], 200)
        self.tool.revoke(self.registry, "ward-3-workstation")
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.ward_key})[0], 401)
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.master})[0], 200)

    def test_key_for_another_service_is_rejected(self):
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.other_service_key})[0], 401)

    def test_malformed_registry_fails_closed(self):
        pathlib.Path(self.registry).write_text("{not json", encoding="utf-8")
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"X-API-Key": self.ward_key})[0], 401)


class BrowserSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.registry = str(pathlib.Path(self.tmp.name) / "client_keys.json")
        self.master = secrets.token_urlsafe(32)
        self.env = {KEY_ENV: self.master, "ROOTMEDICALS_CLIENT_KEYS_FILE": self.registry}
        self.tool = _tool()
        self.ward_key = self.tool.add(self.registry, "ward-3-workstation", [KEY_ENV])

    def _login(self, key):
        status, headers, body, _seen = _call(self.env, "POST", "/auth/session", {"X-API-Key": key})
        return status, _session_cookie(headers), body

    def _token(self):
        _status, cookie, _body = self._login(self.ward_key)
        self.assertIsNotNone(cookie, "POST /auth/session must issue an rm_session cookie")
        return cookie.split(";")[0]

    def test_legacy_js_readable_key_cookie_is_rejected(self):
        for path in ("/outputs/RM_ABCDEF12/crop/a.png", "/api/v1/history"):
            with self.subTest(path=path):
                status = _call(self.env, "GET", path, {"Cookie": f"rm_api_key={self.master}"})[0]
                self.assertEqual(status, 401)

    def test_session_endpoint_sets_httponly_strict_cookie_without_the_key(self):
        status, cookie, body = self._login(self.ward_key)
        self.assertEqual(status, 200, body)
        self.assertIsNotNone(cookie)
        attrs = [part.strip().lower() for part in cookie.split(";")]
        self.assertIn("httponly", attrs)
        self.assertIn("samesite=strict", attrs)
        self.assertNotIn(self.ward_key, cookie)
        self.assertNotIn(self.master, cookie)
        self.assertEqual(json.loads(body)["client_id"], "ward-3-workstation")

    def test_session_cookie_needs_csrf_header_except_image_gets(self):
        token = self._token()
        with_header = {"Cookie": token, "X-RM-Session": "1"}
        status, _h, _b, seen = _call(self.env, "POST", "/api/v1/rag/check", with_header)
        self.assertEqual(status, 200)
        self.assertEqual(seen.get("audit_client"), "ward-3-workstation")
        self.assertEqual(_call(self.env, "POST", "/api/v1/rag/check", {"Cookie": token})[0], 401)
        self.assertEqual(_call(self.env, "GET", "/outputs/RM_ABCDEF12/crop/a.png", {"Cookie": token})[0], 200)

    def test_session_dies_with_client_revocation_and_tampering(self):
        token = self._token()
        name, value = token.split("=", 1)
        tampered = f"{name}={value[:-2]}{'AA' if not value.endswith('AA') else 'BB'}"
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"Cookie": tampered, "X-RM-Session": "1"})[0], 401)
        self.tool.revoke(self.registry, "ward-3-workstation")
        self.assertEqual(_call(self.env, "GET", "/api/v1/history", {"Cookie": token, "X-RM-Session": "1"})[0], 401)

    def test_session_endpoint_rejects_bad_keys(self):
        self.assertEqual(self._login("x" * 40)[0], 401)
        self.assertIsNone(self._login("x" * 40)[1])


class FetchWrapperTests(unittest.TestCase):
    def test_wrapper_never_stores_the_key_in_browser_storage(self):
        for rel in ("ebm-rag/app/static/js/auth_fetch.js", "llmxx-server/static/js/auth_fetch.js",
                    "llmebm/app/static/js/auth_fetch.js"):
            source = (REPO_ROOT / rel).read_text(encoding="utf-8")
            code = "\n".join(line for line in source.splitlines() if not line.strip().startswith("*"))
            with self.subTest(file=rel):
                self.assertNotIn("document.cookie", code)
                self.assertNotIn("sessionStorage", code)
                self.assertNotIn("localStorage", code)
                self.assertIn("/auth/session", code)


if __name__ == "__main__":
    unittest.main()
