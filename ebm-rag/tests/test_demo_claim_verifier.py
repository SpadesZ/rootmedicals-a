# 模組定位: demo 驗證器在 LLM claim_verify 不可用時的行為（Round 2 M5-1 改寫）。
# 為什麼改寫: 這個檔案原本鎖定「字詞重疊 ≥45% 就算 supported」的備援（_deterministic_claim_verify）。
#   審查 F1 證明那個備援會把和來源意思相反的主張判成 supported，demo 模式因此出現 green + evidence_backed。
#   M5-1 要求 fail closed：備援已移除，這裡改成鎖定「驗證器不可用 → 不支持、reject」。
# ----------------------------------------------------------------------------------------------------

import asyncio
import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch


EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import demo_verifier  # noqa: E402


CHUNKS = [{
    "chunk_id": "af-guideline-1",
    "doi": "10.test/af",
    "disease": "atrial_fibrillation",
    "text": "Anticoagulation reduces stroke risk in patients with AF.",
}]
EBM_HITS = {
    "rag_comments": [{
        "comment": "Retrieved guideline evidence supports anticoagulation for stroke prevention for atrial fibrillation.",
        "sources": [{"chunk_id": "af-guideline-1", "doi": "10.test/af"}],
    }]
}


class DemoClaimVerifierFailClosedTest(unittest.TestCase):
    def test_provider_unavailable_never_yields_supported_claims(self):
        unavailable = {"status": "failed", "error": "provider unavailable", "claims": []}
        with patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(return_value=unavailable)):
            result = asyncio.run(demo_verifier.run_claim_verifier("af", {}, CHUNKS, EBM_HITS, "retrieved_ebm_generation"))
        self.assertNotEqual(result["status"], "ok")
        self.assertEqual(result["claims"], [])
        self.assertEqual(result["overall_claim_support"], 0.0)
        self.assertEqual(result["unsupported_claim_count"], 1)

    def test_provider_exception_message_is_not_echoed(self):
        with patch("lava.matching_tasks.claim_verify.execute_claim_verify",
                   new=AsyncMock(side_effect=RuntimeError("secret-provider-detail"))):
            result = asyncio.run(demo_verifier.run_claim_verifier("af", {}, CHUNKS, EBM_HITS, "retrieved_ebm_generation"))
        self.assertNotEqual(result["status"], "ok")
        self.assertNotIn("secret-provider-detail", str(result))

    def test_overlap_fallback_is_gone(self):
        self.assertFalse(hasattr(demo_verifier, "_deterministic_claim_verify"))


if __name__ == "__main__":
    unittest.main()
