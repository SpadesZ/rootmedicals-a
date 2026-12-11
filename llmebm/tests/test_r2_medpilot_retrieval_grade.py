# 模組定位: Round 2 Fix-2 回歸測試（審查 N4、N6）：Medpilot 顯示的證據等級來自 retrieval metadata。
# 主要責任:
#   - 每段 evidence_level / grade 由被引用 chunk 的 ocebm_level / grade_baseline 決定，模型自報的
#     Level_1 · Grade_A 不會出現在只引用 Level_4 病例系列的段落（N4）。
#   - 只引用低等級證據時，回應標 evidence_grade=low_grade、段落 evidence_strength=low_grade，並附
#     low_grade_evidence 警示（前端顯示「低等級證據」）。
#   - 缺直接證據的 regex 備援涵蓋審查 N6 列出的改寫。
# 輸入契約: 合成的 ebm-rag payload（SYNTH_ id、10.5555 DOI）；不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import copy
import sys
import unittest
from pathlib import Path

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.medpilot import build_medpilot_response  # noqa: E402

LOW = {"chunk_id": "SYNTH_MPG:chunk:000002", "paper_id": "SYNTH_MPG_LOW", "doi": "10.5555/synthetic.mpg.2",
       "six_s_level": "Studies", "ocebm_level": "Level_4", "payload": {"guideline_title": "Synthetic case series"}}
HIGH = {"chunk_id": "SYNTH_MPG:chunk:000001", "paper_id": "SYNTH_MPG", "doi": "10.5555/synthetic.mpg.1",
        "payload": {"six_s_level": "Summaries", "ocebm_level": "Level_1", "grade_baseline": "A",
                    "guideline_title": "Synthetic guideline"}}


def rag_result(chunk, model_level="Level_1", model_grade="Grade_A", comment="Synthetic statement backed by the source."):
    return {
        "status": "ok", "query_id": "query-r2-grade", "short_comment": "Synthetic summary.",
        "rag_comments": [{"topic": "Synthetic topic", "comment": comment, "evidence_level": model_level,
                          "grade": model_grade, "sources": [{"chunk_id": chunk["chunk_id"]}],
                          "supporting_chunk_ids": [chunk["chunk_id"]]}],  # Round 3 Fix-3（審查 NEW-2）：ebm-rag 依驗證結果輸出 supporting_chunk_ids；Medpilot 的等級來自支持的 chunk。
        "short_comment_supporting_chunk_ids": [chunk["chunk_id"]],
        "warnings": [], "retrieval": {"chunks": [copy.deepcopy(chunk)]},
        "evidence_sufficiency": "sufficient", "claim_verify": {"verdict": "pass"},
        "short_comment_claim_support": "supported",
    }


class RetrievalGradeTests(unittest.TestCase):
    def test_low_grade_source_is_not_shown_as_level_1_grade_a(self):
        result = build_medpilot_response(rag_result(LOW))
        self.assertEqual(result["status"], "ok")
        section = result["sections"][0]
        self.assertEqual(section["evidence_level"], "Level_4")
        self.assertEqual(section["grade"], "unknown")
        self.assertEqual(section["evidence_strength"], "low_grade")
        self.assertEqual(result["evidence_grade"], "low_grade")
        self.assertIn("low_grade_evidence", [w["code"] for w in result["warnings"]])

    def test_high_grade_source_uses_retrieval_metadata_not_model_self_report(self):
        result = build_medpilot_response(rag_result(HIGH, model_level="Level_5", model_grade="Grade_C"))
        section = result["sections"][0]
        self.assertEqual(section["evidence_level"], "Level_1")
        self.assertEqual(section["grade"], "Grade_A")
        self.assertEqual(section["evidence_strength"], "high_grade")
        self.assertEqual(result["evidence_grade"], "high_grade")
        self.assertNotIn("low_grade_evidence", [w["code"] for w in result["warnings"]])


class IndirectEvidenceParaphraseTests(unittest.TestCase):
    def test_n6_paraphrases_fail_closed(self):
        for text in ("This recommendation is extrapolated from adult data.",
                     "Head-to-head comparisons have not been performed.",
                     "Support for this is based on expert opinion only.",
                     "The guideline does not specifically address this population."):
            with self.subTest(text=text):
                result = build_medpilot_response(rag_result(HIGH, comment=text))
                self.assertEqual(result["status"], "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
