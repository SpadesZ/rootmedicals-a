# 模組定位: M4-6 llmebm 端點 X-API-Key 驗證的回歸測試。
# 主要責任: 鎖定 Medpilot 查詢、source-details、搜尋、user-state 更新四個路由都掛了
#   require_llmebm_api_key，且依 Phase 0 規則 fail closed（未設定 503、缺/錯 401、正確 200）。
# 輸入契約: main_ebm.py 需要 jinja2 才能 import，所以路由接線以 AST 檢查；
#   dependency 本身用最小 FastAPI app + TestClient 實測。
# 安全邊界: 金鑰為測試時產生的隨機值；不連網。
# ----------------------------------------------------------------------------------------------------

import ast
import os
import pathlib
import secrets
import sys
import unittest
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

LLMEBM_ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = LLMEBM_ROOT.parent
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from fastapi import Depends  # noqa: E402

from app.endpoint_auth import LLMEBM_API_KEY_ENV, install_api_key_error_handler, require_llmebm_api_key  # noqa: E402

PROTECTED = {
    ("post", "/api/v1/medpilot/query"),
    ("post", "/api/v1/topic/{topic_name}/content/{slot_id}/source-details"),
    ("get", "/api/v1/search"),
    ("put", "/api/v1/topic/{topic_name}/user-state"),
}
AUTH_ENV_KEYS = (LLMEBM_API_KEY_ENV, "ROOTMEDICALS_AUTH_DEV_BYPASS", "ROOTMEDICALS_ENV")


def _app():
    app = FastAPI()
    install_api_key_error_handler(app)

    @app.post("/api/v1/medpilot/query", dependencies=[Depends(require_llmebm_api_key)])
    async def medpilot():
        return {"status": "success"}

    @app.get("/api/v1/search", dependencies=[Depends(require_llmebm_api_key)])
    async def search():
        return {"status": "success"}

    return app


def _env(**values):
    base = {k: v for k, v in os.environ.items() if k not in AUTH_ENV_KEYS}
    base.update(values)
    return patch.dict(os.environ, base, clear=True)


class DependencyBehaviourTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.client = TestClient(_app())

    def test_unconfigured_key_fails_closed_with_503(self):
        with _env():
            response = self.client.post("/api/v1/medpilot/query", json={})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["error_code"], "auth_not_configured")
        self.assertNotIn(self.key, response.text)

    def test_weak_or_placeholder_key_fails_closed(self):
        for weak in ("short", "replace-with-a-long-random-llmebm-api-key"):
            with self.subTest(weak=weak), _env(**{LLMEBM_API_KEY_ENV: weak}):
                self.assertEqual(self.client.get("/api/v1/search", headers={"X-API-Key": weak}).status_code, 503)

    def test_missing_or_wrong_header_is_401(self):
        with _env(**{LLMEBM_API_KEY_ENV: self.key}):
            missing = self.client.post("/api/v1/medpilot/query", json={})
            wrong = self.client.get("/api/v1/search", headers={"X-API-Key": "x" * 40})
            query = self.client.get(f"/api/v1/search?api_key={self.key}")
            cookie = self.client.get("/api/v1/search", headers={"Cookie": f"rm_api_key={self.key}"})
        for response in (missing, wrong, query, cookie):
            self.assertEqual(response.status_code, 401)
        self.assertEqual(missing.headers.get("www-authenticate"), 'ApiKey header="X-API-Key"')
        self.assertEqual(missing.json()["error_code"], "invalid_or_missing_api_key")
        self.assertNotIn(self.key, missing.text)

    def test_correct_header_passes(self):
        with _env(**{LLMEBM_API_KEY_ENV: self.key}):
            self.assertEqual(self.client.post("/api/v1/medpilot/query", json={}, headers={"X-API-Key": self.key}).status_code, 200)
            self.assertEqual(self.client.get("/api/v1/search", headers={"X-API-Key": self.key}).status_code, 200)

    def test_dev_bypass_only_in_dev_environment_and_never_over_a_key(self):
        with _env(ROOTMEDICALS_AUTH_DEV_BYPASS="1", ROOTMEDICALS_ENV="local"):
            self.assertEqual(self.client.get("/api/v1/search").status_code, 200)
        with _env(ROOTMEDICALS_AUTH_DEV_BYPASS="1", ROOTMEDICALS_ENV="vm"):
            self.assertEqual(self.client.get("/api/v1/search").status_code, 503)
        with _env(**{LLMEBM_API_KEY_ENV: self.key, "ROOTMEDICALS_AUTH_DEV_BYPASS": "1", "ROOTMEDICALS_ENV": "local"}):
            self.assertEqual(self.client.get("/api/v1/search").status_code, 401)


class RouteWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (LLMEBM_ROOT / "main_ebm.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)
        cls.routes = {}
        for node in ast.walk(cls.tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for deco in node.decorator_list:
                if (isinstance(deco, ast.Call) and isinstance(deco.func, ast.Attribute)
                        and isinstance(deco.func.value, ast.Name) and deco.func.value.id == "app"
                        and deco.args and isinstance(deco.args[0], ast.Constant)):
                    deps = next((ast.get_source_segment(cls.source, kw.value) for kw in deco.keywords
                                 if kw.arg == "dependencies"), None)
                    cls.routes[(deco.func.attr, deco.args[0].value)] = deps

    def test_dependency_list_uses_shared_api_key_check(self):
        self.assertIn("API_KEY_REQUIRED = [Depends(require_llmebm_api_key)]", self.source)
        self.assertIn("install_api_key_error_handler(app)", self.source)

    def test_m4_6_routes_require_api_key(self):
        for route in PROTECTED:
            with self.subTest(route=route):
                self.assertIn(route, self.routes)
                self.assertEqual(self.routes[route], "API_KEY_REQUIRED")

    def test_public_reading_routes_stay_open(self):
        # Reading a topic must not prompt anonymous readers; only the endpoints above spend or write.
        for route in (("get", "/api/v1/topic/{topic_name}/user-state"), ("get", "/api/health"),
                      ("get", "/api/v1/topic/{topic_name}/content/{slot_id}")):
            with self.subTest(route=route):
                self.assertIsNone(self.routes.get(route))


class BrowserCallerTests(unittest.TestCase):
    def test_auth_module_and_fetch_wrapper_copies_are_identical(self):
        auth = (LLMEBM_ROOT / "app/service_auth.py").read_bytes()
        self.assertEqual(auth, (REPO_ROOT / "ebm-rag/rag_core/common/service_auth.py").read_bytes())
        self.assertEqual(auth, (REPO_ROOT / "llmxx-server/server_app/infra/service_auth.py").read_bytes())
        wrapper = (LLMEBM_ROOT / "app/static/js/auth_fetch.js").read_bytes()
        self.assertEqual(wrapper, (REPO_ROOT / "ebm-rag/app/static/js/auth_fetch.js").read_bytes())
        self.assertEqual(wrapper, (REPO_ROOT / "llmxx-server/static/js/auth_fetch.js").read_bytes())

    def test_templates_load_fetch_wrapper_before_any_caller(self):
        for name in ("index.html", "specialty.html", "admin.html"):
            html = (LLMEBM_ROOT / "app/templates" / name).read_text(encoding="utf-8")
            with self.subTest(template=name):
                wrapper_at = html.index("/static/js/auth_fetch.js")
                first_script = html.index("<script")
                self.assertLessEqual(first_script, wrapper_at)
                self.assertNotIn("<script", html[first_script + 1:wrapper_at])

    def test_callers_use_window_fetch_so_the_key_is_attached(self):
        for name, path in (("panels_split.js", "/api/v1/medpilot/query"), ("topic_content.js", "/source-details"),
                           ("topic_content.js", "/api/v1/search"), ("app.js", "/api/v1/search"),
                           ("topic_content.js", "/user-state")):
            source = (LLMEBM_ROOT / "app/static/js" / name).read_text(encoding="utf-8")
            with self.subTest(file=name, path=path):
                self.assertIn(path, source)
                self.assertNotIn("XMLHttpRequest", source)
                self.assertNotIn("originalFetch", source)

    def test_fetch_wrapper_does_not_reprompt_after_decline(self):
        source = (LLMEBM_ROOT / "app/static/js/auth_fetch.js").read_text(encoding="utf-8")
        self.assertIn("if (declined) return", source)
        self.assertNotIn("localStorage.setItem", source)


if __name__ == "__main__":
    unittest.main()
