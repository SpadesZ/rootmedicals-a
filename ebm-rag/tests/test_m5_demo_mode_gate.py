# 模組定位: Round 2 M5-1（審查 F1）demo 模式不能讓驗證變弱的回歸測試。
# 主要責任: 以假 LLM 跑 pipeline.run_query，鎖定：
#   - 請求裡的 demo_synthetic_fallback 只有 ROOTMEDICALS_ENV=dev 才有效；正式環境（vm、空值、local）一律無效。
#   - demo 模式下，引用段落寫「建議」、主張寫「不建議」，且 claim_verify 出錯時，不能是綠燈或 evidence_backed
#     （凍結版會用 45% 字詞重疊的備援把它判成 supported → green + evidence_backed）。
#   - demo 驗證器在 claim_verify 不可用時 fail closed，不再有字詞重疊備援。
#   - demo 模式也跑 production claim gate；demo 只能「標示」已經是綠燈的結果，不能把黃燈升成綠燈。
# 輸入契約: 全部是合成資料（SYNTH 開頭 id、10.5555 測試 DOI）。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫資料庫。
# ----------------------------------------------------------------------------------------------------

import asyncio
import copy
import os
import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import demo_verifier, pipeline  # noqa: E402

RECOMMENDED = {
    "chunk_id": "SYNTH_M5:chunk:000001", "paper_id": "SYNTH_M5", "doi": "10.5555/synthetic.m5.1",
    "six_s_level": "Summaries", "ocebm_level": "Level_1", "source_type": "guideline",
    "specialty": "ent", "disease": "allergic rhinitis", "is_guideline": True,
    "has_contraindication_terms": False, "token_count": 40, "score": 0.83,
    "text": "Intranasal corticosteroids are recommended as first line maintenance therapy for allergic rhinitis.",
}
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "icd10_code": "J30.9",
        "tx": "synthetic plan", "hx": "synthetic history"}
NEGATED_CLAIM = "Intranasal corticosteroids are not recommended as first line maintenance therapy for allergic rhinitis."


def generated(comment=NEGATED_CLAIM, light="green", score=95):
    return {
        "light_color": light,
        "llmaaj_score": score,
        "short_comment": "",
        "evidence_sufficiency": "sufficient",
        "rag_comments": [{
            "topic": "synthetic topic",
            "comment": comment,
            "evidence_level": "Level_1",
            "grade": "Grade_A",
            "sources": [{"chunk_id": "C1"}],
        }],
        "alternatives": [],
        "warnings": [],
    }


def run(generation, *, filters, env, claim_result=None, claim_side_effect=None):
    claim_mock = AsyncMock(return_value=claim_result, side_effect=claim_side_effect)
    environ = {k: v for k, v in os.environ.items() if k != "ROOTMEDICALS_ENV"}
    if env is not None:
        environ["ROOTMEDICALS_ENV"] = env
    with (
        patch.dict(os.environ, environ, clear=True),
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(RECOMMENDED)]})),
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate",
              new=AsyncMock(return_value={"status": "ok", "ebm_hits": copy.deepcopy(generation)})),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=claim_mock),
        patch("lava.matching_tasks.synthetic_ebm_candidate.execute_synthetic_ebm_candidate",
              new=AsyncMock(return_value={"status": "failed", "error": "synthetic disabled in test"})),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(pipeline, "record_query_audit", create=True),
    ):
        result = asyncio.run(pipeline.run_query("synthetic allergic rhinitis query", dict(CASE), dict(filters)))
    return result, claim_mock


class DemoModeCannotWeakenVerificationTests(unittest.TestCase):
    def test_f1_contradicted_claim_with_verifier_outage_is_not_green_in_demo_mode(self):
        # 審查 F1 的重現：來源「建議」、主張「不建議」、claim_verify 出錯。
        result, _ = run(generated(), filters={"demo_synthetic_fallback": True}, env="dev",
                        claim_side_effect=RuntimeError("simulated verifier outage"))
        self.assertNotEqual(result.get("light_color"), "green")
        self.assertNotEqual(result.get("display_mode"), "evidence_backed")
        verifier = result.get("demo_verifier") or {}
        claims = (verifier.get("claim_verification") or {}).get("claims") or []
        self.assertFalse(any(c.get("support") == "supported" for c in claims if isinstance(c, dict)),
                         "demo verifier must not invent support when the LLM verifier is down")

    def test_request_flag_is_ignored_outside_dev(self):
        for env in (None, "", "vm", "prod", "production", "local", "test"):
            with self.subTest(env=env):
                with patch.dict(os.environ, {"ROOTMEDICALS_ENV": env or ""}):
                    self.assertFalse(demo_verifier.demo_synthetic_fallback_enabled({"demo_synthetic_fallback": True}))
                result, claim_mock = run(generated(), filters={"demo_synthetic_fallback": True}, env=env,
                                         claim_side_effect=RuntimeError("simulated verifier outage"))
                self.assertNotIn("demo_verifier", result)
                self.assertNotEqual(result.get("light_color"), "green")

    def test_request_flag_is_honoured_only_in_dev(self):
        with patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev"}):
            self.assertTrue(demo_verifier.demo_synthetic_fallback_enabled({"demo_synthetic_fallback": True}))
            self.assertFalse(demo_verifier.demo_synthetic_fallback_enabled({}))

    def test_demo_verifier_fails_closed_without_llm_verifier(self):
        ebm_hits = generated()
        ebm_hits["rag_comments"][0]["sources"] = [{"chunk_id": RECOMMENDED["chunk_id"]}]
        with patch("lava.matching_tasks.claim_verify.execute_claim_verify",
                   new=AsyncMock(side_effect=RuntimeError("down"))):
            scored = asyncio.run(demo_verifier.score_candidate(
                dx_summary="allergic rhinitis", case_context=dict(CASE), chunks=[dict(RECOMMENDED)],
                ebm_hits=ebm_hits, candidate_kind="retrieved_ebm_generation", validation_errors=[]))
        self.assertEqual(scored["verdict"], "reject")
        self.assertIn("claim_verifier_not_ready", scored["hard_fail_reasons"])
        self.assertNotEqual(scored["claim_verification"].get("status"), "ok")

    def test_demo_mode_cannot_raise_a_production_yellow_to_green(self):
        # 模型自報黃燈、claim_verify 全部 supported：production 規則是黃燈，demo 不能把它升綠。
        supported = {"status": "ok", "claims": [{"claim_index": 0, "support": "supported",
                                                 "supporting_chunk_ids": [RECOMMENDED["chunk_id"]]},
                                                {"claim_index": 1, "support": "supported",
                                                 "supporting_chunk_ids": [RECOMMENDED["chunk_id"]]}],
                     "overall_claim_support": 1.0, "unsupported_claim_count": 0, "contradiction_count": 0}
        comment = "Intranasal corticosteroids are recommended as first line maintenance therapy for allergic rhinitis."
        result, _ = run(generated(comment=comment, light="yellow", score=80),
                        filters={"demo_synthetic_fallback": True}, env="dev", claim_result=supported)
        self.assertNotEqual(result.get("light_color"), "green")
        self.assertNotEqual(result.get("display_mode"), "evidence_backed")


if __name__ == "__main__":
    unittest.main()
