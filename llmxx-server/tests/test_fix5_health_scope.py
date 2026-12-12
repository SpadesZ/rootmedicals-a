# 檔案路徑: rootmedicals/llmxx-server/tests/test_fix5_health_scope.py
# 產生時間: 2026-12-12 +08:00
# 版本: v0.1
# 模組定位: Fix 5（審查 r3b L-2）回歸測試：/api/health 的 not_ready 只代表「伺服器端 OCR 套件沒裝」
#   （截圖 intake 需要它），不受 LAVA 是否連得到影響；LAVA 連不到時 intake 走 deterministic fallback。
#   審查看到的 not_ready 來自審查環境沒有 easyocr / cv2，不是 LAVA；這裡把兩者分開釘住，
#   並確認需金鑰的 /api/health/details 說出是哪個 check 沒準備好，監控才不會誤判。
# 安全邊界: 合成資料；不連網（LAVA 指到不會回應的本機位址，且這兩個端點不呼叫 LAVA）。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import dataclasses
import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402


class HealthScopeTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.client = TestClient(main.app)

    def _get(self, path, missing_ocr):
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}), \
                patch.object(main, "missing_ocr_dependencies", return_value=list(missing_ocr)), \
                patch.object(main, "settings", dataclasses.replace(main.settings, lava_task_base_url="http://127.0.0.1:9/unreachable")):
            return self.client.get(path, headers={"X-API-Key": self.key}).json()

    def test_unreachable_lava_does_not_make_health_not_ready(self):
        self.assertEqual(self._get("/api/health", []), {"ok": True, "status": "ok"})

    def test_not_ready_names_the_missing_ocr_check_in_the_keyed_details(self):
        self.assertEqual(self._get("/api/health", ["easyocr", "cv2"]), {"ok": False, "status": "not_ready"})
        details = self._get("/api/health/details", ["easyocr", "cv2"])
        self.assertEqual(details["checks"]["ocr"], "missing: easyocr, cv2")
        self.assertEqual(details["checks"]["lava"], "configured")


if __name__ == "__main__":
    unittest.main()
