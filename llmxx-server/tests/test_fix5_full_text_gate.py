# 模組定位: Fix 5 回歸測試（審查 r3b C-1）：硬禁忌閘門看醫師寫的「完整」S/O/A/P，欄位被截短時不能是綠燈。
# 主要責任:
#   1. 「active gastrointestinal bleeding」寫在 S（或 O、P、A）第 360 字之後：clinical_mapper 截短顯示用文字，
#      但本機閘門讀全文 → final gate 橘燈、evidence_backed=False（ebm-rag 回綠燈也一樣）。
#   2. 任何欄位被截短（沒有禁忌詞）→ 不是綠燈，reason_codes 有 clinical_text_truncated，final_gate.truncated_fields 列出欄位。
#   3. LLM 補強（clinical_soap_parse 改寫 hx）不會讓全文閘門失效。
#   4. 送 ebm-rag 的 clinician_source 帶全文（讓 ebm-rag 自己的閘門也看全文）；存進 state DB 的 rag_request_json
#      不保存 clinician_source 的全文（只留欄位名與雜湊）。
# 輸入契約: 合成資料；不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
import copy
import json
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

LLMXX_ROOT = Path(__file__).resolve().parents[1]
if str(LLMXX_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMXX_ROOT))

from server_app.api import main  # noqa: E402
from server_app.contracts.schemas import FormalClientPayload  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402
from server_app.core.clinical_safety import patient_context_hard_contraindication  # noqa: E402
from server_app.core.response_builder import build_degraded_response, build_success_response  # noqa: E402
from server_app.integrations import rag_client  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_fix5_hard_gate_vocabulary import GREEN_HITS  # noqa: E402

# 審查 r3b C-1 的原句：463 字的 S，出血那句在第 360 字之後。
FILLER = ("Palpitations for two weeks, worse on exertion, no chest pain, no syncope. Seen by a cardiologist last year. "
          "Echocardiography showed normal ejection fraction and mild left atrial enlargement. Lives alone, independent "
          "in daily activities, walks every morning, sleeps well, appetite normal, weight stable, no recent travel, "
          "non-smoker, occasional alcohol. Medications: amlodipine 5 mg daily. ")
LATE_BLEEDING = FILLER + "Also: active gastrointestinal bleeding with melena since yesterday."
LONG_CLEAN = FILLER + "Also: family history of hypertension, nothing else to report today."


def payload(S: str = "Palpitations.", O: str = "", A: str = "Atrial fibrillation",
            P: str = "Start apixaban 5 mg bid") -> FormalClientPayload:
    return FormalClientPayload.model_validate({
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "soap": {"S": S, "O": O, "A": A, "P": P},
        "icd10_code": "I48.91", "diagnosis_label": "Atrial fibrillation",
    })


def final_for(clinical) -> dict:
    return build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=clinical,
                                  ebm_hits=copy.deepcopy(GREEN_HITS), adjudication={})["final_gate"]


def enrich(clinical, model_result: dict):
    result = types.SimpleNamespace(ok=True, result=dict(model_result, status="ok"))
    p = types.SimpleNamespace(soap=types.SimpleNamespace(model_dump=lambda: {}),
                              vital_signs=types.SimpleNamespace(model_dump=lambda: {}))
    with patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=result)):
        return asyncio.run(main._maybe_enrich_clinical_parse(p, clinical))


class FullTextGateTests(unittest.TestCase):
    def test_reviewer_phrase_sits_after_the_display_cut(self):
        self.assertGreater(LATE_BLEEDING.index("active gastrointestinal bleeding"), 360)

    def test_short_history_control_is_green(self):
        gate = final_for(map_payload_to_clinical(payload(S="Palpitations for two weeks.")))
        self.assertEqual(gate["light_color"], "green")
        self.assertTrue(gate["evidence_backed"])
        self.assertNotIn("clinical_text_truncated", gate["reason_codes"])

    def test_bleeding_after_the_cut_is_orange_in_every_field(self):
        for field in ("S", "O", "P"):
            with self.subTest(field=field):
                kwargs = {field: LATE_BLEEDING}
                clinical = map_payload_to_clinical(payload(**kwargs))
                self.assertTrue(patient_context_hard_contraindication(clinical), field)
                gate = final_for(clinical)
                self.assertEqual(gate["light_color"], "orange", field)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn("patient_context_hard_contraindication", gate["reason_codes"])
                self.assertIn(field, gate["truncated_fields"])

    def test_bleeding_after_the_cut_in_assessment_is_orange(self):
        long_a = "Atrial fibrillation. " + "x" * 260 + " active bleeding from gastric ulcer"
        gate = final_for(map_payload_to_clinical(payload(A=long_a)))
        self.assertEqual(gate["light_color"], "orange")
        self.assertIn("A", gate["truncated_fields"])

    def test_any_truncated_field_blocks_green(self):
        for field in ("S", "O", "P"):
            with self.subTest(field=field):
                gate = final_for(map_payload_to_clinical(payload(**{field: LONG_CLEAN})))
                self.assertNotEqual(gate["light_color"], "green", field)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn("clinical_text_truncated", gate["reason_codes"])
                self.assertEqual(gate["truncated_fields"], [field])

    def test_degraded_response_marks_truncation_and_full_text_hit(self):
        clinical = map_payload_to_clinical(payload(S=LATE_BLEEDING))
        response = build_degraded_response(session_id="s", client_session_id="c", correlation_id="x",
                                           clinical=clinical, error_code="rag_timeout")
        self.assertEqual(response["final_gate"]["light_color"], "orange")
        self.assertIn("clinical_text_truncated", response["final_gate"]["reason_codes"])
        self.assertEqual(response["final_gate"]["truncated_fields"], ["S"])

    def test_model_rewrite_does_not_remove_the_full_text_gate(self):
        enriched = enrich(map_payload_to_clinical(payload(S=LATE_BLEEDING)), {"hx": "palpitations, no other history"})
        self.assertEqual(enriched.hx, "palpitations, no other history")
        gate = final_for(enriched)
        self.assertEqual(gate["light_color"], "orange")
        self.assertIn("S", gate["truncated_fields"])

    def test_full_text_never_appears_in_the_response(self):
        clinical = map_payload_to_clinical(payload(S=LATE_BLEEDING))
        response = build_success_response(session_id="s", client_session_id="c", correlation_id="x",
                                          clinical=clinical, ebm_hits=copy.deepcopy(GREEN_HITS), adjudication={})
        self.assertNotIn("melena since yesterday", json.dumps(response, ensure_ascii=False))


class RagRequestTests(unittest.TestCase):
    def test_clinician_source_carries_the_full_text_to_ebm_rag(self):
        clinical = map_payload_to_clinical(payload(S=LATE_BLEEDING))
        body = rag_client.build_rag_check_request(clinical)
        self.assertIn("active gastrointestinal bleeding", body["clinician_source"]["hx"])
        self.assertNotIn("active gastrointestinal bleeding", body["hx"])  # retrieval text stays short
        self.assertEqual(body["clinician_text_truncated"], ["S"])

    def test_stored_request_does_not_keep_the_full_text(self):
        clinical = map_payload_to_clinical(payload(S=LATE_BLEEDING))
        stored = json.dumps(rag_client.request_for_storage(rag_client.build_rag_check_request(clinical)),
                            ensure_ascii=False)
        self.assertNotIn("melena since yesterday", stored)
        self.assertIn('"clinician_source"', stored)


if __name__ == "__main__":
    unittest.main()
