# 模組定位: Round 2 Fix-2 回歸測試（審查 N2、N3 在 llmxx-server 端的獨立防線）。
# 主要責任: 鎖定 llmxx-server 不只相信 ebm-rag 的判決欄位：
#   - evidence_backed 需要 evidence_basis.status == cited_high_grade，而且 llmxx-server 用 retrieval.chunks 的
#     metadata 自己重算「每一條主張都引用到高等級 chunk」（N2）；
#   - 醫師看到的 headline 只取 short_comment，必須非空且 supported；模型的 summary 欄位不顯示、不採信（N3）；
#   - demo_ 開頭的 warning code 視為 demo 結果，正式環境不綠（N2）。
# 輸入契約: 全部是合成資料；不連網、不呼叫 LLM。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import copy
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.contracts.schemas import ClinicalParse  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402

CLINICAL = ClinicalParse(
    dx="allergic rhinitis", tx="intranasal corticosteroid spray", hx="nasal congestion",
    icd_code="J30.9", icd10_code="J30.9", diagnosis_label="Allergic rhinitis, unspecified",
    dx_text="allergic rhinitis",
)
HIGH = {"chunk_id": "SYNTH_R2:chunk:000001", "paper_id": "SYNTH_R2", "doi": "10.5555/synthetic.r2.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1",
        "text": "Intranasal corticosteroids are recommended as first line therapy for allergic rhinitis."}
LOW = {"chunk_id": "SYNTH_R2:chunk:000002", "paper_id": "SYNTH_R2_LOW", "doi": "10.5555/synthetic.r2.2",
       "six_s_level": "Studies", "ocebm_level": "Level_4",
       "text": "In a case series, oral montelukast was associated with symptom improvement."}
UNVERIFIED = "Start high-dose oral prednisolone for 4 weeks; no need for steroid spray."


def production_hits(chunk=HIGH) -> dict:
    """An ebm-rag production result in the shape ebm-rag returns after its own gates."""
    return {
        "status": "ok", "query_id": "rag-q-r2-0001", "light_color": "green", "llmaaj_score": 95,
        "short_comment": "Intranasal corticosteroids are first line therapy.",
        "short_comment_claim_support": "supported", "evidence_sufficiency": "sufficient",
        "rag_comments": [{"topic": "Maintenance", "comment": "Intranasal corticosteroids are recommended first line.",
                          "evidence_level": "Level_1", "grade": "unknown", "claim_support": "supported",
                          # Round 3 Fix-3（審查 NEW-2）：ebm-rag 現在依驗證結果輸出每條主張的 supporting_chunk_ids。
                          "supporting_chunk_ids": [chunk["chunk_id"]],
                          "sources": [{"chunk_id": chunk["chunk_id"], "paper_id": chunk["paper_id"], "doi": chunk["doi"]}]}],
        "short_comment_supporting_chunk_ids": [chunk["chunk_id"]],
        "alternatives": [], "warnings": [],
        "claim_verify": {"verdict": "pass", "status": "ok", "overall_claim_support": 1.0, "contradiction_count": 0},
        "evidence_basis": {"status": "cited_high_grade", "cited_chunk_ids": [chunk["chunk_id"]]},
        "icd_gate": {"status": "pass", "code": "J30.9", "reason": ""},
        "retrieval": {"chunks": [dict(chunk)], "phases": []},
    }


def respond(hits: dict) -> dict:
    return build_success_response(session_id="s", client_session_id="c", correlation_id="r",
                                  clinical=CLINICAL, ebm_hits=copy.deepcopy(hits), adjudication={})


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class IndependentEvidenceGradeTests(unittest.TestCase):
    def assert_not_evidence_backed(self, response):
        gate = response["final_gate"]
        self.assertFalse(gate["evidence_backed"])
        self.assertNotEqual(gate["display_mode"], "evidence_backed")
        self.assertNotEqual(gate["light_color"], "green")

    def test_honest_production_result_is_evidence_backed(self):
        gate = respond(production_hits())["final_gate"]
        self.assertTrue(gate["evidence_backed"])
        self.assertEqual(gate["light_color"], "green")

    def test_missing_evidence_basis_is_not_evidence_backed(self):
        hits = production_hits()
        hits.pop("evidence_basis")
        response = respond(hits)
        self.assert_not_evidence_backed(response)
        self.assertIn("evidence_not_cited_high_grade", response["final_gate"]["reason_codes"])

    def test_low_grade_basis_reported_by_ebm_rag_is_not_evidence_backed(self):
        hits = production_hits()
        hits["evidence_basis"]["status"] = "cited_low_grade"
        self.assert_not_evidence_backed(respond(hits))

    def test_basis_claim_is_recomputed_from_retrieval_metadata(self):
        # ebm-rag (or anything upstream) says cited_high_grade, but the only cited chunk is a Level_4 case series.
        hits = production_hits(chunk=LOW)
        hits["rag_comments"][0]["evidence_level"] = "Level_1"
        hits["rag_comments"][0]["sources"][0].update({"six_s_level": "Summaries", "ocebm_level": "Level_1"})
        response = respond(hits)
        self.assert_not_evidence_backed(response)
        self.assertIn("evidence_not_cited_high_grade", response["final_gate"]["reason_codes"])

    def test_every_claim_needs_its_own_high_grade_chunk(self):
        hits = production_hits()
        hits["retrieval"]["chunks"].append(dict(LOW))
        hits["rag_comments"].append({"topic": "Other", "comment": "Oral montelukast is effective.",
                                     "claim_support": "supported",
                                     "sources": [{"chunk_id": LOW["chunk_id"], "paper_id": LOW["paper_id"]}]})
        self.assert_not_evidence_backed(respond(hits))


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class HeadlineTests(unittest.TestCase):
    def test_model_summary_is_never_displayed_or_trusted(self):
        hits = production_hits()
        hits["short_comment"] = ""
        hits["summary"] = UNVERIFIED
        hits["short_comment_claim_support"] = "supported"
        response = respond(hits)
        self.assertEqual(response["ebm"]["short_comment"], "")
        self.assertNotIn(UNVERIFIED, str(response["ebm"]))
        self.assertFalse(response["final_gate"]["evidence_backed"])
        self.assertIn("summary_claim_not_verified", response["final_gate"]["reason_codes"])

    def test_empty_headline_is_not_evidence_backed(self):
        hits = production_hits()
        hits["short_comment"] = ""
        hits["short_comment_claim_support"] = None
        gate = respond(hits)["final_gate"]
        self.assertFalse(gate["evidence_backed"])
        self.assertNotEqual(gate["light_color"], "green")


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class DemoWarningCodeTests(unittest.TestCase):
    def test_demo_warning_code_marks_the_payload_as_demo_outside_dev(self):
        for code in ("demo_synthetic_candidate_rejected", "demo_synthetic_candidate_failed", "demo_anything"):
            with self.subTest(code=code):
                hits = production_hits()
                hits["warnings"] = [{"code": code, "message": "synthetic"}]
                gate = respond(hits)["final_gate"]
                self.assertFalse(gate["evidence_backed"])
                self.assertNotEqual(gate["light_color"], "green")
                self.assertIn("demo_payload_not_allowed", gate["reason_codes"])


if __name__ == "__main__":
    unittest.main()
