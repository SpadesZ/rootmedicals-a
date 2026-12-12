# 模組定位: Round 3 Fix-4（審查 r3a L5）POST /auth/session 錯誤次數限制的回歸測試。
# 主要責任: 同一個來源 IP 5 分鐘內錯 10 次金鑰後，第 11 次（即使金鑰正確）回 429 + Retry-After；
#   別的 IP 不受影響；時間過了就恢復；登入成功會清掉紀錄。走真的 llmxx-server middleware（TestClient）。
# 輸入契約: 隨機合成金鑰；不連網。
# 安全邊界: 只測計數行為；不記錄金鑰。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from server_app.api import main  # noqa: E402
from server_app.infra import service_auth  # noqa: E402


class SignInBackoffTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.env = patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key, "ROOTMEDICALS_AUTH_DEV_BYPASS": "",
                                           "ROOTMEDICALS_ENV": "vm"})
        self.env.start()
        reset = getattr(service_auth, "reset_signin_failures", None)
        if reset:
            reset()
        self.client = TestClient(main.app)

    def tearDown(self):
        reset = getattr(service_auth, "reset_signin_failures", None)
        if reset:
            reset()
        self.env.stop()

    def _post(self, key, client=None):
        return (client or self.client).post("/auth/session", headers={"X-API-Key": key})

    def test_eleventh_attempt_after_ten_wrong_keys_is_refused(self):
        for _ in range(10):
            self.assertEqual(self._post("wrong-" + secrets.token_urlsafe(24)).status_code, 401)
        blocked = self._post(self.key)
        self.assertEqual(blocked.status_code, 429, "no backoff after 10 wrong keys from one address")
        self.assertEqual(blocked.json()["error_code"], "too_many_attempts")
        self.assertGreater(int(blocked.headers["retry-after"]), 0)

    def test_other_address_and_later_time_are_not_blocked(self):
        for _ in range(10):
            self._post("wrong-" + secrets.token_urlsafe(24))
        other = TestClient(main.app, client=("203.0.113.9", 50000))
        self.assertEqual(self._post(self.key, other).status_code, 200)
        later = service_auth.time.time() + service_auth.SIGNIN_FAILURE_WINDOW_SECONDS + 1
        with patch.object(service_auth.time, "time", return_value=later):
            self.assertEqual(self._post(self.key).status_code, 200)

    def test_success_clears_earlier_failures(self):
        for _ in range(9):
            self._post("wrong-" + secrets.token_urlsafe(24))
        self.assertEqual(self._post(self.key).status_code, 200)
        for _ in range(9):
            self._post("wrong-" + secrets.token_urlsafe(24))
        self.assertEqual(self._post(self.key).status_code, 200)


if __name__ == "__main__":
    unittest.main()
