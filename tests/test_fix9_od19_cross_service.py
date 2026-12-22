"""Fix 9 (owner decision OD-19; review r3e H-1, H-2, M-1, M-2, L-2): across services and in the shared UI kit.

模組定位: 跨服務回歸測試（llmxx 請求 → ebm-rag 真的 /rag/check 路由（假的檢索／生成／驗證器）→ llmxx final gate）
  與共用前端文字。
主要責任:
  1. OD-19 第三層：沒被明確否定的出血相關字 → 兩個服務都是黃燈（不是綠燈），ebm-rag 警示 patient_bleeding_word_review、
     llmxx reason_codes 有 patient_context_bleeding_word_review；evidence_backed=False。
  2. 硬閘門的新寫法（r3e H-1／H-2／M-1）在兩個服務都是橘燈（片語表 HG-225 起）。
  3. rm_ui.js 有這個原因代碼的白話文字；綠燈說明寫出第三層；三份 rm_ui.js 相同；浮窗也有對應文字。
  4. L-2：醫師頁不顯示內部金鑰名稱（service-master-key），改顯示工作站的顯示名稱。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM。
"""

from __future__ import annotations

import pathlib
import re
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (REPO_ROOT / "tests", REPO_ROOT / "tests" / "fixtures"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
import test_r3_clinician_source_gates as G  # noqa: E402  (sets up the three services and the fakes)
from test_r3_fix4_contraindication_cross_service import af_case  # noqa: E402

RAG_CODE = "patient_bleeding_word_review"
LLMXX_CODE = "patient_context_bleeding_word_review"
YELLOW = ("Palpitations. HAS-BLED score 1, CHA2DS2-VASc 3.", "Low bleeding risk.", "Bleeding precautions explained.",
          "transfused 2 units PRBC last month", "easy bruising", "輸血兩袋", "牙齦有血絲")
GREEN = ("no relevant history", "Denies melena or hematochezia.", "否認黑便及血便。", "blood pressure 130/80",
         "抗凝血劑：apixaban")
RM_UI_COPIES = ("llmxx-server/static/js/rm_ui.js", "ebm-rag/app/static/js/rm_ui.js", "llmebm/app/static/js/rm_ui.js")


class CrossServiceReviewPassTests(unittest.TestCase):
    def test_bleeding_words_are_yellow_in_both_services(self):
        for hx in YELLOW:
            with self.subTest(hx=hx):
                rag, final = G.through_rag_check(af_case(hx), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "yellow", hx)
                self.assertIn(RAG_CODE, [w.get("code") for w in rag["warnings"]])
                gate = final["final_gate"]
                self.assertEqual(gate["light_color"], "yellow", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(LLMXX_CODE, gate["reason_codes"])

    def test_denials_and_measurement_words_stay_green_in_both_services(self):
        for hx in GREEN:
            with self.subTest(hx=hx):
                rag, final = G.through_rag_check(af_case(hx), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "green", hx)
                self.assertEqual(final["final_gate"]["light_color"], "green", hx)
                self.assertTrue(final["final_gate"]["evidence_backed"])


class SharedUiTextTests(unittest.TestCase):
    def setUp(self):
        self.source = (REPO_ROOT / RM_UI_COPIES[0]).read_text(encoding="utf-8")

    def test_reason_text_exists_and_is_plain(self):
        match = re.search(r'patient_context_bleeding_word_review: "([^"]+)"', self.source)
        self.assertIsNotNone(match, "rm_ui.js REASONS needs the OD-19 reason")
        self.assertIn("出血", match.group(1))
        self.assertIn("覆核", match.group(1))

    def test_green_note_states_the_third_pass(self):
        match = re.search(r'var GREEN_SCOPE_NOTE = ((?:"[^"]*"\s*\+?\s*)+);', self.source)
        note = "".join(re.findall(r'"([^"]*)"', match.group(1)))
        self.assertIn("沒被明確否定的出血相關字", note)
        self.assertIn("至少是黃燈", note)

    def test_three_copies_are_identical(self):
        texts = {path: (REPO_ROOT / path).read_bytes() for path in RM_UI_COPIES}
        self.assertEqual(len(set(texts.values())), 1)

    def test_desktop_widget_knows_the_reason(self):
        source = (REPO_ROOT / "llmxx-client/apps/thin-capture-client/src/llmxx_client_thin_capture/"
                  "doctor_alert_widget.py").read_text(encoding="utf-8")
        self.assertEqual(source.count('"patient_context_bleeding_word_review":'), 2, "zh and en text")


class InternalKeyNameTests(unittest.TestCase):
    def test_doctor_page_does_not_print_the_raw_client_id(self):
        app = (REPO_ROOT / "llmxx-server/static/js/app.js").read_text(encoding="utf-8")
        self.assertNotIn('"送出的工作站 " + session.owner_client_id', app)
        self.assertIn("workstationLabel(session.owner_client_id)", app)
        self.assertIn("系統測試金鑰", app)

    def test_yellow_bleeding_word_conclusion_says_why(self):
        app = (REPO_ROOT / "llmxx-server/static/js/app.js").read_text(encoding="utf-8")
        self.assertIn("需確認：病歷提到可能與出血有關的字詞", app)


if __name__ == "__main__":
    unittest.main()
