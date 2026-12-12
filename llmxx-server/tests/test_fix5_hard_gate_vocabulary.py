# 模組定位: Fix 5 回歸測試（審查 r3b H-2；SAI 稽核 r2 H-1）：llmxx-server 本機硬禁忌閘門的詞彙涵蓋。
# 主要責任: tests/fixtures/hard_gate_bleeding_phrases.tsv 的每一列寫在醫師原文 S 欄，經真的 clinical_mapper，
#   本機閘門都要命中；即使 ebm-rag 回綠燈，final gate 也是橘燈、evidence_backed=False。
#   結構化旗標（labs.active_bleeding，可能由 LLM 補強寫入）也算硬禁忌。
# 輸入契約: 合成資料；不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LLMXX_ROOT = Path(__file__).resolve().parents[1]
for path in (LLMXX_ROOT, LLMXX_ROOT.parent / "tests" / "fixtures"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import hard_gate_table  # noqa: E402
from server_app.contracts.schemas import ClinicalParse, FormalClientPayload  # noqa: E402
from server_app.core import contraindication_rules as rules  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402
from server_app.core.clinical_safety import patient_context_hard_contraindication  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402

HIGH_CHUNK = {"chunk_id": "C1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "pmid": "1", "six_s_level": "Summaries",
              "ocebm_level": "Level_1", "source_type": "guideline", "specialty": "cardiology",
              "disease": "atrial fibrillation", "text": "Apixaban is recommended for stroke prevention in AF."}
CLAIM = "Apixaban is recommended for stroke prevention in atrial fibrillation."
GREEN_HITS = {
    "query_id": "q1", "light_color": "green", "short_comment": CLAIM, "evidence_sufficiency": "sufficient",
    "short_comment_claim_support": "supported", "short_comment_supporting_chunk_ids": ["C1"],
    "evidence_basis": {"status": "cited_high_grade"},
    "claim_verify": {"verdict": "pass", "overall_claim_support": 1.0},
    "rag_comments": [{"topic": "Anticoagulation", "comment": CLAIM, "claim_support": "supported",
                      "supporting_chunk_ids": ["C1"], "sources": [{"chunk_id": "C1", "paper_id": "SYN_AF",
                                                                   "doi": "10.5555/syn.af.1", "pmid": "1"}]}],
    "retrieval": {"phases": [], "chunks": [HIGH_CHUNK]},
    "icd_gate": {"status": "pass", "code": "I48.91"},
}


def payload(s: str) -> FormalClientPayload:
    return FormalClientPayload.model_validate({
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "soap": {"S": s, "O": "", "A": "Atrial fibrillation", "P": "Start apixaban 5 mg bid"},
        "icd10_code": "I48.91", "diagnosis_label": "Atrial fibrillation",
    })


def final_for(clinical: ClinicalParse) -> dict:
    import copy
    return build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=clinical,
                                  ebm_hits=copy.deepcopy(GREEN_HITS), adjudication={})["final_gate"]


class PhraseTableTests(unittest.TestCase):
    def test_control_is_green(self):
        gate = final_for(map_payload_to_clinical(payload("Palpitations for two weeks, no relevant history.")))
        self.assertEqual(gate["light_color"], "green", gate)
        self.assertTrue(gate["evidence_backed"])

    def test_every_table_row_is_orange_even_when_ebm_rag_says_green(self):
        table = hard_gate_table.rows()
        self.assertGreaterEqual(len(table), 80)
        for row_id, _lang, phrase, _note in table:
            with self.subTest(row=row_id, phrase=phrase):
                self.assertTrue(rules.find_unnegated(phrase, rules.HARD_KEYWORDS), f"{row_id} {phrase!r}")
                clinical = map_payload_to_clinical(payload(phrase))
                self.assertTrue(patient_context_hard_contraindication(clinical), f"{row_id} {phrase!r}")
                gate = final_for(clinical)
                self.assertEqual(gate["light_color"], "orange", f"{row_id} {phrase!r}")
                self.assertFalse(gate["evidence_backed"])


class StructuredFlagTests(unittest.TestCase):
    def test_lab_flag_from_model_enrichment_is_a_hard_contraindication(self):
        clinical = ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="apixaban",
                                 hx="no relevant history", icd10_code="I48.91",
                                 labs={"active_bleeding": True})
        self.assertTrue(patient_context_hard_contraindication(clinical))
        self.assertEqual(final_for(clinical)["light_color"], "orange")


if __name__ == "__main__":
    unittest.main()
