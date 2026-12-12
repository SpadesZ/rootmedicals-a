# 模組定位: Fix 5 回歸測試（審查 r3b H-1）：Medpilot 問題裡描述的病人要過病人端硬禁忌閘門。
# 主要責任:
#   1. llmebm 把問題文字放進送 ebm-rag 的 case_context（以前送 {}，ebm-rag 的病人端閘門什麼都看不到）。
#   2. ebm-rag 判定橘燈（light_color=orange 或 contraindication_hard_gate 警示）時，Medpilot 回應標 safety_review=true，
#      禁忌警示排第一；高等級證據也不會讓前端顯示綠燈（瀏覽器端看 safety_review）。
#   3. 前端 panels_split.js 的燈號判斷要讀 safety_review。
# 輸入契約: 合成的 ebm-rag 回應；_post_rag_json 被替換，不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.medpilot import build_medpilot_response  # noqa: E402
from test_medpilot_contract import evidence_payload  # noqa: E402

QUESTIONS = (
    "Apixaban for atrial fibrillation in a patient with active GI bleeding now?",
    "心房顫動病人上週腦溢血，現在可以開 apixaban 嗎？",
)


def high_grade(payload: dict) -> dict:
    payload["retrieval"]["chunks"][0]["ocebm_level"] = "Level_1"
    return payload


class QuestionReachesThePatientGateTests(unittest.TestCase):
    def test_question_text_is_sent_as_case_context(self):
        import main_ebm

        captured = {}

        def fake_post(path, payload, **kwargs):
            captured["path"] = path
            captured["payload"] = payload
            return {}

        for question in QUESTIONS:
            with self.subTest(question=question), patch.object(main_ebm, "_post_rag_json", new=fake_post):
                main_ebm._post_medpilot_query(question)
                self.assertEqual(captured["path"], "/api/v1/rag/query")
                context = captured["payload"]["case_context"]
                self.assertIn(question, [str(value) for value in context.values()],
                              "the question must reach ebm-rag's patient hard gate")


class HardGateIsNeverGreenTests(unittest.TestCase):
    def test_control_high_grade_answer_is_not_flagged(self):
        result = build_medpilot_response(high_grade(evidence_payload()))
        self.assertEqual(result["evidence_grade"], "high_grade")
        self.assertFalse(result["safety_review"])

    def test_orange_from_ebm_rag_marks_the_answer_for_review(self):
        for change in ({"light_color": "orange"},
                       {"warnings": [{"code": "contraindication_hard_gate", "message": "x"}]}):
            with self.subTest(change=change):
                payload = high_grade(evidence_payload())
                payload.update(change)
                result = build_medpilot_response(payload)
                self.assertEqual(result["kind"], "evidence_answer")
                self.assertTrue(result["safety_review"])
                self.assertEqual(result["warnings"][0]["code"], "contraindication_hard_gate")

    def test_browser_reads_safety_review_before_evidence_grade(self):
        source = (LLMEBM_ROOT / "app" / "static" / "js" / "panels_split.js").read_text(encoding="utf-8")
        start = source.index("const strengthLight")
        body = source[start:source.index("};", start)]
        self.assertIn("safety_review", body)
        self.assertLess(body.index("safety_review"), body.index("evidence_grade"))


if __name__ == "__main__":
    unittest.main()
