# 檔案路徑: rootmedicals/llmebm/tests/test_m5_llmebm_small_hardening.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: M5-10（審查 F12）回歸測試：llmebm 的小問題。
# 主要責任:
#   1. Topic generation 不再信任 loopback（同機反向代理後所有人都是 loopback）；範例佔位 token 不算設定。
#   2. 公開 /api/health 只回 ok/status。
#   3. CSV 上傳在串流時就限制大小（BodySizeLimitMiddleware 接線）。
# 輸入契約: main_ebm.py 需要 jinja2 才能 import，所以接線以 AST 檢查；授權函式直接呼叫。
# ----------------------------------------------------------------------------------------------------

import ast
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.topic_security import generation_request_authorized  # noqa: E402


def _main_tree():
    return ast.parse((LLMEBM_ROOT / "main_ebm.py").read_text(encoding="utf-8"))


class TopicGenerationLoopbackTests(unittest.TestCase):
    def test_loopback_without_configured_token_is_not_authorized(self):
        with patch.dict(os.environ, {"LLMEBM_TOPIC_GENERATION_TOKEN": ""}):
            self.assertFalse(generation_request_authorized("127.0.0.1", None))
            self.assertFalse(generation_request_authorized("::1", None))

    def test_loopback_with_wrong_token_is_not_authorized(self):
        self.assertFalse(generation_request_authorized("127.0.0.1", "wrong", configured_token="right-token"))
        self.assertTrue(generation_request_authorized("198.51.100.4", "right-token", configured_token="right-token"))

    def test_example_placeholder_token_is_not_a_configured_token(self):
        placeholder = "replace-with-a-long-random-local-secret"
        self.assertFalse(generation_request_authorized("127.0.0.1", placeholder, configured_token=placeholder))


class PublicHealthTests(unittest.TestCase):
    def test_public_health_returns_only_ok_and_status(self):
        for node in ast.walk(_main_tree()):
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "health_check":
                returns = [child for child in ast.walk(node) if isinstance(child, ast.Return)]
                self.assertEqual(len(returns), 1)
                value = ast.literal_eval(returns[0].value)
                self.assertEqual(set(value), {"ok", "status"}, value)
                return
        self.fail("main_ebm.py must define health_check")


class StreamingUploadLimitTests(unittest.TestCase):
    def test_taxonomy_csv_upload_is_limited_while_streaming(self):
        calls = []
        for node in ast.walk(_main_tree()):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "add_middleware" and node.args
                    and getattr(node.args[0], "id", "") == "BodySizeLimitMiddleware"):
                calls.append(ast.unparse(node))
        self.assertTrue(any("'/api/v1/admin/taxonomy/upload'" in call for call in calls),
                        f"main_ebm.py must wrap the CSV upload in BodySizeLimitMiddleware: {calls}")


if __name__ == "__main__":
    unittest.main()
