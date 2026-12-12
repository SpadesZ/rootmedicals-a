# 模組定位: Round 3 Fix-3 回歸測試：醫師端畫面相關的伺服器行為與 PySide6 浮窗文字（U4、U6、F3、F7、benchmark P0）。
# 主要責任: 1. 醫師回饋 API（採用／不採用＋原因）有後端驗證，錯誤以欄位回傳；需要 API key。
#   2. 所有頁面與 API 回應都帶 CSP 等安全標頭；醫師頁沒有 inline script。
#   3. 浮窗把系統錯誤與不認得的燈號顯示成灰色「無法判讀」，不再依診斷關鍵字顯示寫死的用藥／處置建議。
# 輸入契約: 合成資料與暫存 SQLite；不連網、不呼叫模型。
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

from fastapi.testclient import TestClient  # noqa: E402

from server_app.api import main  # noqa: E402
from server_app.infra import state_db  # noqa: E402
from llmxx_client_thin_capture import doctor_alert_widget as widget  # noqa: E402


class FeedbackApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.key = secrets.token_urlsafe(32)
        self.env = patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key, "ROOTMEDICALS_AUTH_DEV_BYPASS": ""})
        self.env.start()
        self.old_db = main.db
        main.db = state_db.StateDB(Path(self.tmp.name) / "llmxx.db")
        row = main.db.create_session(client_session_id="client-r3", payload_hash_value="h" * 64,
                                     schema_version="llmxx-client-local-ocr.v0.1", source="test",
                                     input_origin="test", zero_disk_image_io=True, patient_uid_ref_value=None,
                                     owner_client_id="service-master-key")  # Fix-4 H1: same client as the caller
        self.session_id = row["id"]
        self.client = TestClient(main.app)
        self.headers = {"X-API-Key": self.key}

    def tearDown(self):
        main.db = self.old_db
        self.env.stop()
        self.tmp.cleanup()

    def post(self, body, headers=None):
        return self.client.post(f"/api/sessions/{self.session_id}/feedback", json=body,
                                headers=self.headers if headers is None else headers)

    def test_accept_is_recorded_as_an_event(self):
        response = self.post({"outcome": "accepted"})
        self.assertEqual(response.status_code, 200, response.text)
        events = [e for e in main.db.list_events(self.session_id) if e.get("stage") == "clinician_feedback"]
        self.assertEqual(len(events), 1)

    def test_override_needs_a_reason_and_other_needs_a_comment(self):
        missing = self.post({"outcome": "overridden"})
        self.assertEqual(missing.status_code, 422)
        self.assertIn("override_reason", missing.json()["errors"])
        other = self.post({"outcome": "overridden", "override_reason": "other", "comment": ""})
        self.assertEqual(other.status_code, 422)
        self.assertIn("comment", other.json()["errors"])
        ok = self.post({"outcome": "overridden", "override_reason": "patient_differs"})
        self.assertEqual(ok.status_code, 200, ok.text)

    def test_bad_outcome_and_long_comment_are_field_errors(self):
        self.assertIn("outcome", self.post({"outcome": "maybe"}).json()["errors"])
        long = self.post({"outcome": "accepted", "comment": "x" * 501})
        self.assertEqual(long.status_code, 422)
        self.assertIn("comment", long.json()["errors"])

    def test_unknown_session_and_missing_key(self):
        self.assertEqual(self.client.post("/api/sessions/server-nope/feedback", json={"outcome": "accepted"},
                                          headers=self.headers).status_code, 404)
        self.assertEqual(self.post({"outcome": "accepted"}, headers={}).status_code, 401)


class SecurityHeaderTests(unittest.TestCase):
    def test_pages_and_apis_carry_csp_and_friends(self):
        client = TestClient(main.app)
        for path in ("/demo/latest", "/health"):
            with self.subTest(path=path):
                response = client.get(path)
                csp = response.headers.get("content-security-policy", "")
                self.assertIn("script-src 'self'", csp)
                self.assertIn("frame-ancestors 'none'", csp)
                self.assertNotIn("unsafe-eval", csp)
                self.assertEqual(response.headers.get("x-content-type-options"), "nosniff")

    def test_doctor_page_has_no_inline_script_or_handlers(self):
        html = (SERVER_ROOT / "static/demo_latest.html").read_text(encoding="utf-8")
        self.assertNotRegex(html, r"<script(?![^>]*\ssrc=)[^>]*>", "inline <script> would be blocked by the CSP")
        self.assertNotRegex(html, r"\son[a-z]+\s*=", "inline event handlers would be blocked by the CSP")


class DoctorWidgetTextTests(unittest.TestCase):
    def test_system_error_and_unknown_lights_are_gray_cannot_assess(self):
        for lang, label in (("zh", "無法判讀"), ("en", "Cannot assess")):
            with self.subTest(lang=lang):
                code, shown, color, _suffix = widget.LIGHT_LABELS[lang]["red"]
                self.assertIn(label, shown)
                self.assertEqual(color, widget.LIGHT_LABELS[lang]["gray"][2], "errors must not use a clinical colour")

    def test_no_hardcoded_treatment_advice_for_a_diagnosis(self):
        rhinitis = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "tx": "intranasal corticosteroid",
                    "hx": "nasal congestion"}
        for light in ("green", "yellow", "gray"):
            with self.subTest(light=light):
                lines = widget._clinical_guidance_lines(rhinitis, {"light_color": light, "reason_codes": []}, light, "en")
                joined = " ".join(sum(lines.values(), []))
                self.assertNotIn("first-line", joined, "the client must not invent clinical advice")
                self.assertNotIn("septum", joined)
        bleeding = {"dx": "atrial fibrillation", "tx": "start apixaban now", "hx": "active gastrointestinal bleeding"}
        lines = widget._clinical_guidance_lines(bleeding, {"light_color": "orange", "reason_codes": ["rag_orange_hard_gate"]},
                                                "orange", "en")
        joined = " ".join(sum(lines.values(), []))
        self.assertNotIn("Defer immediate anticoagulation", joined)
        self.assertIn("active gastrointestinal bleeding", joined, "orange explains itself with the clinician's own text")


if __name__ == "__main__":
    unittest.main()
