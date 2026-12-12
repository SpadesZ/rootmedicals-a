# 模組定位: Round 2 M5-6 回歸測試（審查 F5）— llmebm 端點接受具名、可撤銷 client key 與 HttpOnly session cookie，
#   並把 client 身分放進 request.state；main_ebm.py 掛上 POST/DELETE /auth/session。
# 輸入契約: main_ebm.py 需要 jinja2 才能 import，所以路由接線以原始碼檢查；dependency 用最小 FastAPI app 實測。
# 安全邊界: 金鑰隨機產生；登錄檔在暫存目錄；不連網。
# ----------------------------------------------------------------------------------------------------

import asyncio
import hashlib
import json
import os
import pathlib
import secrets
import sys
import tempfile
import unittest
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi import Depends, FastAPI, Request  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

LLMEBM_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app import service_auth as sa  # noqa: E402
from app.endpoint_auth import LLMEBM_API_KEY_ENV, install_api_key_error_handler, require_llmebm_api_key  # noqa: E402

AUTH_ENV_KEYS = (LLMEBM_API_KEY_ENV, "ROOTMEDICALS_AUTH_DEV_BYPASS", "ROOTMEDICALS_ENV", "ROOTMEDICALS_CLIENT_KEYS_FILE")


def _app():
    app = FastAPI()
    install_api_key_error_handler(app)

    @app.get("/api/v1/search", dependencies=[Depends(require_llmebm_api_key)])
    async def search(request: Request):
        return {"client_id": getattr(request.state, "rootmedicals_client_id", None)}

    return app


def _mint_session_cookie(env: dict, key: str) -> str | None:
    """Ask the shared middleware (byte-identical copy) for a session via POST /auth/session."""
    async def inner(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})

    mw = sa.ApiKeyAuthMiddleware(inner, key_env=LLMEBM_API_KEY_ENV, environ=env)
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    scope = {"type": "http", "method": "POST", "path": "/auth/session", "scheme": "http",
             "headers": [(b"x-api-key", key.encode("latin-1"))]}
    asyncio.run(mw(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    for name, value in start.get("headers", []):
        if name.lower() == b"set-cookie" and value.startswith(sa.session_cookie_name(LLMEBM_API_KEY_ENV).encode("latin-1") + b"="):
            return value.decode("latin-1").split(";")[0]
    return None


class LlmebmClientKeyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.master = secrets.token_urlsafe(32)
        self.ward_key = secrets.token_urlsafe(32)
        self.registry = pathlib.Path(self.tmp.name) / "client_keys.json"
        self._write(revoked=False)
        self.env = {LLMEBM_API_KEY_ENV: self.master, "ROOTMEDICALS_CLIENT_KEYS_FILE": str(self.registry)}
        base = {k: v for k, v in os.environ.items() if k not in AUTH_ENV_KEYS}
        base.update(self.env)
        patcher = patch.dict(os.environ, base, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(_app())

    def _write(self, revoked: bool):
        entry = {"client_id": "reader-desk-1", "sha256": hashlib.sha256(self.ward_key.encode()).hexdigest(),
                 "services": [LLMEBM_API_KEY_ENV], "revoked": revoked}
        self.registry.write_text(json.dumps({"clients": [entry]}), encoding="utf-8")
        os.utime(self.registry, ns=(1, 10**18 + (1 if revoked else 0)))

    def test_named_key_is_accepted_and_identified(self):
        response = self.client.get("/api/v1/search", headers={"X-API-Key": self.ward_key})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["client_id"], "reader-desk-1")

    def test_revoked_named_key_is_rejected(self):
        self._write(revoked=True)
        self.assertEqual(self.client.get("/api/v1/search", headers={"X-API-Key": self.ward_key}).status_code, 401)

    def test_session_cookie_with_csrf_header_is_accepted(self):
        cookie = _mint_session_cookie(self.env, self.ward_key)
        self.assertIsNotNone(cookie, "POST /auth/session must issue an rm_session cookie")
        ok = self.client.get("/api/v1/search", headers={"Cookie": cookie, "X-RM-Session": "1"})
        self.assertEqual(ok.status_code, 200, ok.text)
        self.assertEqual(ok.json()["client_id"], "reader-desk-1")
        self.assertEqual(self.client.get("/api/v1/search", headers={"Cookie": cookie}).status_code, 401)

    def test_main_ebm_installs_the_session_route(self):
        source = (LLMEBM_ROOT / "main_ebm.py").read_text(encoding="utf-8")
        self.assertIn("install_session_route(app)", source)


if __name__ == "__main__":
    unittest.main()
