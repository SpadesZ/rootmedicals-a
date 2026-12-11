# 檔案路徑: rootmedicals/ebm-rag/tests/test_m5_small_hardening.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: M5-10（審查 F12）回歸測試：ebm-rag 的小問題。
# 主要責任:
#   1. 公開 /api/v1/rag/health 與 /api/lava/health 只回 ok/status；空資料庫不回 500。
#   2. 細節移到需金鑰的 /health/details（不在公開路由清單）。
#   3. Topic generation 不再信任 loopback。
#   4. 沒用的 lava/llm_routes.py 已刪除。
#   5. 上傳在串流時就限制大小（middleware 行為 + main_rag 接線）。
# 維護提醒: main_rag.py 需要 OCR 相依才能 import，接線以 AST 檢查；middleware 以純 ASGI 呼叫驗證行為。
# ----------------------------------------------------------------------------------------------------

import ast
import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import HTTPException

EBM_RAG_ROOT = Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core5_api import router as rag_router  # noqa: E402
from rag_core.common import state_db as sdb  # noqa: E402
from lava import api_router as lava_router  # noqa: E402


class PublicHealthTests(unittest.TestCase):
    def _call_health_on_empty_db(self, handler):
        with tempfile.TemporaryDirectory() as tmp:
            empty_db = os.path.join(tmp, "rag_state.db")
            Path(empty_db).write_bytes(b"")  # 檔案存在但沒有 schema（全新部署或被清空）
            with patch.object(rag_router, "RAG_DB_PATH", empty_db), \
                    patch.object(sdb, "RAG_DB_PATH", empty_db), \
                    patch.object(rag_router, "qdrant_health", return_value={"ok": False, "error": "offline"}), \
                    patch.object(rag_router, "_task_readiness", return_value={"ready": False, "tasks": {}}), \
                    patch.object(rag_router.LLMModel, "get_connection_for_task", return_value=None):
                try:
                    return asyncio.run(handler())
                except Exception as error:  # 在 HTTP 層這就是 500
                    self.fail(f"health endpoint raised {type(error).__name__}: {error}")

    def test_rag_health_on_empty_db_is_not_ready_not_500(self):
        body = self._call_health_on_empty_db(rag_router.rag_health)
        self.assertEqual(body, {"ok": False, "status": "not_ready"})

    def test_public_rag_health_discloses_only_ok_and_status(self):
        with patch.object(rag_router, "_rag_readiness", new=_async_value({
            "ready": True, "reasons": [], "qdrant": {"collections": ["secret_collection"]},
            "active_embedding_index": {"provider": "openai", "model": "text-embedding-3-large"},
        })):
            body = asyncio.run(rag_router.rag_health())
        self.assertEqual(set(body), {"ok", "status"}, body)
        self.assertNotIn("text-embedding-3-large", repr(body))

    def test_details_endpoint_keeps_readiness(self):
        body = self._call_health_on_empty_db(rag_router.rag_health_details)
        self.assertFalse(body["ok"])
        self.assertIn("sqlite_state_db_unreadable", body["readiness"]["reasons"])
        paths = {getattr(route, "path", "") for route in rag_router.router.routes}
        self.assertIn("/api/v1/rag/health/details", paths)

    def test_public_lava_health_discloses_only_ok_and_status(self):
        readiness = {"ready": True, "tasks": {"ebm_generate": {"model_id": "gpt-x", "connection_id": 3}}}
        with patch.object(lava_router, "_task_readiness", return_value=readiness):
            body = asyncio.run(lava_router.lava_health())
            details = asyncio.run(lava_router.lava_health_details())
        self.assertEqual(body, {"ok": True, "status": "ready"})
        self.assertEqual(details["readiness"], readiness)

    def test_public_lava_health_on_broken_db_is_not_500(self):
        with patch.object(lava_router, "_task_readiness", side_effect=RuntimeError("no such table")):
            try:
                body = asyncio.run(lava_router.lava_health())
            except Exception as error:
                self.fail(f"/api/lava/health raised {type(error).__name__}: {error}")
        self.assertEqual(body, {"ok": False, "status": "not_ready"})

    def test_details_paths_are_not_public(self):
        tree = ast.parse((EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8"))
        public = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "PublicRoute" and node.args:
                public.add(ast.literal_eval(node.args[0]))
        self.assertIn("/api/v1/rag/health", public)
        self.assertNotIn("/api/v1/rag/health/details", public)
        self.assertNotIn("/api/lava/health/details", public)


def _async_value(value):
    async def _inner(*_args, **_kwargs):
        return value
    return _inner


class TopicGenerationTrustTests(unittest.TestCase):
    def test_loopback_without_token_is_rejected(self):
        request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"), headers={})
        with patch.dict(os.environ, {"LLMEBM_TOPIC_GENERATION_TOKEN": ""}), \
                self.assertRaises(HTTPException, msg="loopback must not authorize topic generation") as raised:
            rag_router._authorize_topic_content_request(request)
        self.assertEqual(raised.exception.status_code, 403)

    def test_example_placeholder_token_does_not_enable_generation(self):
        placeholder = "replace-with-a-long-random-local-secret"
        request = SimpleNamespace(client=SimpleNamespace(host="127.0.0.1"),
                                  headers={"X-LLMEBM-Topic-Token": placeholder})
        with patch.dict(os.environ, {"LLMEBM_TOPIC_GENERATION_TOKEN": placeholder}), \
                self.assertRaises(HTTPException):
            rag_router._authorize_topic_content_request(request)


class DeadCodeTests(unittest.TestCase):
    def test_unregistered_flask_blueprint_is_deleted(self):
        self.assertFalse((EBM_RAG_ROOT / "lava" / "llm_routes.py").exists())


class StreamingUploadLimitTests(unittest.TestCase):
    def test_main_rag_limits_upload_while_streaming(self):
        tree = ast.parse((EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8"))
        limited = []
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "add_middleware" and node.args
                    and getattr(node.args[0], "id", "") == "BodySizeLimitMiddleware"):
                limited.append(ast.unparse(node))
        self.assertTrue(any("'/api/v1/upload'" in call for call in limited),
                        f"main_rag.py must wrap /api/v1/upload in BodySizeLimitMiddleware: {limited}")

    def test_middleware_stops_reading_a_chunked_body_past_the_limit(self):
        from rag_core.common.body_limit import BodyLimitRule, BodySizeLimitMiddleware

        consumed = {"chunks": 0}

        async def app(scope, receive, send):  # 模擬 Starlette multipart：一直讀到 more_body=False
            while True:
                message = await receive()
                if not message.get("more_body"):
                    break
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        chunk = b"x" * 1024
        total_chunks = 1000

        async def receive():
            consumed["chunks"] += 1
            return {"type": "http.request", "body": chunk, "more_body": consumed["chunks"] < total_chunks}

        sent = []

        async def send(message):
            sent.append(message)

        middleware = BodySizeLimitMiddleware(app, rules=(BodyLimitRule("POST", "/api/v1/upload", 10 * 1024),))
        scope = {"type": "http", "method": "POST", "path": "/api/v1/upload", "headers": []}
        asyncio.run(middleware(scope, receive, send))
        self.assertEqual(sent[0]["status"], 413)
        self.assertLessEqual(consumed["chunks"], 11, "body must not be read past the limit")

    def test_declared_content_length_over_limit_is_rejected_before_reading(self):
        from rag_core.common.body_limit import BodyLimitRule, BodySizeLimitMiddleware

        async def app(scope, receive, send):
            raise AssertionError("app must not run")

        async def receive():
            raise AssertionError("body must not be read")

        sent = []

        async def send(message):
            sent.append(message)

        middleware = BodySizeLimitMiddleware(app, rules=(BodyLimitRule("POST", "/api/v1/upload", 100),))
        scope = {"type": "http", "method": "POST", "path": "/api/v1/upload",
                 "headers": [(b"content-length", b"101")]}
        asyncio.run(middleware(scope, receive, send))
        self.assertEqual(sent[0]["status"], 413)

    def test_body_limit_copies_are_identical(self):
        root = EBM_RAG_ROOT.parent
        copies = [
            root / "ebm-rag" / "rag_core" / "common" / "body_limit.py",
            root / "llmebm" / "app" / "body_limit.py",
            root / "llmxx-server" / "server_app" / "infra" / "body_limit.py",
        ]
        contents = {path.read_bytes() for path in copies}
        self.assertEqual(len(contents), 1, "body_limit.py copies differ")


if __name__ == "__main__":
    unittest.main()
