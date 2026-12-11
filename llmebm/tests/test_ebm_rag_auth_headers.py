"""M0-1: llmebm must send X-API-Key (EBM_RAG_API_KEY) on every call to ebm-rag, which is now default-deny.

main_ebm.py needs FastAPI to import, so the wiring is checked at source level.
"""

import ast
import pathlib
import unittest

LLMEBM_ROOT = pathlib.Path(__file__).resolve().parents[1]


class EbmRagOutboundAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (LLMEBM_ROOT / "main_ebm.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_helper_reads_key_from_env_only(self):
        helper = next(
            node for node in self.tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "_ebm_rag_auth_headers"
        )
        helper_source = ast.get_source_segment(self.source, helper)
        self.assertIn('os.getenv("EBM_RAG_API_KEY"', helper_source)
        self.assertIn('"X-API-Key"', helper_source)

    def test_every_ebm_rag_request_carries_auth_headers(self):
        requests = []
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call) and ast.get_source_segment(self.source, node.func) == "urllib.request.Request":
                requests.append(ast.get_source_segment(self.source, node))
        self.assertGreaterEqual(len(requests), 3)
        post_helper = self.source.split("def _post_rag_json", 1)[1].split("\ndef ", 1)[0]
        for call_source in requests:
            with self.subTest(call=call_source[:80]):
                if "headers=headers" in call_source:
                    # _post_rag_json builds `headers` first; it must merge the auth headers there.
                    self.assertIn("**_ebm_rag_auth_headers()", post_helper)
                else:
                    self.assertIn("**_ebm_rag_auth_headers()", call_source)

if __name__ == "__main__":
    unittest.main()
