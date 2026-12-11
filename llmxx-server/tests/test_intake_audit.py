# 模組定位: M4-4 llmxx-server intake 稽核紀錄的回歸測試。
# 主要責任: 用 TestClient 打真正的 /api/intake（RAG、LAVA、state DB 都換成假的/暫存的），讀回 JSONL，鎖定：
#   - live、degraded、demo fixture 三條出口各寫一筆，欄位只有白名單；
#   - 病患只以 HMAC 參照出現（沒有 HMAC key 時為 [REDACTED]），patient_uid 明文不出現；
#   - SOAP/Dx/Tx/Hx、rag_comments 文字、上游自由文字一律不進稽核；
#   - 上游 ebm-rag 的 model/提示版本/token/成本被帶過來，最終燈號與 final gate 一致。
# 輸入契約: 全部是明顯合成的資料（SYNTHPHI 標記字串只用來檢查是否外洩）。
# 安全邊界: 不連網、不呼叫 LLM；DB 與稽核檔都在暫存目錄。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import copy
import dataclasses
import json
import os
import re
import secrets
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
from server_app.contracts.schemas import ClinicalParse, FormalClientPayload, SoapPayload  # noqa: E402
from server_app.core.demo_fixtures import build_demo_ebm_fixture  # noqa: E402
from server_app.infra import query_audit  # noqa: E402
from server_app.infra.state_db import StateDB  # noqa: E402
from server_app.integrations.lava_client import LavaInvokeResult  # noqa: E402
from server_app.integrations.rag_client import RagResult  # noqa: E402

ALLOWED_KEYS = {
    "schema", "ts", "service", "request_id", "client_id", "session_id", "patient_ref", "path", "status", "rag_query_id",
    "upstream", "latency_ms", "refusal_reason", "reason_codes", "cited_chunk_ids", "final_light", "evidence_backed",
    "llm_calls", "token_usage", "prev_hash", "record_hash",
}
PATIENT_UID = "SYNTHPHI-UID-777"
FIXTURE_ID = "allergic_rhinitis_intranasal_steroid"


def _payload(session_id: str, demo: bool = False) -> dict:
    body = {
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "session_id": session_id,
        "patient_uid": PATIENT_UID,
        "soap": {"S": "SYNTHPHI-S nasal itching", "O": "SYNTHPHI-O congestion",
                 "A": "allergic rhinitis SYNTHPHI-A", "P": "intranasal corticosteroid spray SYNTHPHI-P"},
        "icd10_code": "J30.9",
        "diagnosis_label": "Allergic rhinitis, unspecified",
        "dx_text": "allergic rhinitis",
    }
    if demo:
        body.update({"demo_mode": "demo_fixture", "demo_fixture_id": FIXTURE_ID})
    return body


def _green_rag_payload() -> dict:
    clinical = ClinicalParse(dx="allergic rhinitis", tx="intranasal corticosteroid spray", hx="congestion",
                             icd_code="J30.9", icd10_code="J30.9",
                             diagnosis_label="Allergic rhinitis, unspecified", dx_text="allergic rhinitis")
    formal = FormalClientPayload(schema_version="llmxx-client-screenshot.v0.1",
                                 soap=SoapPayload(S="synthetic", O="congestion", A="allergic rhinitis", P="spray"),
                                 icd10_code="J30.9", demo_mode="demo_fixture", demo_fixture_id=FIXTURE_ID)
    hits = copy.deepcopy(build_demo_ebm_fixture(formal, clinical, enabled=True))
    hits["query_id"] = "rag-q-0001"
    hits["rag_comments"][0]["comment"] = "SYNTHPHI-COMMENT echoed patient text"
    hits["audit"] = {
        "request_id": "rag-q-0001",
        "model": {"provider": "synthetic", "model_id": "synthetic-model-1"},
        "prompt_version": "ebm_generate.v0.6",
        "token_usage": {"input_tokens": 2000, "output_tokens": 350, "complete": True},
        "cost_estimate_usd": 0.0034,
        "latency_ms": 812.5,
        "refusal_reason": "SYNTHPHI free text from upstream",
        "dx_summary": "SYNTHPHI-UPSTREAM-DX",
    }
    return hits


class IntakeAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.audit_path = root / "audit" / "intake.jsonl"
        self.api_key = secrets.token_urlsafe(32)
        self.hmac_key = secrets.token_urlsafe(32)
        self.patches = [
            patch.object(main, "db", StateDB(root / "state.db")),
            patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=LavaInvokeResult(False, {}, "lava_unbound"))),
            patch.object(main, "adjudicate", new=AsyncMock(return_value={"status": "fallback"})),
            patch.dict(os.environ, {
                "LLMXX_SERVER_API_KEY": self.api_key,
                "LLMXX_PATIENT_HMAC_KEY": self.hmac_key,
                query_audit.AUDIT_LOG_ENV: str(self.audit_path),
            }),
        ]
        for p in self.patches:
            p.start()
        self.client = TestClient(main.app)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def _post(self, body: dict):
        return self.client.post("/api/intake", json=body, headers={"X-API-Key": self.api_key})

    def _records(self) -> list[dict]:
        return [json.loads(line) for line in self.audit_path.read_text(encoding="utf-8").splitlines()]

    def _assert_no_phi(self):
        raw = self.audit_path.read_text(encoding="utf-8")
        self.assertNotIn("SYNTHPHI", raw)
        for forbidden in ("soap", "dx_summary", "patient_uid", "\"dx\"", "\"tx\"", "\"hx\"", "comment"):
            self.assertNotIn(forbidden, raw)

    def test_live_intake_writes_one_allowlisted_record_with_hmac_patient_ref(self):
        rag = AsyncMock(return_value=(RagResult(True, _green_rag_payload()), {}))
        with patch.object(main, "call_rag_check", new=rag):
            response = self._post(_payload("synthetic-session-live"))
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        records = self._records()
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(set(rec), ALLOWED_KEYS)
        self.assertEqual(rec["path"], "live")
        self.assertRegex(rec["patient_ref"], r"^hmac-sha256:[0-9a-f]{64}$")
        self.assertEqual(rec["request_id"], body["correlation_id"])
        self.assertEqual(rec["session_id"], body["session_id"])
        self.assertEqual(rec["rag_query_id"], "rag-q-0001")
        self.assertEqual(rec["final_light"], body["final_gate"]["light_color"])
        self.assertEqual(rec["evidence_backed"], body["final_gate"]["evidence_backed"])
        self.assertTrue(rec["cited_chunk_ids"])
        up = rec["upstream"]
        self.assertEqual(up["model"], {"provider": "synthetic", "model_id": "synthetic-model-1"})
        self.assertEqual(up["prompt_version"], "ebm_generate.v0.6")
        self.assertEqual(up["token_usage"], {"input_tokens": 2000, "output_tokens": 350, "complete": True})
        self.assertEqual(up["cost_estimate_usd"], 0.0034)
        self.assertIsNone(up["refusal_reason"])  # upstream free text is dropped
        self._assert_no_phi()

    def test_degraded_intake_records_error_code_as_refusal_reason(self):
        rag = AsyncMock(return_value=(RagResult(False, {}, "rag_unavailable"), {}))
        with patch.object(main, "call_rag_check", new=rag):
            response = self._post(_payload("synthetic-session-degraded"))
        rec = self._records()[0]
        self.assertEqual(rec["path"], "degraded")
        self.assertEqual(rec["refusal_reason"], "rag_unavailable")
        self.assertEqual(rec["final_light"], response.json()["final_gate"]["light_color"])
        self.assertFalse(rec["evidence_backed"])
        self.assertIsNone(rec["upstream"])
        self._assert_no_phi()

    def test_demo_fixture_intake_is_audited(self):
        # Round 2 M5-4：fixture 模式只在 ROOTMEDICALS_ENV=dev 生效（欄位改名為 *_requested，實際開關是 property）。
        demo_settings = dataclasses.replace(main.settings, demo_fixture_mode_requested=True)
        with patch.object(main, "settings", demo_settings), patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev"}):
            response = self._post(_payload("synthetic-session-demo", demo=True))
        self.assertEqual(response.status_code, 200, response.text)
        rec = self._records()[0]
        self.assertEqual(rec["path"], "demo_fixture")
        self.assertEqual(rec["final_light"], response.json()["final_gate"]["light_color"])
        self._assert_no_phi()

    def test_patient_ref_is_redacted_without_hmac_key(self):
        rag = AsyncMock(return_value=(RagResult(False, {}, "rag_unavailable"), {}))
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_PATIENT_HMAC_KEY"}
        with patch.object(main, "call_rag_check", new=rag), patch.dict(os.environ, env, clear=True):
            self._post(_payload("synthetic-session-nokey"))
        self.assertEqual(self._records()[0]["patient_ref"], "[REDACTED]")
        self._assert_no_phi()


class IntakeAuditRecordUnitTests(unittest.TestCase):
    def test_non_hmac_patient_ref_and_free_text_codes_are_not_recorded(self):
        rec = query_audit.build_intake_audit_record(
            path="live", session_id="s-1", correlation_id="c-1", patient_ref=PATIENT_UID,
            response={"status": "completed", "error_code": "Free text SYNTHPHI",
                      "final_gate": {"light_color": "yellow", "evidence_backed": False,
                                     "reason_codes": ["sources_missing", "SYNTHPHI free text"]},
                      "ebm": {"rag_comments": [{"sources": [{"chunk_id": "SYNTH:chunk:1"}, {"chunk_id": "bad id with spaces"}]}]}},
            rag_payload=None, latency_ms=12.0,
        )
        self.assertEqual(rec["patient_ref"], "[REDACTED]")
        self.assertEqual(rec["reason_codes"], ["sources_missing"])
        self.assertEqual(rec["refusal_reason"], "sources_missing")
        self.assertEqual(rec["cited_chunk_ids"], ["SYNTH:chunk:1"])
        self.assertNotIn("SYNTHPHI", json.dumps(rec))

    def test_write_failure_returns_false(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "as_dir"
            target.mkdir()
            self.assertFalse(query_audit.append_intake_audit({"schema": "x"}, str(target)))


if __name__ == "__main__":
    unittest.main()
