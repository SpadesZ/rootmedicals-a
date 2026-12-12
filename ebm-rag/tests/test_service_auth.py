# 模組定位: M0-1 回歸測試 — ebm-rag API key 驗證（預設拒絕、fail closed、常數時間比對、dev bypass 條件）。
# 主要責任: 以純 ASGI 呼叫驗證 middleware 行為，並以 AST 盤點 main_rag/lava/core5 全部路由的保護狀態。
# 呼叫來源: pytest（不需 FastAPI；本機與 CI 皆可跑）。
# 輸入契約: 只使用假的 ASGI app 與測試用金鑰，不接觸真實服務或 secret。
# 輸出契約: 任一受保護路由在無金鑰時可被存取即失敗。
# 安全邊界: 測試金鑰為隨機產生，不寫入任何檔案。
# 維護提醒: 新增公開路由時必須同時更新 EXPECTED_PUBLIC 與 main_rag.EBM_RAG_PUBLIC_ROUTES。
# ----------------------------------------------------------------------------------------------------

import ast
import asyncio
import pathlib
import re
import secrets
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.common import service_auth as sa  # noqa: E402

KEY_ENV = "EBM_RAG_API_KEY"


def _run(middleware, method="GET", path="/", headers=None, scope_type="http"):
    sent = []
    reached = []

    async def inner_app(scope, receive, send):
        reached.append(scope["path"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware.app = inner_app

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    raw_headers = [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()]
    scope = {"type": scope_type, "method": method, "path": path, "headers": raw_headers}
    asyncio.run(middleware(scope, receive, send))
    status = next((m.get("status") for m in sent if m.get("type") == "http.response.start"), None)
    return status, bool(reached), sent


def _main_rag_public_routes():
    tree = ast.parse((EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "EBM_RAG_PUBLIC_ROUTES" for t in node.targets
        ):
            routes = []
            for call in node.value.elts:
                args = [ast.literal_eval(a) for a in call.args]
                kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
                routes.append(sa.PublicRoute(*args, **kwargs))
            return tuple(routes)
    raise AssertionError("main_rag.py must define EBM_RAG_PUBLIC_ROUTES")


def _main_rag_cookie_paths():
    tree = ast.parse((EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "EBM_RAG_COOKIE_AUTH_PATHS" for t in node.targets
        ):
            return tuple(ast.literal_eval(node.value))
    return ()


_ROUTE_RE = re.compile(r'@(?:app|router)\.(get|post|put|patch|delete)\(\s*"([^"]+)"')
_PREFIX_RE = re.compile(r'APIRouter\(\s*prefix="([^"]+)"')


def route_inventory():
    """Every (METHOD, full path) declared by the ebm-rag FastAPI app."""
    inventory = []
    for rel in ("main_rag.py", "lava/api_router.py", "rag_core/core5_api/router.py"):
        text = (EBM_RAG_ROOT / rel).read_text(encoding="utf-8")
        prefix_match = _PREFIX_RE.search(text)
        prefix = prefix_match.group(1) if prefix_match else ""
        for method, path in _ROUTE_RE.findall(text):
            inventory.append((method.upper(), prefix + path))
    return inventory


EXPECTED_PUBLIC = {
    ("GET", "/api/v1/rag/health"),
    ("GET", "/api/lava/health"),
    ("GET", "/"),
    ("GET", "/admin"),
    ("GET", "/lava"),
}


class EvaluateApiKeyTests(unittest.TestCase):
    def test_no_key_configured_fails_closed_with_503(self):
        decision = sa.evaluate_api_key("anything", configured=None, dev_bypass=False)
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.status_code, 503)

    def test_wrong_or_missing_key_is_401(self):
        key = secrets.token_urlsafe(32)
        self.assertEqual(sa.evaluate_api_key(None, configured=key, dev_bypass=False).status_code, 401)
        self.assertEqual(sa.evaluate_api_key("", configured=key, dev_bypass=False).status_code, 401)
        self.assertEqual(sa.evaluate_api_key(key + "x", configured=key, dev_bypass=False).status_code, 401)
        self.assertTrue(sa.evaluate_api_key(key, configured=key, dev_bypass=False).allowed)

    def test_configured_key_is_enforced_even_with_dev_bypass(self):
        key = secrets.token_urlsafe(32)
        self.assertEqual(sa.evaluate_api_key(None, configured=key, dev_bypass=True).status_code, 401)

    def test_weak_or_placeholder_keys_count_as_unconfigured(self):
        self.assertIsNone(sa.configured_api_key(KEY_ENV, {KEY_ENV: "short"}))
        self.assertIsNone(sa.configured_api_key(KEY_ENV, {KEY_ENV: "replace-with-a-long-random-local-secret"}))
        self.assertIsNone(sa.configured_api_key(KEY_ENV, {}))
        key = secrets.token_urlsafe(32)
        self.assertEqual(sa.configured_api_key(KEY_ENV, {KEY_ENV: f"  {key}  "}), key)

    def test_dev_bypass_requires_flag_and_dev_environment(self):
        self.assertFalse(sa.dev_bypass_enabled({}))
        self.assertFalse(sa.dev_bypass_enabled({sa.DEV_BYPASS_ENV: "1"}))
        self.assertFalse(sa.dev_bypass_enabled({sa.DEV_BYPASS_ENV: "1", sa.ENVIRONMENT_ENV: "vm"}))
        self.assertFalse(sa.dev_bypass_enabled({sa.DEV_BYPASS_ENV: "1", sa.ENVIRONMENT_ENV: "production"}))
        self.assertFalse(sa.dev_bypass_enabled({sa.DEV_BYPASS_ENV: "0", sa.ENVIRONMENT_ENV: "local"}))
        self.assertTrue(sa.dev_bypass_enabled({sa.DEV_BYPASS_ENV: "true", sa.ENVIRONMENT_ENV: "local"}))

    def test_compare_uses_hmac_compare_digest(self):
        source = (EBM_RAG_ROOT / "rag_core/common/service_auth.py").read_text(encoding="utf-8")
        self.assertIn("hmac.compare_digest", source)
        self.assertNotRegex(source, r"provided\s*==\s*configured")


class MiddlewareTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.public = _main_rag_public_routes()

    def _mw(self, environ):
        return sa.ApiKeyAuthMiddleware(
            None, key_env=KEY_ENV, public_routes=self.public,
            cookie_paths=_main_rag_cookie_paths(), service_name="test", environ=environ,
        )

    def test_protected_route_without_key_configuration_returns_503(self):
        status, reached, _ = _run(self._mw({}), "DELETE", "/api/v1/paper/RM_ABCDEF12")
        self.assertEqual(status, 503)
        self.assertFalse(reached)

    def test_protected_route_without_header_returns_401(self):
        status, reached, sent = _run(self._mw({KEY_ENV: self.key}), "POST", "/api/v1/upload")
        self.assertEqual(status, 401)
        self.assertFalse(reached)
        start = next(m for m in sent if m["type"] == "http.response.start")
        self.assertIn((b"www-authenticate", b'ApiKey header="X-API-Key"'), start["headers"])
        body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
        self.assertNotIn(self.key.encode(), body)

    def test_protected_route_with_correct_header_passes(self):
        status, reached, _ = _run(
            self._mw({KEY_ENV: self.key}), "POST", "/api/v1/upload", headers={"X-API-Key": self.key}
        )
        self.assertEqual(status, 200)
        self.assertTrue(reached)

    def test_health_is_public_even_without_configuration(self):
        status, reached, _ = _run(self._mw({}), "GET", "/api/v1/rag/health")
        self.assertEqual(status, 200)
        self.assertTrue(reached)

    def test_public_rule_is_method_scoped(self):
        status, reached, _ = _run(self._mw({KEY_ENV: self.key}), "POST", "/api/v1/rag/health")
        self.assertEqual(status, 401)
        self.assertFalse(reached)

    def test_dot_segments_never_match_public_prefix(self):
        for path in ("/static/../api/v1/history", "/static//x", "/static/..", "/static/a\\b"):
            status, reached, _ = _run(self._mw({KEY_ENV: self.key}), "GET", path)
            self.assertEqual(status, 401, path)
            self.assertFalse(reached, path)

    def test_openapi_and_docs_are_protected(self):
        for path in ("/docs", "/openapi.json", "/redoc"):
            status, reached, _ = _run(self._mw({KEY_ENV: self.key}), "GET", path)
            self.assertEqual(status, 401, path)

    def test_session_cookie_accepted_only_for_get_under_outputs(self):
        # Round 2 M5-6（審查 F5）：原本這裡鎖住「JS 可讀的 rm_api_key cookie 直接放主金鑰」的行為，
        # 那正是審查指出的問題。現在 raw key cookie 一律拒絕；<img> 載入改用伺服器簽發的 HttpOnly session
        # cookie，而且同樣只限 /outputs/ 底下的 GET（其他路徑需另帶 X-RM-Session header）。
        env = {KEY_ENV: self.key}
        mw = self._mw(env)
        legacy = {"Cookie": f"{sa.API_KEY_COOKIE}={self.key}"}
        self.assertEqual(_run(mw, "GET", "/outputs/RM_ABCDEF12/crop/a.png", headers=legacy)[0], 401)
        token = sa.issue_session_token(sa.MASTER_CLIENT_ID, key_env=KEY_ENV, environ=env)
        cookie = {"Cookie": f"{sa.session_cookie_name(KEY_ENV)}={token}"}
        self.assertEqual(_run(mw, "GET", "/outputs/RM_ABCDEF12/crop/a.png", headers=cookie)[0], 200)
        self.assertEqual(_run(mw, "GET", "/api/v1/history", headers=cookie)[0], 401)
        self.assertEqual(_run(mw, "DELETE", "/outputs/RM_ABCDEF12/x", headers=cookie)[0], 401)
        self.assertEqual(_run(mw, "GET", "/outputs/RM_ABCDEF12/crop/a.png")[0], 401)

    def test_dev_bypass_allows_and_does_not_apply_in_vm(self):
        dev = {sa.DEV_BYPASS_ENV: "1", sa.ENVIRONMENT_ENV: "local"}
        self.assertEqual(_run(self._mw(dev), "GET", "/api/v1/history")[0], 200)
        vm = {sa.DEV_BYPASS_ENV: "1", sa.ENVIRONMENT_ENV: "vm"}
        self.assertEqual(_run(self._mw(vm), "GET", "/api/v1/history")[0], 503)

    def test_websocket_without_key_is_closed(self):
        _, reached, sent = _run(self._mw({KEY_ENV: self.key}), "GET", "/ws", scope_type="websocket")
        self.assertFalse(reached)
        self.assertEqual(sent[0]["type"], "websocket.close")

    def test_lifespan_passes_through(self):
        reached = []

        async def inner(scope, receive, send):
            reached.append(scope["type"])

        mw = self._mw({})
        mw.app = inner
        asyncio.run(mw({"type": "lifespan"}, None, None))
        self.assertEqual(reached, ["lifespan"])


class RouteInventoryTests(unittest.TestCase):
    def test_main_rag_installs_auth_middleware(self):
        source = (EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8")
        self.assertRegex(source, r"app\.add_middleware\(\s*ApiKeyAuthMiddleware")
        self.assertIn('key_env=EBM_RAG_API_KEY_ENV', source)

    def test_every_non_health_route_requires_a_key(self):
        public = _main_rag_public_routes()
        inventory = route_inventory()
        self.assertGreater(len(inventory), 30)
        for method, path in inventory:
            concrete = re.sub(r"\{[^}]+\}", "RM_ABCDEF12", path)
            with self.subTest(route=f"{method} {path}"):
                expected_public = (method, path) in EXPECTED_PUBLIC
                self.assertEqual(sa.is_public_route(method, concrete, public), expected_public)

    def test_admin_upload_index_delete_retrieval_routes_are_in_inventory(self):
        inventory = set(route_inventory())
        for route in (
            ("POST", "/api/v1/upload"),
            ("DELETE", "/api/v1/paper/{paper_id}"),
            ("POST", "/api/v1/rag/index/{paper_id}"),
            ("GET", "/api/v1/rag/retrieval/{query_id}"),
            ("POST", "/api/lava/connections"),
            ("DELETE", "/api/lava/connections/{connection_id}"),
            ("PUT", "/api/lava/bindings/{task_id}"),
        ):
            self.assertIn(route, inventory)


if __name__ == "__main__":
    unittest.main()
