# 模組定位: Fix 6 回歸測試（審查 r3c H-1、M-1；SAI 稽核 r3 H-1、L-5）：前端的固定文字與可及性。
# 主要責任:
#   1. 綠燈的範圍說明（rm_ui.js GREEN_SCOPE_NOTE）白話說出：只認得常見寫法、只查出血與過敏性休克、列出沒查的禁忌、
#      請醫師自己核對；醫師頁（app.js）、Medpilot（panels_split.js）都在綠燈時放上去；桌面浮窗的綠燈說明也一樣。
#   2. 浮窗的綠燈說明不再說「未偵測到明顯紅旗或禁忌訊號」（那句話說得比閘門的實際範圍大）。
#   3. ebm-rag admin 的 JSON 結果框（#query-output 等）鍵盤可以聚焦、有名字（axe scrollable-region-focusable）。
#   4. rm_ui.js 的 REASONS 每一個代碼都有後端程式真的產生（SAI 稽核 r3 L-5：medpilot_question_hard_contraindication 沒有）。
# 輸入契約: 只讀 repo 裡的檔案；不啟動服務。真的畫面在 tests/e2e test_23～test_25。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import re
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RM_UI = REPO_ROOT / "llmxx-server/static/js/rm_ui.js"
WIDGET_SRC = REPO_ROOT / "llmxx-client/apps/thin-capture-client/src"
# Fix 7（審查 r3d H-1、SAI 稽核 r4 M-1）：「只認得常見寫法」說得太多，改成「只認得詞表裡的出血寫法」，並分開出血事件與出血風險。
SCOPE_WORDS = ("只認得詞表裡的出血寫法", "出血事件與過敏性休克", "出血風險", "潰瘍", "血小板低", "凝血異常", "近期手術",
               "併用抗血小板或抗凝劑", "檢驗數值", "懷孕", "機械瓣膜", "腎或肝功能不全", "藥物交互作用", "核對病史")
OVERCLAIM = "只認得常見寫法"


def _python_sources():
    for root in ("ebm-rag/rag_core", "ebm-rag/app", "llmxx-server/server_app", "llmebm/app", "llmebm"):
        for path in (REPO_ROOT / root).rglob("*.py"):
            if "/tests/" not in path.as_posix():
                yield path
    yield REPO_ROOT / "llmebm/main_ebm.py"


class GreenScopeNoteTests(unittest.TestCase):
    def test_shared_note_names_the_real_scope(self):
        source = RM_UI.read_text(encoding="utf-8")
        match = re.search(r'var GREEN_SCOPE_NOTE = ((?:"[^"]*"\s*\+?\s*)+);', source)
        self.assertIsNotNone(match, "rm_ui.js must define GREEN_SCOPE_NOTE")
        note = "".join(re.findall(r'"([^"]*)"', match.group(1)))
        for words in SCOPE_WORDS:
            self.assertIn(words, note)
        self.assertNotIn(OVERCLAIM, note)
        self.assertIn("greenScopeNote: greenScopeNote", source)

    def test_doctor_page_shows_the_note_only_on_green(self):
        html = (REPO_ROOT / "llmxx-server/static/demo_latest.html").read_text(encoding="utf-8")
        app = (REPO_ROOT / "llmxx-server/static/js/app.js").read_text(encoding="utf-8")
        self.assertIn('id="greenScopeNote"', html)
        self.assertIn('if (light === "green") scopeNote.appendChild(RM.greenScopeNote());', app)
        self.assertIn('scopeNote.hidden = light !== "green";', app)

    def test_medpilot_green_answer_gets_the_note(self):
        panels = (REPO_ROOT / "llmebm/app/static/js/panels_split.js").read_text(encoding="utf-8")
        self.assertIn("if (light === 'green') message.appendChild(RM.greenScopeNote());", panels)

    def test_desktop_widget_green_comment_states_the_scope(self):
        if str(WIDGET_SRC) not in sys.path:
            sys.path.insert(0, str(WIDGET_SRC))
        source = (WIDGET_SRC / "llmxx_client_thin_capture/doctor_alert_widget.py").read_text(encoding="utf-8")
        self.assertNotIn("未偵測到明顯紅旗或禁忌訊號", source)
        self.assertNotIn("no obvious red flags or contraindication signals were detected", source)
        from llmxx_client_thin_capture import doctor_alert_widget as widget
        for words in SCOPE_WORDS:
            self.assertIn(words, widget.GREEN_SCOPE_NOTE["zh"])
        self.assertNotIn(OVERCLAIM, widget.GREEN_SCOPE_NOTE["zh"])
        self.assertIn("bleeding risk", widget.GREEN_SCOPE_NOTE["en"])
        self.assertNotIn("common wording", widget.GREEN_SCOPE_NOTE["en"])
        self.assertIn("scope = [GREEN_SCOPE_NOTE[self.language]] if light == \"green\" else []", source)
        self.assertIn("綠燈不代表沒有禁忌", widget.TEXT["zh"]["green_comment"])


class AdminJsonBoxFocusTests(unittest.TestCase):
    def test_every_scrollable_json_box_is_focusable_and_named(self):
        html = (REPO_ROOT / "ebm-rag/app/template/admin.html").read_text(encoding="utf-8")
        boxes = re.findall(r'<pre class="rag-json-box"[^>]*>', html)
        self.assertGreaterEqual(len(boxes), 4)
        for box in boxes:
            with self.subTest(box=box):
                self.assertIn('tabindex="0"', box)
                self.assertRegex(box, r'aria-label="[^"]+"')


class ReasonCodesHaveProducersTests(unittest.TestCase):
    def test_every_ui_reason_code_is_produced_by_a_service(self):
        source = RM_UI.read_text(encoding="utf-8")
        block = source[source.index("var REASONS = {"):source.index("var UNKNOWN_REASON")]
        codes = re.findall(r"^\s+([a-z0-9_]+):", block, flags=re.MULTILINE)
        self.assertGreater(len(codes), 30)
        python = "\n".join(path.read_text(encoding="utf-8") for path in _python_sources())
        unproduced = [code for code in codes if f'"{code}"' not in python and f"'{code}'" not in python]
        self.assertEqual(unproduced, [], f"REASONS entries that no service produces: {unproduced}")


if __name__ == "__main__":
    unittest.main()
