"""Fix 10 (review r3f H-1, H-2, M-1, M-2, M-3; SAI audit r6 H-1, L-4): across services and in the shared UI text.

模組定位: 跨服務回歸測試（llmxx 請求 → ebm-rag 真的 /rag/check 路由（假的檢索／生成／驗證器）→ llmxx final gate）
  與共用前端文字。
主要責任:
  1. 片語表新列（HG-250～HG-277：否定清單後的真事件、部位＋血液、顏色／血塊／縮寫、換行）由
     tests/test_fix5_hard_gate_phrase_table.py 跑兩個服務橘燈；這裡另外跑第三層的新寫法：兩個服務都是黃燈。
  2. 換行是欄位界線：S 欄「過敏史：無\\n輸血史：有」兩個服務都是黃燈（llmxx 送給 ebm-rag 的原文保留換行）。
  3. 綠燈說明說的是真的：只認得字根表裡的字、表以外的寫法認不出來；三份 rm_ui.js 相同；浮窗 zh／en 同義。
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
YELLOW = ("心悸，目前輸血中，Hb 7.1。", "病人昨天輸了兩袋血液", "昨日輸注紅血球 2U", "胸痛：無/血絲痰", "藥物過敏：無、潛血 3+",
          "過敏史：無、輸血史：有", "外傷：無、瘀血多處", "無 / 輸血 2U", "大量瘀青", "尿液呈粉紅色", "pink urine",
          "No bleeding or bruising, petechiae noted", "過敏史：無\n輸血史：有")
GREEN = ("血液檢查正常", "血液科門診追蹤", "紅血球 4.5M", "Denies melena or hematochezia today",
         "No melena, hematochezia, or hematemesis.", "無輸血", "red rash on arms")
RM_UI_COPIES = ("llmxx-server/static/js/rm_ui.js", "ebm-rag/app/static/js/rm_ui.js", "llmebm/app/static/js/rm_ui.js")
WIDGET = REPO_ROOT / "llmxx-client/apps/thin-capture-client/src/llmxx_client_thin_capture/doctor_alert_widget.py"


class CrossServiceTests(unittest.TestCase):
    def test_third_pass_wordings_are_yellow_in_both_services(self):
        for hx in YELLOW:
            with self.subTest(hx=hx):
                rag, final = G.through_rag_check(af_case(hx), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "yellow", hx)
                self.assertIn(RAG_CODE, [w.get("code") for w in rag["warnings"]])
                gate = final["final_gate"]
                self.assertEqual(gate["light_color"], "yellow", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(LLMXX_CODE, gate["reason_codes"])

    def test_test_words_and_clear_denials_stay_green_in_both_services(self):
        for hx in GREEN:
            with self.subTest(hx=hx):
                rag, final = G.through_rag_check(af_case(hx), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "green", hx)
                self.assertEqual(final["final_gate"]["light_color"], "green", hx)


class GreenScopeNoteTests(unittest.TestCase):
    def _note(self) -> str:
        source = (REPO_ROOT / RM_UI_COPIES[0]).read_text(encoding="utf-8")
        match = re.search(r'var GREEN_SCOPE_NOTE = ((?:"[^"]*"\s*\+?\s*)+);', source)
        return "".join(re.findall(r'"([^"]*)"', match.group(1)))

    def test_note_says_only_the_stem_list_is_known(self):
        note = self._note()
        self.assertIn("字根表", note)
        self.assertIn("認不出來", note)
        self.assertIn("至少是黃燈", note)
        self.assertNotIn("病歷裡沒被明確否定的出血相關字（例如", note, "the old sentence claimed every bleeding word")

    def test_three_copies_are_identical(self):
        texts = {path: (REPO_ROOT / path).read_bytes() for path in RM_UI_COPIES}
        self.assertEqual(len(set(texts.values())), 1)

    def test_desktop_widget_says_the_same(self):
        source = WIDGET.read_text(encoding="utf-8")
        self.assertIn("字根表以外的寫法", source)
        self.assertIn("wordings outside the list", source)


if __name__ == "__main__":
    unittest.main()
