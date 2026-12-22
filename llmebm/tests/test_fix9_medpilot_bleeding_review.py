# 模組定位: Fix 9 回歸測試（擁有者決定 OD-19；審查 r3e H-1、L-1）：Medpilot。
# 主要責任:
#   1. ebm-rag 的 OD-19 第三層警示（patient_bleeding_word_review）→ Medpilot 回應 safety_caution=true、
#      警示排在硬禁忌之後的第一則、白話說明；高等級證據也不會讓前端顯示綠燈（瀏覽器端看 safety_caution → 黃燈）。
#   2. 硬禁忌（橘燈）時 safety_review 仍優先；safety_caution 不改變任何「不顯示答案」的判斷。
#   3. L-1：Medpilot 面板（role=dialog）按 Esc 關閉，焦點回到 medpilot-fab（真的按鍵在 e2e test_32）。
# 輸入契約: 合成的 ebm-rag 回應；不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import sys
import unittest
from pathlib import Path

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.medpilot import WARNING_TEXT, build_medpilot_response  # noqa: E402
from test_medpilot_contract import evidence_payload  # noqa: E402

REVIEW = {"code": "patient_bleeding_word_review", "type": "safety_caution", "term": "transfus*", "message": "x"}


def high_grade(payload: dict) -> dict:
    payload["retrieval"]["chunks"][0]["ocebm_level"] = "Level_1"
    return payload


class BleedingWordReviewTests(unittest.TestCase):
    def test_control_has_no_caution(self):
        result = build_medpilot_response(high_grade(evidence_payload()))
        self.assertEqual(result["evidence_grade"], "high_grade")
        self.assertFalse(result["safety_caution"])

    def test_review_warning_marks_the_answer_and_comes_first(self):
        payload = high_grade(evidence_payload())
        payload["warnings"] = [{"code": "contraindication_caution_detected", "message": "x"}, dict(REVIEW)]
        result = build_medpilot_response(payload)
        self.assertEqual(result["kind"], "evidence_answer")
        self.assertTrue(result["safety_caution"])
        self.assertFalse(result["safety_review"])
        self.assertEqual(result["warnings"][0]["code"], "patient_bleeding_word_review")
        self.assertIn("出血", result["warnings"][0]["message"])
        self.assertNotIn("transfus", result["warnings"][0]["message"], "the internal stem label is not shown")

    def test_hard_gate_still_first(self):
        payload = high_grade(evidence_payload())
        payload["light_color"] = "orange"
        payload["warnings"] = [dict(REVIEW), {"code": "contraindication_hard_gate", "message": "x"}]
        result = build_medpilot_response(payload)
        self.assertTrue(result["safety_review"])
        self.assertEqual(result["warnings"][0]["code"], "contraindication_hard_gate")

    def test_message_is_plain(self):
        text = WARNING_TEXT["patient_bleeding_word_review"]
        self.assertIn("出血", text)
        self.assertIn("覆核", text)


class FrontendTests(unittest.TestCase):
    def setUp(self):
        self.panels = (LLMEBM_ROOT / "app/static/js/panels_split.js").read_text(encoding="utf-8")

    def test_caution_answer_is_never_green_in_the_browser(self):
        self.assertIn("if (payload.safety_caution === true) return 'yellow';", self.panels)
        self.assertLess(self.panels.index("if (payload.safety_review === true) return 'orange';"),
                        self.panels.index("if (payload.safety_caution === true) return 'yellow';"))

    def test_escape_closes_the_dialog_and_returns_focus(self):
        self.assertIn("event.key === 'Escape'", self.panels)
        self.assertIn("closeMedpilot", self.panels)


if __name__ == "__main__":
    unittest.main()
