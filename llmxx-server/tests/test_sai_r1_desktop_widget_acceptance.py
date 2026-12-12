# 模組定位: SAI 稽核 r1（H-3）桌面浮窗（thin-capture client 的 DoctorAlertWidget）的前端驗收測試，
#   和網頁一樣嚴格（OD-10「前端一樣重要」）。對照 docs/commercial-grade/UX_TASKS.md 的 T9 與 W1～W8。
# 主要責任: 用真的 PySide6 視窗（offscreen 平台）檢查醫師看得到的東西：
#   W1／F7  病歷文字（OCR 讀到的 Dx／Tx）一律當純文字，不當 HTML（網頁的對照是 e2e test_10）。
#   W2／F4  視窗在任何字級（A－～A＋）、收合或展開都放得進目前螢幕的可用範圍。
#   W3／F5  每個可操作的元件都能用 Tab 走到，而且有讀得出來的名稱（不是只有符號）。
#   W4／F5  詳情與文獻來源可以只用鍵盤打開（不只靠滑鼠點浮窗）。
#   W5／U4  醫師畫面不出現系統原因代碼、session id、分數。
#   W6／F8  燈號同時用圖示＋文字＋顏色；灰燈的字和網頁 rm_ui.js 一樣是「無法判讀」。
#   W7／U5  處理中、流程錯誤兩種狀態各有自己的字，錯誤時不問採用與否。
# 輸入契約: 合成病例；不連網、不呼叫模型。QT_QPA_PLATFORM=offscreen。
# CI: job「desktop widget (PySide6 offscreen, py3.12)」裝 PySide6 並設 ROOTMEDICALS_REQUIRE_QT=1，
#   這時沒有 PySide6 會讓測試失敗而不是跳過。其他 job 沒有 PySide6 時才跳過。
# 這裡跑不到的（要 Windows 實機）：真的 HIS 視窗旁的定位、Ctrl+Alt+G 熱鍵、螢幕擷取、DPI 縮放、
#   Windows 工作列最小化與還原、螢幕閱讀器（NVDA／朗讀程式）實際朗讀。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import os
import re
import sys
import unittest
from pathlib import Path

SERVER_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVER_ROOT.parent
sys.path.insert(0, str(REPO_ROOT / "llmxx-client/apps/thin-capture-client/src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from llmxx_client_thin_capture import doctor_alert_widget as widget  # noqa: E402

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    HAVE_QT = True
except Exception:  # noqa: BLE001
    HAVE_QT = False

REQUIRE_QT = os.environ.get("ROOTMEDICALS_REQUIRE_QT") == "1"
NETWORK = {"endpoint_url": "http://127.0.0.1:18480/api/intake", "api_key_env_var": "LLMXX_SERVER_API_KEY"}
INTERNAL_CODES = ("contraindication_hard_gate", "local_hard_gate", "patient_context_hard_contraindication",
                  "evidence_not_cited_high_grade", "claim_not_supported_by_high_grade_evidence")
HOSTILE = "<b>AF</b><img src='file:///etc/passwd'><a href='http://evil.example/'>click</a>"


def _response(light, *, dx="atrial fibrillation", tx="apixaban 5 mg bid", session_id="srv-secret-77"):
    return {
        "status": "success",
        "session_id": session_id,
        "clinical_parse": {"dx": dx, "icd_code": "I48.91", "tx": tx, "hx": "-"},
        "ebm": {"short_comment": "synthetic", "llmaaj_score": 93,
                "rag_comments": [{"topic": "AF", "sources": [{"chunk_id": "paper-af:chunk:1", "paper_id": "paper-af",
                                                              "title": "Synthetic AF guideline", "journal": "Synthetic J",
                                                              "publication_year": "2026"}]}]},
        "final_gate": {"light_color": light, "evidence_backed": light == "green", "score": 93,
                       "reason_codes": list(INTERNAL_CODES[:2]), "hard_fail_reasons": [INTERNAL_CODES[2]]},
    }


class QtPresenceTests(unittest.TestCase):
    def test_qt_is_installed_where_the_widget_job_requires_it(self):
        if REQUIRE_QT:
            self.assertTrue(HAVE_QT, "ROOTMEDICALS_REQUIRE_QT=1 but PySide6 cannot be imported")


@unittest.skipUnless(HAVE_QT or REQUIRE_QT, "PySide6 not installed")
class DesktopWidgetAcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.alert = widget.DoctorAlertWidget({"network": NETWORK, "doctor_alert": {"language": "zh"}})

    def tearDown(self):
        self.alert.widget.close()
        self.alert.widget.deleteLater()

    def _visible_texts(self):
        labels = [self.alert.title_label, self.alert.status_label, self.alert.dx_label, self.alert.icd_label,
                  self.alert.tx_label, self.alert.comment_label, self.alert.hint_label, self.alert.feedback_status]
        return [label.text() for label in labels] + [self.alert.detail_box.toPlainText()]

    def _layout_problems(self):
        """Visible rows of the main layout must not overlap each other or leave the window."""
        self.alert.widget.layout().activate()
        self.app.processEvents()
        height, width = self.alert.widget.height(), self.alert.widget.width()
        layout = self.alert.widget.layout()
        rects = []
        for index in range(layout.count()):
            item = layout.itemAt(index)
            child = item.widget()
            if child is not None and not child.isVisibleTo(self.alert.widget):
                continue
            geometry = item.geometry()
            if geometry.height() <= 0:
                continue
            rects.append((geometry.top(), geometry.bottom(), geometry.right(), child or item))
        problems = []
        rects.sort(key=lambda r: r[0])
        for (top, bottom, right, item), previous in zip(rects, [None] + rects[:-1]):
            if bottom >= height or right >= width:
                problems.append(f"{item} ends at ({right},{bottom}) outside the {width}x{height} window")
            if previous is not None and top < previous[1]:
                problems.append(f"{item} overlaps the row above")
        for button in (self.alert.details_button, self.alert.language_button, self.alert.zoom_out_button,
                       self.alert.zoom_in_button, self.alert.minimize_button, self.alert.close_button,
                       self.alert.accept_button, self.alert.override_button, self.alert.send_override_button):
            if button.isVisibleTo(self.alert.widget) and button.width() < button.sizeHint().width():
                problems.append(f"button {button.text()!r} is cut ({button.width()} < {button.sizeHint().width()} px)")
        return problems

    # W1 / F7
    def test_w1_patient_text_from_the_his_screen_is_plain_text_not_html(self):
        self.alert.show_event({"type": "response", "response": _response("orange", dx=HOSTILE, tx=HOSTILE)})
        for name in ("dx_label", "icd_label", "tx_label", "comment_label", "status_label", "title_label",
                     "feedback_status", "hint_label"):
            label = getattr(self.alert, name)
            with self.subTest(label=name):
                self.assertEqual(label.textFormat(), Qt.TextFormat.PlainText,
                                 f"{name} would render HIS text as HTML (Qt AutoText)")
        self.assertIn(HOSTILE, self.alert.dx_label.text())
        self.alert._toggle_expanded()
        detail_html = self.alert.detail_box.toHtml()
        self.assertNotIn("<img", detail_html.lower())
        self.assertNotIn("evil.example", re.findall(r'href="([^"]*)"', detail_html).__str__())

    # W2 / F4
    def test_w2_window_fits_the_available_screen_at_every_zoom_collapsed_and_expanded(self):
        screen = self.alert.widget.screen().availableGeometry()
        self.alert.show_event({"type": "response", "response": _response("green")})
        for expanded in (False, True):
            if self.alert.expanded != expanded:
                self.alert._toggle_expanded()
            zoom = self.alert._zoom_min
            while zoom <= self.alert._zoom_max + 1e-6:
                self.alert.zoom = round(zoom, 2)
                self.alert._apply_zoom()
                size = self.alert.widget.size()
                with self.subTest(expanded=expanded, zoom=self.alert.zoom):
                    self.assertLessEqual(size.width(), screen.width(), f"{size.width()} > screen {screen.width()}")
                    self.assertLessEqual(size.height(), screen.height(), f"{size.height()} > screen {screen.height()}")
                    self.assertLessEqual(self.alert.widget.minimumWidth(), screen.width())
                    self.assertLessEqual(self.alert.widget.minimumHeight(), screen.height())
                    # 視窗被夾小時，內容不能疊在一起或跑出視窗外。
                    for problem in self._layout_problems():
                        self.fail(problem)
                zoom += self.alert._zoom_step_size

    def test_w2_jump_to_largest_text_while_details_are_open_still_fits_without_overlap(self):
        self.alert.show_event({"type": "response", "response": _response("green")})
        self.alert._toggle_expanded()
        for zoom in (self.alert._zoom_max, 1.0, self.alert._zoom_max):
            self.alert.zoom = zoom
            self.alert._apply_zoom()
            with self.subTest(zoom=zoom):
                for problem in self._layout_problems():
                    self.fail(problem)

    def test_w2_override_row_fits_at_every_zoom(self):
        self.alert.show_event({"type": "response", "response": _response("orange")})
        self.alert.override_button.click()
        for zoom in (self.alert._zoom_min, 1.0, 1.6, self.alert._zoom_max):
            self.alert.zoom = zoom
            self.alert._apply_zoom()
            self.alert.override_button.click()
            with self.subTest(zoom=zoom):
                self.assertTrue(self.alert.override_box.isVisibleTo(self.alert.widget))
                for problem in self._layout_problems():
                    self.fail(problem)

    # W3 / F5
    def test_w3_every_control_is_reachable_by_tab_and_has_a_readable_name(self):
        self.alert.show_event({"type": "response", "response": _response("orange")})
        self.alert.override_button.click()
        controls = [self.alert.accept_button, self.alert.override_button, self.alert.reason_combo,
                    self.alert.comment_edit, self.alert.send_override_button, self.alert.language_button,
                    self.alert.zoom_out_button, self.alert.zoom_in_button, self.alert.minimize_button,
                    self.alert.close_button, self.alert.detail_box]
        controls += [getattr(self.alert, "details_button")] if hasattr(self.alert, "details_button") else []
        for control in controls:
            name = control.accessibleName() or (control.text() if hasattr(control, "text") else "")
            with self.subTest(control=control.objectName() or type(control).__name__ + ":" + name):
                self.assertTrue(control.focusPolicy() & Qt.FocusPolicy.TabFocus, "not reachable with Tab")
                self.assertRegex(name, r"[A-Za-z一-鿿]{2,}", "needs a name in words, not only a symbol")

    # W4 / F5
    def test_w4_details_and_sources_open_from_the_keyboard(self):
        self.alert.show_event({"type": "response", "response": _response("green")})
        self.assertTrue(hasattr(self.alert, "details_button"), "no keyboard way to open details and sources")
        button = self.alert.details_button
        self.assertTrue(button.focusPolicy() & Qt.FocusPolicy.TabFocus)
        self.assertFalse(self.alert.detail_box.isVisibleTo(self.alert.widget))
        button.click()
        self.assertTrue(self.alert.detail_box.isVisibleTo(self.alert.widget))
        self.assertIn("Synthetic AF guideline", self.alert.detail_box.toPlainText())
        self.assertIn('href="http://127.0.0.1:18480/demo/latest"', self.alert.detail_box.toHtml())
        button.click()
        self.assertFalse(self.alert.detail_box.isVisibleTo(self.alert.widget))

    # W5 / U4
    def test_w5_doctor_view_shows_no_internal_codes_session_ids_or_scores(self):
        for light in ("green", "yellow", "orange", "gray", "red"):
            self.alert.show_event({"type": "response", "response": _response(light)})
            if not self.alert.expanded:
                self.alert._toggle_expanded()
            text = "\n".join(self._visible_texts())
            with self.subTest(light=light):
                for code in INTERNAL_CODES:
                    self.assertNotIn(code, text)
                self.assertNotIn("srv-secret-77", text)
                self.assertNotRegex(text, r"(?i)\bscore\b|llmaaj|分數")
                # Fix 7（審查 r3d L-3）：標題列以前是「RootMedicals EBM 提醒 · ORANGE」，英文大寫燈號代碼也是內部代碼。
                self.assertNotRegex(text, r"\b(?:GREEN|YELLOW|ORANGE|RED|CANNOT ASSESS|PENDING)\b")

    # W6 / F8
    def test_w6_light_is_icon_word_and_colour_and_gray_matches_the_web_page(self):
        web = (REPO_ROOT / "llmxx-server/static/js/rm_ui.js").read_text(encoding="utf-8")
        for light in ("green", "yellow", "orange", "gray"):
            match = re.search(light + r':\s*\{[^}]*icon:\s*"([^"]+)",\s*label:\s*"([^"]+)"', web)
            self.assertIsNotNone(match, light)
            icon, word = match.groups()
            self.alert.show_event({"type": "response", "response": _response(light)})
            status = self.alert.status_label.text()
            with self.subTest(light=light):
                self.assertIn(icon, status)
                self.assertIn(word, status)
                self.assertIn("color:", self.alert.status_label.styleSheet())

    # W7 / U5
    def test_w7_processing_and_error_states_say_what_they_are_and_ask_nothing(self):
        self.alert.show_event({"type": "progress", "message": "正在整理病歷並比對 EBM。"})
        self.assertIn("處理中", self.alert.status_label.text())
        self.assertFalse(self.alert.feedback_row.isVisibleTo(self.alert.widget))
        self.alert.show_event({"type": "error", "message": "Capture failed."})
        self.assertIn("無法判讀", self.alert.status_label.text())
        self.assertNotIn("處理中", self.alert.status_label.text())
        self.assertFalse(self.alert.feedback_row.isVisibleTo(self.alert.widget))

    # W9 / Fix 5（審查 r3b C-1）：病歷欄位被截短時，浮窗和網頁一樣說「已截斷」，不讓醫師以為看到的是全文。
    def test_w9_truncated_chart_text_is_marked_in_the_widget(self):
        response = _response("yellow", tx="Start apixaban 5 mg bid and review in two weeks")
        response["clinical_parse"]["truncated_fields"] = ["S", "P"]
        response["final_gate"]["truncated_fields"] = ["S", "P"]
        response["final_gate"]["reason_codes"] = ["clinical_text_truncated"]
        self.alert.show_event({"type": "response", "response": response})
        self.assertIn("已截斷", self.alert.tx_label.text())
        self.alert._toggle_expanded()
        self.assertIn("已截斷", self.alert.detail_box.toPlainText())
        self.assertNotIn("clinical_text_truncated", "\n".join(self._visible_texts()))

    def test_w9_untruncated_chart_text_has_no_mark(self):
        self.alert.show_event({"type": "response", "response": _response("green")})
        self.assertNotIn("已截斷", "\n".join(self._visible_texts()))


if __name__ == "__main__":
    unittest.main()
