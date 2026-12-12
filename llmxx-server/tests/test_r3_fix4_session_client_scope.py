# 模組定位: Round 3 Fix-4 回歸測試（審查 r3a H1 / L9）：llmxx-server 的 session 只屬於建立它的 client。
# 主要責任: 兩把具名 client key（ward-a、ward-b）＋主金鑰，打真正的 FastAPI 路由（TestClient）：
#   - ward-a 送一筆病例；ward-b 讀 /api/demo/latest 看不到它（也看不到病史文字），/api/sessions/{id}、/events、
#     /api/client-sessions/{id}、/feedback 一律 404；主金鑰也一樣看不到（嚴格依 client 分開）。
#   - ward-b 用同一個 client session id 送件，不會拿到 ward-a 的快取結果，也不會被判成衝突。
#   - 透過瀏覽器 session cookie（POST /auth/session）讀取時也一樣分開。
#   - 回饋事件記錄是哪個 client 給的（L9）；舊資料（沒有 owner）任何 client 都讀不到。
# 安全邊界: 合成資料；DB、稽核檔、登錄檔都在暫存目錄；RAG/LAVA 換成假的（degraded 路徑），不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402
from server_app.infra import query_audit  # noqa: E402
from server_app.infra.state_db import StateDB  # noqa: E402
from server_app.integrations.lava_client import LavaInvokeResult  # noqa: E402
from server_app.integrations.rag_client import RagResult  # noqa: E402

SECRET_HX = "Synthetic ward-A history: melena since yesterday"


def _payload(client_session_id: str, history: str = SECRET_HX) -> dict:
    return {
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "session_id": client_session_id,
        "patient_uid": "SYNTH-UID-A",
        "soap": {"S": history, "O": "congestion", "A": "allergic rhinitis", "P": "intranasal corticosteroid spray"},
        "icd10_code": "J30.9",
        "diagnosis_label": "Allergic rhinitis, unspecified",
        "dx_text": "allergic rhinitis",
    }


class SessionClientScopeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.db_path = root / "state.db"
        registry = root / "client_keys.json"
        self.key_a, self.key_b, self.master = (secrets.token_urlsafe(32) for _ in range(3))
        entries = [{"client_id": cid, "sha256": hashlib.sha256(key.encode()).hexdigest(),
                    "services": ["LLMXX_SERVER_API_KEY"], "revoked": False}
                   for cid, key in (("ward-a", self.key_a), ("ward-b", self.key_b))]
        registry.write_text(json.dumps({"clients": entries}), encoding="utf-8")
        self.patches = [
            patch.object(main, "db", StateDB(self.db_path)),
            patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=LavaInvokeResult(False, {}, "lava_unbound"))),
            patch.object(main, "adjudicate", new=AsyncMock(return_value={"status": "fallback"})),
            patch.object(main, "call_rag_check", new=AsyncMock(return_value=(RagResult(False, {}, "rag_unavailable"), {}))),
            patch.dict(os.environ, {
                "LLMXX_SERVER_API_KEY": self.master,
                "ROOTMEDICALS_CLIENT_KEYS_FILE": str(registry),
                "ROOTMEDICALS_AUTH_DEV_BYPASS": "",
                query_audit.AUDIT_LOG_ENV: str(root / "audit" / "intake.jsonl"),
            }),
        ]
        for p in self.patches:
            p.start()
        self.client = TestClient(main.app)
        created = self.client.post("/api/intake", json=_payload("thin-client-0001"), headers=self.h(self.key_a))
        self.assertIn(created.status_code, (200, 202), created.text)  # RAG is down in this test: 202 degraded
        self.session_a = created.json()["session_id"]

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    @staticmethod
    def h(key: str) -> dict:
        return {"X-API-Key": key}

    # --- the owner still sees its own case -------------------------------------------------------------
    def test_owner_reads_its_latest_case_session_and_events(self):
        latest = self.client.get("/api/demo/latest", headers=self.h(self.key_a)).json()
        self.assertTrue(latest["ok"])
        self.assertEqual(latest["session"]["id"], self.session_a)
        self.assertEqual(latest["session"]["owner_client_id"], "ward-a")
        self.assertEqual(self.client.get(f"/api/sessions/{self.session_a}", headers=self.h(self.key_a)).status_code, 200)
        self.assertEqual(self.client.get(f"/api/sessions/{self.session_a}/events", headers=self.h(self.key_a)).status_code, 200)
        self.assertEqual(self.client.get("/api/client-sessions/thin-client-0001", headers=self.h(self.key_a)).status_code, 200)

    # --- another client sees nothing ---------------------------------------------------------------------
    def test_other_client_latest_case_is_empty_not_the_other_wards_patient(self):
        for key in (self.key_b, self.master):
            with self.subTest(client="ward-b" if key == self.key_b else "master"):
                response = self.client.get("/api/demo/latest", headers=self.h(key))
                self.assertEqual(response.status_code, 200)
                body = response.json()
                self.assertFalse(body["ok"], body)
                self.assertEqual(body["status"], "empty")
                self.assertNotIn("melena", response.text)
                self.assertNotIn(self.session_a, response.text)

    def test_other_client_cannot_read_session_events_or_client_session(self):
        for path in (f"/api/sessions/{self.session_a}", f"/api/sessions/{self.session_a}/events",
                     "/api/client-sessions/thin-client-0001"):
            for key in (self.key_b, self.master):
                with self.subTest(path=path, client="ward-b" if key == self.key_b else "master"):
                    response = self.client.get(path, headers=self.h(key))
                    self.assertEqual(response.status_code, 404, response.text)
                    self.assertNotIn("melena", response.text)

    def test_other_client_cannot_post_feedback(self):
        # Fix 5（SAI r2 L-4）：主金鑰也不能替別的 client 的病例記錄採用／不採用。
        for key in (self.key_b, self.master):
            with self.subTest(client="ward-b" if key == self.key_b else "master"):
                response = self.client.post(f"/api/sessions/{self.session_a}/feedback", json={"outcome": "accepted"},
                                            headers=self.h(key))
                self.assertEqual(response.status_code, 404, response.text)
        events = [e for e in main.db.list_events(self.session_a) if e["stage"] == "clinician_feedback"]
        self.assertEqual(events, [])

    def test_feedback_records_which_client_gave_it(self):
        response = self.client.post(f"/api/sessions/{self.session_a}/feedback", json={"outcome": "accepted"},
                                    headers=self.h(self.key_a))
        self.assertEqual(response.status_code, 200, response.text)
        event = [e for e in main.db.list_events(self.session_a) if e["stage"] == "clinician_feedback"][0]
        self.assertEqual(json.loads(event["event_metadata_json"])["client_id"], "ward-a")

    def test_same_client_session_id_from_another_client_is_not_a_replay_of_the_first(self):
        same = self.client.post("/api/intake", json=_payload("thin-client-0001"), headers=self.h(self.key_b))
        self.assertIn(same.status_code, (200, 202), same.text)
        self.assertNotEqual(same.json()["session_id"], self.session_a, "ward-b got ward-a's cached result")
        # A third client with the same id but another case: not a conflict with ward-a's session either.
        different = self.client.post("/api/intake", json=_payload("thin-client-0001", "master own history"),
                                     headers=self.h(self.master))
        self.assertNotEqual(different.json().get("error_code"), "client_session_conflict", different.text)

    def test_browser_session_cookie_is_scoped_too(self):
        signin = self.client.post("/auth/session", headers=self.h(self.key_b))
        self.assertEqual(signin.status_code, 200, signin.text)
        self.assertIn("rm_session_llmxx_server", self.client.cookies)  # HttpOnly cookie kept by the client
        latest = self.client.get("/api/demo/latest", headers={"X-RM-Session": "1"})
        self.assertEqual(latest.status_code, 200, latest.text)
        self.assertFalse(latest.json()["ok"])
        self.assertNotIn("melena", latest.text)

    def test_legacy_rows_without_owner_are_not_readable(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE clinical_sessions SET owner_client_id = NULL")
        self.assertEqual(self.client.get(f"/api/sessions/{self.session_a}", headers=self.h(self.key_a)).status_code, 404)
        self.assertFalse(self.client.get("/api/demo/latest", headers=self.h(self.key_a)).json()["ok"])


if __name__ == "__main__":
    unittest.main()
