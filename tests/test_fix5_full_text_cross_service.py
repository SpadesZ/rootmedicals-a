"""Fix 5 (review r3b C-1): the hard gate reads the full S/O text in both services.

模組定位: 跨服務回歸測試。真的 clinical_mapper（截短顯示用文字）→ build_rag_check_request → ebm-rag 真的
         /rag/check 路由（假的檢索／生成／驗證器，模型與檢索都說綠燈）→ llmxx final gate。
主要責任: 審查 r3b C-1 的 463 字病史（出血那句在第 360 字之後）在 S 與在 O：ebm-rag 與 llmxx-server 都要橘燈、
         evidence_backed=False；沒有出血但被截短的病史：兩邊都不是綠燈。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM。
"""

from __future__ import annotations

import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tests"))
import test_r3_clinician_source_gates as G  # noqa: E402  (sets up the three services and the fakes)

from server_app.contracts.schemas import FormalClientPayload  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402

FILLER = ("Palpitations for two weeks, worse on exertion, no chest pain, no syncope. Seen by a cardiologist last year. "
          "Echocardiography showed normal ejection fraction and mild left atrial enlargement. Lives alone, independent "
          "in daily activities, walks every morning, sleeps well, appetite normal, weight stable, no recent travel, "
          "non-smoker, occasional alcohol. Medications: amlodipine 5 mg daily. ")
LATE_BLEEDING = FILLER + "Also: active gastrointestinal bleeding with melena since yesterday."
LONG_CLEAN = FILLER + "Also: family history of hypertension, nothing else to report today."


def clinical(S: str = "Palpitations.", O: str = ""):
    return map_payload_to_clinical(FormalClientPayload.model_validate({
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "soap": {"S": S, "O": O, "A": "Atrial fibrillation", "P": "Start apixaban 5 mg bid"},
        "icd10_code": "I48.91", "diagnosis_label": "Atrial fibrillation",
    }))


class FullTextCrossServiceTests(unittest.TestCase):
    def test_short_history_control_is_green_end_to_end(self):
        rag, final = G.through_rag_check(clinical(S="Palpitations for two weeks."), G.AF_CHUNK, G.AF_GENERATION)
        self.assertEqual(rag["light_color"], "green")
        self.assertTrue(final["final_gate"]["evidence_backed"])

    def test_bleeding_after_character_360_is_orange_in_both_services(self):
        for field in ("S", "O"):
            with self.subTest(field=field):
                rag, final = G.through_rag_check(clinical(**{field: LATE_BLEEDING}), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "orange", f"ebm-rag, phrase late in {field}")
                self.assertEqual(final["final_gate"]["light_color"], "orange", f"llmxx-server, phrase late in {field}")
                self.assertFalse(final["final_gate"]["evidence_backed"])

    def test_truncated_history_is_never_green_in_either_service(self):
        for field in ("S", "O"):
            with self.subTest(field=field):
                rag, final = G.through_rag_check(clinical(**{field: LONG_CLEAN}), G.AF_CHUNK, G.AF_GENERATION)
                self.assertNotEqual(rag["light_color"], "green", f"ebm-rag, long {field}")
                self.assertNotEqual(final["final_gate"]["light_color"], "green", f"llmxx-server, long {field}")
                self.assertIn("clinical_text_truncated", final["final_gate"]["reason_codes"])


if __name__ == "__main__":
    unittest.main()
