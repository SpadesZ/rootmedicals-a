"""M0-1 regression tests for llmxx-server (no FastAPI needed).

Patient-data endpoints (/api/intake, sessions, events, demo JSON) require X-API-Key and fail closed
when LLMXX_SERVER_API_KEY is not configured; outbound calls to ebm-rag carry EBM_RAG_API_KEY; the
thin client sends the key read from the env var its config names.
"""

from __future__ import annotations

import ast
import asyncio
import json
import os
import re
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_ROOT = REPO_ROOT / "llmxx-server"
sys.path.insert(0, str(SERVER_ROOT))

from server_app.infra import service_auth as sa  # noqa: E402

KEY_ENV = "LLMXX_SERVER_API_KEY"


def _public_routes_from_source():
    tree = ast.parse((SERVER_ROOT / "server_app/api/main.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "LLMXX_PUBLIC_ROUTES" for t in node.targets
        ):
            routes = []
            for call in node.value.elts:
                args = [ast.literal_eval(a) for a in call.args]
                kwargs = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords}
                routes.append(sa.PublicRoute(*args, **kwargs))
            return tuple(routes)
    raise AssertionError("api/main.py must define LLMXX_PUBLIC_ROUTES")


def _route_inventory():
    text = (SERVER_ROOT / "server_app/api/main.py").read_text(encoding="utf-8")
    return [(m.upper(), p) for m, p in re.findall(r'@app\.(get|post|put|patch|delete)\(\s*"([^"]+)"', text)]


def _call(mw, method, path, headers=None):
    sent, reached = [], []

    async def inner(scope, receive, send):
        reached.append(True)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    mw.app = inner

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "method": method,
        "path": path,
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
    }
    asyncio.run(mw(scope, None, send))
    return sent[0]["status"], bool(reached)


class PatientDataEndpointAuthTests(unittest.TestCase):
    EXPECTED_PUBLIC = {("GET", "/api/health"), ("GET", "/"), ("GET", "/demo/latest")}

    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.public = _public_routes_from_source()

    def _mw(self, environ):
        return sa.ApiKeyAuthMiddleware(None, key_env=KEY_ENV, public_routes=self.public, environ=environ)

    def test_api_main_installs_middleware(self):
        source = (SERVER_ROOT / "server_app/api/main.py").read_text(encoding="utf-8")
        self.assertRegex(source, r"app\.add_middleware\(\s*ApiKeyAuthMiddleware")
        self.assertIn("key_env=LLMXX_SERVER_API_KEY_ENV", source)

    def test_every_route_except_health_and_viewer_shell_is_protected(self):
        inventory = _route_inventory()
        self.assertIn(("POST", "/api/intake"), inventory)
        for method, path in inventory:
            concrete = re.sub(r"\{[^}]+\}", "abc123", path)
            with self.subTest(route=f"{method} {path}"):
                self.assertEqual(sa.is_public_route(method, concrete, self.public), (method, path) in self.EXPECTED_PUBLIC)

    def test_intake_and_session_reads_fail_closed_without_configuration(self):
        for method, path in (("POST", "/api/intake"), ("GET", "/api/sessions/s1"),
                             ("GET", "/api/client-sessions/c1"), ("GET", "/api/sessions/s1/events"),
                             ("GET", "/api/demo/latest")):
            with self.subTest(path=path):
                self.assertEqual(_call(self._mw({}), method, path), (503, False))
                self.assertEqual(_call(self._mw({KEY_ENV: self.key}), method, path), (401, False))
                self.assertEqual(
                    _call(self._mw({KEY_ENV: self.key}), method, path, {"X-API-Key": "wrong-" + self.key}), (401, False)
                )
                self.assertEqual(
                    _call(self._mw({KEY_ENV: self.key}), method, path, {"X-API-Key": self.key}), (200, True)
                )

    def test_health_stays_open(self):
        self.assertEqual(_call(self._mw({}), "GET", "/api/health"), (200, True))

    def test_auth_module_copies_are_identical(self):
        ebm_copy = (REPO_ROOT / "ebm-rag/rag_core/common/service_auth.py").read_bytes()
        server_copy = (SERVER_ROOT / "server_app/infra/service_auth.py").read_bytes()
        self.assertEqual(ebm_copy, server_copy)
        self.assertEqual(
            (REPO_ROOT / "ebm-rag/app/static/js/auth_fetch.js").read_bytes(),
            (SERVER_ROOT / "static/js/auth_fetch.js").read_bytes(),
        )

    def test_viewer_shell_loads_auth_fetch_before_app_js(self):
        html = (SERVER_ROOT / "static/demo_latest.html").read_text(encoding="utf-8")
        self.assertLess(html.index("/static/js/auth_fetch.js"), html.index("/static/js/app.js"))


class OutboundEbmRagAuthTests(unittest.TestCase):
    def test_rag_and_lava_clients_send_ebm_rag_key(self):
        from server_app.integrations import lava_client, rag_client

        captured = []

        class FakeResponse:
            status = 200

            def read(self):
                return b"{}"

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        def fake_urlopen(req, timeout=None):
            captured.append({k.lower(): v for k, v in req.header_items()})
            return FakeResponse()

        key = secrets.token_urlsafe(32)
        with patch.dict(os.environ, {"EBM_RAG_API_KEY": key}), patch("urllib.request.urlopen", fake_urlopen):
            rag_client._post_json("http://127.0.0.1:1/api/v1/rag/check", {}, 1.0)
            lava_client._post_task("clinical_soap_parse", {})
        self.assertEqual(len(captured), 2)
        for headers in captured:
            self.assertEqual(headers.get("x-api-key"), key)


class ThinClientAuthHeaderTests(unittest.TestCase):
    def test_thin_client_sends_key_from_named_env_var(self):
        sys.path.insert(0, str(REPO_ROOT / "llmxx-client" / "apps" / "thin-capture-client" / "src"))
        from llmxx_client_thin_capture.server_client import ServerClient

        key = secrets.token_urlsafe(32)
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": key}):
            self.assertEqual(ServerClient({})._auth_headers(), {"X-API-Key": key})
        with patch.dict(os.environ, {"OTHER_KEY_VAR": key}):
            self.assertEqual(ServerClient({"api_key_env_var": "OTHER_KEY_VAR"})._auth_headers(), {"X-API-Key": key})
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_SERVER_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(ServerClient({})._auth_headers(), {})

    def test_client_configs_name_env_var_not_secret(self):
        base = REPO_ROOT / "llmxx-client" / "apps" / "thin-capture-client" / "config"
        for name in ("default_config.json", "default_config.vm.json"):
            network = json.loads((base / name).read_text(encoding="utf-8"))["network"]
            self.assertEqual(network.get("api_key_env_var"), "LLMXX_SERVER_API_KEY")
            self.assertNotIn("api_key", network)


if __name__ == "__main__":
    unittest.main()
