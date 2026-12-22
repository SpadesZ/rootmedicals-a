# 模組定位: Fix 9 回歸測試（擁有者決定 OD-19；審查 r3e H-1、H-2、M-1、M-2）：llmxx-server 的 final gate。
# 主要責任:
#   1. 審查 r3e H-1 的 10 句、H-2 抗凝禁忌（不論語序）、M-1 雙重否定與限時否定 → 本機硬閘門橘燈、evidence_backed=False。
#   2. OD-19 第三層：病人端文字有沒被明確否定的出血相關字 → 至少黃燈（green 降 yellow），reason_codes 有
#      patient_context_bleeding_word_review，final_gate.bleeding_review_word 寫出是哪一類字（不存病歷原文），
#      evidence_backed=False；這一層不是 hard fail（不改 status），也不會把橘燈降成黃燈。
#   3. M-2：HAS-BLED、bleeding risk 這類寫法不再是橘燈（最多黃燈）；明確否認（Denies melena or hematochezia）維持綠燈。
#   4. 讀完整原文：出血字寫在第 360 字之後（顯示文字被截短）也看得到；降級回應（RAG 失敗）也帶這個原因代碼。
# 輸入契約: 全部合成資料；不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_m5_production_evidence_backed as base  # noqa: E402
from server_app.contracts.schemas import FormalClientPayload  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402
from server_app.core import clinical_safety  # noqa: E402
from server_app.core.response_builder import build_degraded_response, build_success_response  # noqa: E402

REVIEW_CODE = "patient_context_bleeding_word_review"
HARD_CODE = "patient_context_hard_contraindication"

R3E_H1 = (
    "Melanotic stools since yesterday.",
    "Heme-positive stool on rectal exam.",
    "Stool OB (+).",
    "糞便潛血：陽性。",
    "大便黑色兩天。",
    "胃鏡後傷口仍未止血。",
    "吐咖啡色物一次。",
    "昨日腦\u5c80血住院。",
    "Fresh PR blood this morning.",
    "Wound oozing at the incision site.",
)
R3E_H2 = ("Palpitations. Anticoagulation contraindicated per neurology.", "抗凝血劑禁忌（神經科會診）。",
          "DOAC contraindicated", "禁用抗凝血劑", "contraindication: anticoagulation", "CI to anticoagulation")
R3E_M1 = ("Not without bleeding after polypectomy.", "並非無出血，昨日仍有滲。", "不是沒有出血",
          "No bleeding in the last 2 hours", "no bleeding x 2 days")
RISK_WORDING = ("Palpitations. HAS-BLED score 1, CHA2DS2-VASc 3.", "Low bleeding risk.", "Bleeding precautions explained.",
                "出血風險高")
DENIALS = ("Denies melena or hematochezia.", "否認黑便及血便。")
REVIEW_ONLY = ("transfused 2 units PRBC last month", "easy bruising", "some spotting", "輸血兩袋", "牙齦有血絲")
GREEN = ("nasal congestion", "blood pressure 130/80", "hemodynamically stable", "抗凝血劑：apixaban", "Stool OB (-).",
         "高血壓、血脂異常")


def final_gate(hx: str, **update) -> dict:
    clinical = base.CLINICAL.model_copy(update=dict({"hx": hx}, **update))
    return build_success_response(session_id="s", client_session_id="c", correlation_id="r",
                                  clinical=clinical, ebm_hits=base._production_hits(), adjudication={})["final_gate"]


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class HardGateTests(unittest.TestCase):
    def test_control_is_green(self):
        gate = final_gate("nasal congestion")
        self.assertEqual(gate["light_color"], "green")
        self.assertTrue(gate["evidence_backed"])

    def test_r3e_h1_h2_m1_are_orange(self):
        for hx in R3E_H1 + R3E_H2 + R3E_M1:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "orange", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(HARD_CODE, gate["reason_codes"])
                self.assertNotIn(REVIEW_CODE, gate["reason_codes"])


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class BleedingWordReviewTests(unittest.TestCase):
    def test_risk_wording_and_review_words_are_yellow_with_a_reason(self):
        for hx in RISK_WORDING + REVIEW_ONLY:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "yellow", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(REVIEW_CODE, gate["reason_codes"])
                self.assertNotIn(HARD_CODE, gate["reason_codes"])
                self.assertNotIn(REVIEW_CODE, gate.get("hard_fail_reasons", []))
                self.assertTrue(gate.get("bleeding_review_word"), gate)
                self.assertLessEqual(len(gate["bleeding_review_word"]), 40)

    def test_denials_and_non_bleeding_blood_words_stay_green(self):
        for hx in DENIALS + GREEN:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "green", hx)
                self.assertNotIn(REVIEW_CODE, gate["reason_codes"])

    def test_plan_field_is_read(self):
        gate = final_gate("nasal congestion", tx="intranasal corticosteroid spray; transfuse 1 unit PRBC if Hb < 7")
        self.assertEqual(gate["light_color"], "yellow")
        self.assertIn(REVIEW_CODE, gate["reason_codes"])

    def test_degraded_response_carries_the_reason(self):
        clinical = base.CLINICAL.model_copy(update={"hx": "Low bleeding risk."})
        gate = build_degraded_response(session_id="s", client_session_id="c", correlation_id="r", clinical=clinical,
                                       error_code="rag_timeout")["final_gate"]
        self.assertEqual(gate["light_color"], "yellow")
        self.assertIn(REVIEW_CODE, gate["reason_codes"])

    def test_review_word_after_the_display_limit_is_seen(self):
        long_s = "Palpitations for two weeks, no chest pain, no syncope. " * 8 + "Transfused 2 units last week."
        payload = FormalClientPayload.model_validate({
            "schema_version": "llmxx-client-local-ocr.v0.1", "session_id": "fix9-long", "source": "test",
            "input_origin": "test", "patient_uid": "SYNTHETIC-0009", "icd10_code": "I48.91",
            "soap": {"S": long_s, "O": "", "A": "Atrial fibrillation", "P": "Start apixaban 5 mg bid"}})
        clinical = map_payload_to_clinical(payload)
        self.assertNotIn("Transfused", clinical.hx)
        self.assertEqual(clinical_safety.patient_context_hard_contraindication(clinical), "")
        self.assertTrue(getattr(clinical, "source_bleeding_review_word", ""), "full text must be read before truncation")
        self.assertTrue(clinical_safety.patient_context_bleeding_word(clinical))


if __name__ == "__main__":
    unittest.main()
