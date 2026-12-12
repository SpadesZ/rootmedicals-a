# 模組定位: Round 3 Fix-4（審查 r3a M2）桌面浮窗回歸測試。
# 主要責任: 鎖定四件事——(1) 灰燈和網頁同義（無法判讀），等待中另用「處理中」；(2) 只有橘燈 always-on-top；
#   (3) 採用／不採用回饋真的送到 llmxx-server 回饋 API，並沿用伺服器的欄位驗證；(4) 文獻名稱是可點連結（網頁版結果頁）。
# 輸入契約: PySide6 以 offscreen 平台開真的 DoctorAlertWidget；伺服器用 FastAPI TestClient；合成病例。
# 安全邊界: 不連網、不呼叫模型；金鑰是測試時產生的隨機值。
# 維護提醒: 沒有 PySide6 的環境會跳過視窗測試，純函式與 API 測試照跑。CI 的 desktop widget job 設
#   ROOTMEDICALS_REQUIRE_QT=1，那裡視窗測試必跑、不准跳過（SAI 稽核 r1 H-3）。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import os
import secrets
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SERVER_ROOT.parent
sys.path.insert(0, str(SERVER_ROOT))
sys.path.insert(0, str(REPO_ROOT / "llmxx-client/apps/thin-capture-client/src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from fastapi.testclient import TestClient  # noqa: E402

from server_app.api import main  # noqa: E402
from server_app.infra import state_db  # noqa: E402
from llmxx_client_thin_capture import doctor_alert_widget as widget  # noqa: E402
from llmxx_client_thin_capture import server_client  # noqa: E402

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication
    HAVE_QT = True
except Exception:  # noqa: BLE001
    HAVE_QT = False

NETWORK = {"endpoint_url": "http://127.0.0.1:18480/api/intake", "api_key_env_var": "LLMXX_SERVER_API_KEY"}
SOURCE = {"chunk_id": "paper-af:chunk:1", "paper_id": "paper-af",
          "title": "Synthetic AF guideline <b>2026</b>", "journal": "Synthetic Journal", "publication_year": "2026"}


def _response(light, *, session_id="srv-1", status="success", display_mode="normal", reasons=()):
    return {
        "status": status,
        "session_id": session_id,
        "clinical_parse": {"dx": "atrial fibrillation", "icd_code": "I48.91", "tx": "apixaban 5 mg bid", "hx": "-"},
        "ebm": {"short_comment": "synthetic", "rag_comments": [{"topic": "AF", "sources": [SOURCE]}]},
        "final_gate": {"light_color": light, "display_mode": display_mode, "evidence_backed": light == "green",
                       "reason_codes": list(reasons), "hard_fail_reasons": []},
    }


class GrayMeaningTests(unittest.TestCase):
    def test_gray_reads_cannot_assess_like_the_web_page(self):
        for lang, word in (("zh", "無法判讀"), ("en", "Cannot assess")):
            with self.subTest(lang=lang):
                self.assertIn(word, widget.LIGHT_LABELS[lang]["gray"][1])
                self.assertNotIn("處理中", widget.LIGHT_LABELS[lang]["gray"][1])

    def test_waiting_result_is_pending_not_gray(self):
        timeout = _response("gray", status="timeout_pending", display_mode="pending")
        self.assertEqual(widget.display_state(timeout), "pending")
        self.assertEqual(widget.display_state(_response("gray")), "gray")
        self.assertEqual(widget.display_state(_response("purple")), "red")
        self.assertIn("處理中", widget.LIGHT_LABELS["zh"]["pending"][1])

    def test_only_orange_stays_on_top(self):
        for state in ("green", "yellow", "gray", "red", "pending"):
            self.assertFalse(widget.stays_on_top(state), state)
        self.assertTrue(widget.stays_on_top("orange"))


class FeedbackRuleTests(unittest.TestCase):
    def test_feedback_only_for_clinical_lights_with_a_server_session(self):
        self.assertEqual(widget.feedback_session_id(_response("green"), "green"), "srv-1")
        self.assertEqual(widget.feedback_session_id(_response("orange"), "orange"), "srv-1")
        self.assertEqual(widget.feedback_session_id(_response("gray"), "gray"), "")
        timeout = _response("gray", status="timeout_pending", display_mode="pending", session_id="client-only")
        self.assertEqual(widget.feedback_session_id(timeout, "pending"), "")

    def test_override_needs_a_reason_and_other_needs_a_comment(self):
        _body, errors = widget.build_feedback("overridden", "", "")
        self.assertIn("override_reason", errors)
        _body, errors = widget.build_feedback("overridden", "other", "")
        self.assertIn("comment", errors)
        body, errors = widget.build_feedback("overridden", "patient_differs", "")
        self.assertEqual(errors, {})
        self.assertEqual(body, {"outcome": "overridden", "override_reason": "patient_differs", "comment": ""})
        body, errors = widget.build_feedback("accepted")
        self.assertEqual((body, errors), ({"outcome": "accepted", "comment": ""}, {}))

    def test_reasons_match_the_server(self):
        self.assertEqual({key for key, _ in widget.OVERRIDE_REASONS["zh"]}, set(main.OVERRIDE_REASONS))


class CitationLinkTests(unittest.TestCase):
    def test_source_title_is_an_escaped_link_to_the_web_result_page(self):
        url = widget.result_page_url(NETWORK)
        self.assertEqual(url, "http://127.0.0.1:18480/demo/latest")
        html = widget.evidence_html(_response("green")["ebm"], "zh", url)
        self.assertIn('<a href="http://127.0.0.1:18480/demo/latest">', html)
        self.assertIn("&lt;b&gt;2026&lt;/b&gt;", html, "source text must be escaped, not rendered as HTML")
        self.assertNotIn("<b>2026</b>", html)

    def test_plain_http_to_another_host_gets_no_link(self):
        self.assertEqual(widget.result_page_url({"endpoint_url": "http://10.0.0.5/api/intake"}), "")
        self.assertEqual(widget.result_page_url({"endpoint_url": "https://rm.example.test/api/intake"}),
                         "https://rm.example.test/demo/latest")


class FeedbackReachesServerTests(unittest.TestCase):
    """The widget's ServerClient.post_feedback hits the real feedback endpoint (TestClient transport)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key = secrets.token_urlsafe(32)
        self.env = patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key, "ROOTMEDICALS_AUTH_DEV_BYPASS": ""})
        self.env.start()
        self.old_db = main.db
        main.db = state_db.StateDB(Path(self.tmp.name) / "llmxx.db")
        row = main.db.create_session(client_session_id="client-fix4", payload_hash_value="f" * 64,
                                     schema_version="llmxx-client-local-ocr.v0.1", source="test",
                                     input_origin="test", zero_disk_image_io=True, patient_uid_ref_value=None,
                                     owner_client_id="service-master-key")
        self.session_id = row["id"]
        self.test_client = TestClient(main.app)
        test_client = self.test_client

        class _ClientFactory:
            def __init__(self, *args, **kwargs):
                pass

            def __enter__(self):
                return test_client

            def __exit__(self, *exc):
                return False

        import httpx
        self.httpx_patch = patch.object(httpx, "Client", _ClientFactory)
        self.httpx_patch.start()

    def tearDown(self):
        self.httpx_patch.stop()
        main.db = self.old_db
        self.env.stop()
        self.tmp.cleanup()

    def test_accept_and_override_are_recorded(self):
        client = server_client.ServerClient(NETWORK)
        result = client.post_feedback(self.session_id, {"outcome": "accepted", "comment": ""})
        self.assertTrue(result.get("ok"), result)
        body, _ = widget.build_feedback("overridden", "evidence_not_applicable", "")
        self.assertTrue(client.post_feedback(self.session_id, body).get("ok"))
        outcomes = [e["event_type"] for e in main.db.list_events(self.session_id) if e["stage"] == "clinician_feedback"]
        self.assertEqual(outcomes, ["accepted", "overridden"])

    def test_server_field_errors_come_back(self):
        result = server_client.ServerClient(NETWORK).post_feedback(self.session_id, {"outcome": "overridden"})
        self.assertFalse(result["ok"])
        self.assertIn("override_reason", result["errors"])


@unittest.skipUnless(HAVE_QT or os.environ.get("ROOTMEDICALS_REQUIRE_QT") == "1", "PySide6 not installed")
class WidgetWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.alert = widget.DoctorAlertWidget({"network": NETWORK, "doctor_alert": {"language": "zh"}})

    def tearDown(self):
        self.alert.widget.close()
        self.alert.widget.deleteLater()

    def _on_top(self):
        return bool(self.alert.widget.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)

    def test_on_top_only_while_orange(self):
        self.alert.show_event({"type": "response", "response": _response("green")})
        self.assertFalse(self._on_top(), "a green alert must not sit on top of the HIS")
        self.alert.show_event({"type": "response", "response": _response("orange")})
        self.assertTrue(self._on_top(), "an orange alert stays on top")
        self.alert.show_event({"type": "response", "response": _response("yellow")})
        self.assertFalse(self._on_top())

    def test_gray_result_says_cannot_assess_and_has_no_feedback(self):
        self.alert.show_event({"type": "response", "response": _response("gray")})
        self.assertIn("無法判讀", self.alert.status_label.text())
        self.assertNotIn("處理中", self.alert.status_label.text())
        self.assertFalse(self.alert.feedback_row.isVisibleTo(self.alert.widget))

    def test_citation_is_a_clickable_link(self):
        self.alert.show_event({"type": "response", "response": _response("green")})
        self.assertTrue(self.alert.detail_box.openExternalLinks())
        self.assertIn('href="http://127.0.0.1:18480/demo/latest"', self.alert.detail_box.toHtml())

    def test_accept_button_sends_feedback_for_this_session(self):
        self.alert.show_event({"type": "response", "response": _response("green", session_id="srv-42")})
        self.assertTrue(self.alert.feedback_row.isVisibleTo(self.alert.widget))
        sent = []

        class _Fake:
            def post_feedback(self, session_id, body):
                sent.append((session_id, body))
                return {"ok": True}

        self.alert._server_client = _Fake()
        self.alert.accept_button.click()
        self.assertEqual(sent, [("srv-42", {"outcome": "accepted", "comment": ""})])
        self.assertIn("已記錄", self.alert.feedback_status.text())

    def test_override_without_reason_is_not_sent(self):
        self.alert.show_event({"type": "response", "response": _response("orange", session_id="srv-43")})
        sent = []

        class _Fake:
            def post_feedback(self, session_id, body):
                sent.append(body)
                return {"ok": True}

        self.alert._server_client = _Fake()
        self.alert.override_button.click()
        self.alert.send_override_button.click()
        self.assertEqual(sent, [])
        self.assertIn("原因", self.alert.feedback_status.text())
        self.alert.reason_combo.setCurrentIndex(self.alert.reason_combo.findData("already_handled"))
        self.alert.send_override_button.click()
        self.assertEqual(sent, [{"outcome": "overridden", "override_reason": "already_handled", "comment": ""}])


if __name__ == "__main__":
    unittest.main()
