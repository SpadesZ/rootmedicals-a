# 模組定位: Round 2 Fix-2 回歸測試（審查 N8）：DELETE /auth/session 要在伺服器端撤銷 session，不只清瀏覽器 cookie。
# 主要責任: 用共用 ApiKeyAuthMiddleware（三份逐位元組相同）實測：登出後被複製走的 rm_session 必須被拒（401），
#   同一個 client 的其他 session 不受影響。
# 輸入契約: 合成金鑰，純 ASGI 呼叫，不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
import json
import secrets
import sys
import unittest
from pathlib import Path

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.infra import service_auth as sa  # noqa: E402

KEY_ENV = "LLMXX_SERVER_API_KEY"


class SessionRevocationTests(unittest.TestCase):
    def setUp(self):
        self.env = {KEY_ENV: secrets.token_urlsafe(32), "ROOTMEDICALS_ENV": "vm"}

        async def inner(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"{}"})

        self.mw = sa.ApiKeyAuthMiddleware(inner, key_env=KEY_ENV, environ=self.env)

    def _call(self, method: str, path: str, headers: dict[str, str]) -> tuple[int, dict, list]:
        sent = []

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        async def send(message):
            sent.append(message)

        scope = {"type": "http", "method": method, "path": path, "scheme": "http",
                 "headers": [(k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in headers.items()]}
        asyncio.run(self.mw(scope, receive, send))
        start = next(m for m in sent if m["type"] == "http.response.start")
        body = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
        return start["status"], (json.loads(body) if body else {}), start.get("headers", [])

    def _session_cookie(self) -> str:
        status, _body, headers = self._call("POST", "/auth/session", {"X-API-Key": self.env[KEY_ENV]})
        self.assertEqual(status, 200)
        value = next(v for n, v in headers if n.lower() == b"set-cookie" and v.startswith(sa.session_cookie_name(KEY_ENV).encode("latin-1") + b"="))
        return value.decode("latin-1").split(";")[0]

    def _protected(self, cookie: str) -> int:
        return self._call("GET", "/api/protected", {"Cookie": cookie, "X-RM-Session": "1"})[0]

    def test_signed_out_session_cannot_be_replayed(self):
        cookie = self._session_cookie()
        self.assertEqual(self._protected(cookie), 200)
        status, body, _headers = self._call("DELETE", "/auth/session", {"Cookie": cookie, "X-RM-Session": "1"})
        self.assertEqual(status, 200)
        self.assertEqual(body.get("status"), "signed_out")
        self.assertEqual(self._protected(cookie), 401)

    def test_sign_out_only_revokes_that_session(self):
        kept, dropped = self._session_cookie(), self._session_cookie()
        self._call("DELETE", "/auth/session", {"Cookie": dropped})
        self.assertEqual(self._protected(dropped), 401)
        self.assertEqual(self._protected(kept), 200)

    def test_forged_cookie_on_sign_out_is_ignored(self):
        status, body, _headers = self._call("DELETE", "/auth/session", {"Cookie": sa.session_cookie_name(KEY_ENV) + "=v1.x.1.y.z"})
        self.assertEqual(status, 200)
        self.assertFalse(body.get("session_revoked"))


if __name__ == "__main__":
    unittest.main()
