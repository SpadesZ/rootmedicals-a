# 模組定位: Round 2 Fix-2 回歸測試（審查 N8）：llmebm 的 FastAPI /auth/session 路由登出後，伺服器端拒絕該 session。
# 輸入契約: 最小 FastAPI app 掛上真正的 install_session_route 與 require_llmebm_api_key；合成金鑰，不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import os
import pathlib
import secrets
import sys
import unittest
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi import Depends, FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

LLMEBM_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.service_auth import session_cookie_name  # noqa: E402
from app.endpoint_auth import (  # noqa: E402
    LLMEBM_API_KEY_ENV,
    install_api_key_error_handler,
    install_session_route,
    require_llmebm_api_key,
)

AUTH_ENV_KEYS = (LLMEBM_API_KEY_ENV, "ROOTMEDICALS_AUTH_DEV_BYPASS", "ROOTMEDICALS_ENV", "ROOTMEDICALS_CLIENT_KEYS_FILE")


class LlmebmSessionRevocationTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        base = {k: v for k, v in os.environ.items() if k not in AUTH_ENV_KEYS}
        base.update({LLMEBM_API_KEY_ENV: self.key, "ROOTMEDICALS_ENV": "vm"})
        patcher = patch.dict(os.environ, base, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        app = FastAPI()
        install_api_key_error_handler(app)
        install_session_route(app)

        @app.get("/api/v1/search", dependencies=[Depends(require_llmebm_api_key)])
        async def search():
            return {"ok": True}

        self.client = TestClient(app)

    def test_signed_out_session_cannot_be_replayed(self):
        issued = self.client.post("/auth/session", headers={"X-API-Key": self.key})
        self.assertEqual(issued.status_code, 200, issued.text)
        token = issued.cookies.get(session_cookie_name(LLMEBM_API_KEY_ENV))
        self.assertTrue(token)
        headers = {"Cookie": f"{session_cookie_name(LLMEBM_API_KEY_ENV)}={token}", "X-RM-Session": "1"}
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/v1/search", headers=headers).status_code, 200)
        self.assertEqual(self.client.delete("/auth/session", headers=headers).status_code, 200)
        self.client.cookies.clear()
        self.assertEqual(self.client.get("/api/v1/search", headers=headers).status_code, 401)


if __name__ == "__main__":
    unittest.main()
