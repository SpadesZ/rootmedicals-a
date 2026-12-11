# 檔案路徑: rootmedicals/llmxx-server/tests/test_m5_health_and_body_limit.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: M5-10（審查 F12）回歸測試：llmxx-server 公開健康檢查最小化、intake body 串流限制大小。
# 主要責任: 用 TestClient 打真正的 FastAPI app：
#   - GET /api/health（公開）只回 ok/status，不揭露版本、demo / synthetic 旗標；
#   - GET /api/health/details 需要金鑰，帶金鑰時回完整 checks；
#   - POST /api/intake 宣告或實際 body 超過 16 MiB 時回 413，且不把整個 body 讀完。
# 安全邊界: 合成資料；不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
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


class PublicHealthTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.client = TestClient(main.app)

    def test_public_health_returns_only_ok_and_status(self):
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(set(body), {"ok", "status"}, body)
        self.assertNotIn("demo_fixture", response.text)
        self.assertNotIn("rag_synthetic_fallback", response.text)

    def test_details_require_a_key_and_keep_the_checks(self):
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}):
            self.assertEqual(self.client.get("/api/health/details").status_code, 401)
            response = self.client.get("/api/health/details", headers={"X-API-Key": self.key})
        self.assertEqual(response.status_code, 200)
        checks = response.json()["checks"]
        self.assertIn(checks["demo_fixture"], {"enabled", "disabled"})
        self.assertIn("rag_synthetic_fallback", checks)


class IntakeBodyLimitTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)

    def test_declared_oversized_intake_is_rejected_with_413(self):
        client = TestClient(main.app)
        body = b"{" + b" " * (16 * 1024 * 1024) + b"}"
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}):
            response = client.post("/api/intake", content=body,
                                   headers={"X-API-Key": self.key, "Content-Type": "application/json"})
        self.assertEqual(response.status_code, 413, response.text[:200])
        self.assertEqual(response.json()["error_code"], "request_body_too_large")

    def test_chunked_intake_body_is_not_read_past_the_limit(self):
        chunk = b" " * (1024 * 1024)
        total_chunks = 64  # 64 MiB 串流，沒有 Content-Length
        consumed = {"chunks": 0}

        async def receive():
            consumed["chunks"] += 1
            return {"type": "http.request", "body": chunk, "more_body": consumed["chunks"] < total_chunks}

        sent = []

        async def send(message):
            sent.append(message)

        scope = {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST",
            "scheme": "http", "path": "/api/intake", "raw_path": b"/api/intake", "query_string": b"",
            "root_path": "", "server": ("127.0.0.1", 8017), "client": ("127.0.0.1", 50000),
            "headers": [(b"x-api-key", self.key.encode()), (b"content-type", b"application/json"),
                        (b"transfer-encoding", b"chunked")],
        }
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}):
            asyncio.run(main.app(scope, receive, send))
        starts = [message for message in sent if message["type"] == "http.response.start"]
        self.assertEqual(starts[0]["status"], 413)
        self.assertLessEqual(consumed["chunks"], 17, "intake body must not be read past 16 MiB")


if __name__ == "__main__":
    unittest.main()
