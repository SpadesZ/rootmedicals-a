# 模組定位: Round 2 M5-8 回歸測試（審查 F9）— llmxx-server intake 稽核的完整性與防竄改。
# 主要責任: 用 TestClient 打真正的 /api/intake，鎖定：
#   - 驗證失敗被拒（rejected）、client_session_conflict（conflict）、重送取快取（replay）都各寫一筆稽核；
#   - llmxx 自己的 LAVA 模型呼叫（llmaaj_adjudicate 等）記進 llm_calls，token 數不明時 complete=false；
#   - 正式環境稽核寫不進去 → 503 audit_unavailable，不交出臨床結果；明確 fail open 時照舊；
#   - 稽核行構成 SHA-256 雜湊鏈（測試自己重算）；audit_chain.py 兩份逐位元組相同。
# 安全邊界: 合成資料；RAG / LAVA HTTP 全部 mock；DB 與稽核檔在暫存目錄；不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import copy
import hashlib
import json
import os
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
REPO_ROOT = SERVER_ROOT.parent
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402
from server_app.contracts.schemas import ClinicalParse, FormalClientPayload, SoapPayload  # noqa: E402
from server_app.core.demo_fixtures import build_demo_ebm_fixture  # noqa: E402
from server_app.infra import query_audit  # noqa: E402
from server_app.infra.state_db import StateDB  # noqa: E402
from server_app.integrations import lava_client  # noqa: E402
from server_app.integrations.rag_client import RagResult  # noqa: E402


def _payload(session_id: str, p_text: str = "intranasal corticosteroid spray") -> dict:
    return {
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "session_id": session_id,
        "patient_uid": "SYNTH-UID-58",
        "soap": {"S": "synthetic", "O": "congestion", "A": "allergic rhinitis", "P": p_text},
        "icd10_code": "J30.9",
        "diagnosis_label": "Allergic rhinitis, unspecified",
        "dx_text": "allergic rhinitis",
    }


def _rag_payload() -> dict:
    clinical = ClinicalParse(dx="allergic rhinitis", tx="intranasal corticosteroid spray", hx="congestion",
                             icd_code="J30.9", icd10_code="J30.9",
                             diagnosis_label="Allergic rhinitis, unspecified", dx_text="allergic rhinitis")
    formal = FormalClientPayload(schema_version="llmxx-client-screenshot.v0.1",
                                 soap=SoapPayload(S="s", O="congestion", A="allergic rhinitis", P="spray"),
                                 icd10_code="J30.9", demo_mode="demo_fixture",
                                 demo_fixture_id="allergic_rhinitis_intranasal_steroid")
    hits = copy.deepcopy(build_demo_ebm_fixture(formal, clinical, enabled=True))
    for key in ("demo_only", "demo_fixture_id", "demo_candidate_kind", "demo_verifier"):
        hits.pop(key, None)
    hits["query_id"] = "rag-q-m58"
    return hits


def _digest(prev_hash: str, record: dict) -> str:
    body = {k: v for k, v in record.items() if k not in ("prev_hash", "record_hash")}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(prev_hash.encode("ascii") + b"\n" + canonical).hexdigest()


class IntakeAuditIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.audit_path = root / "audit" / "intake.jsonl"
        self.api_key = secrets.token_urlsafe(32)
        self.env = {
            "LLMXX_SERVER_API_KEY": self.api_key,
            "LLMXX_PATIENT_HMAC_KEY": secrets.token_urlsafe(32),
            query_audit.AUDIT_LOG_ENV: str(self.audit_path),
            "ROOTMEDICALS_ENV": "vm",
            "ROOTMEDICALS_AUDIT_FAIL_CLOSED": "",
        }
        self.patches = [
            patch.object(main, "db", StateDB(root / "state.db")),
            patch.object(main, "call_rag_check", new=AsyncMock(return_value=(RagResult(False, {}, "rag_unavailable"), {}))),
            patch.dict(os.environ, self.env),
        ]
        for p in self.patches:
            p.start()
        self.client = TestClient(main.app)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def _post(self, body):
        return self.client.post("/api/intake", json=body, headers={"X-API-Key": self.api_key})

    def _records(self):
        if not self.audit_path.exists():
            return []
        return [json.loads(line) for line in self.audit_path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_rejected_intake_is_audited(self):
        response = self._post({"schema_version": "not-a-real-schema", "session_id": "x"})
        self.assertGreaterEqual(response.status_code, 400)
        paths = [r.get("path") for r in self._records()]
        self.assertEqual(paths, ["rejected"])

    def test_conflict_and_replay_are_audited(self):
        first = self._post(_payload("synthetic-m58-replay"))
        self.assertIn(first.status_code, (200, 202), first.text)
        replay = self._post(_payload("synthetic-m58-replay"))
        self.assertEqual(replay.json().get("session_id"), first.json().get("session_id"))
        conflict = self._post(_payload("synthetic-m58-replay", p_text="different plan text"))
        self.assertEqual(conflict.status_code, 409)
        paths = [r.get("path") for r in self._records()]
        self.assertEqual(paths, ["degraded", "replay", "conflict"])
        self.assertNotIn("SYNTH-UID-58", self.audit_path.read_text(encoding="utf-8"))

    def test_llm_calls_made_by_llmxx_are_counted(self):
        lava_calls = []

        def fake_post(task_id, payload):
            lava_calls.append(task_id)
            return 200, {"result": {"status": "ok", "model": {"provider": "synthetic", "model_id": "synthetic-adj-1"},
                                    "evidence_support_score": 0.9}}

        rag = AsyncMock(return_value=(RagResult(True, _rag_payload()), {}))
        with patch.object(main, "call_rag_check", new=rag), patch.object(lava_client, "_post_task", new=fake_post):
            response = self._post(_payload("synthetic-m58-llm"))
        self.assertEqual(response.status_code, 200, response.text)
        record = self._records()[-1]
        tasks = [call.get("task") for call in record.get("llm_calls") or []]
        self.assertTrue(lava_calls)
        self.assertEqual(sorted(tasks), sorted(lava_calls))
        self.assertFalse((record.get("token_usage") or {}).get("complete", True))

    def test_audit_write_failure_withholds_result_in_production(self):
        self.audit_path.mkdir(parents=True)  # a directory where the log file should be
        response = self._post(_payload("synthetic-m58-failclosed"))
        self.assertEqual(response.status_code, 503, response.text)
        body = response.json()
        self.assertEqual(body.get("error_code"), "audit_unavailable")
        self.assertNotIn("final_gate", body)

    def test_explicit_fail_open_keeps_the_response(self):
        self.audit_path.mkdir(parents=True)
        with patch.dict(os.environ, {"ROOTMEDICALS_AUDIT_FAIL_CLOSED": "0"}):
            response = self._post(_payload("synthetic-m58-failopen"))
        self.assertIn(response.status_code, (200, 202), response.text)
        self.assertIn("final_gate", response.json())

    def test_intake_records_form_a_sha256_chain(self):
        for i in range(3):
            self._post(_payload(f"synthetic-m58-chain-{i}"))
        records = self._records()
        self.assertEqual(len(records), 3)
        prev = "0" * 64
        for record in records:
            self.assertEqual(record.get("prev_hash"), prev)
            self.assertEqual(record.get("record_hash"), _digest(prev, record))
            prev = record["record_hash"]


class AuditChainCopyTests(unittest.TestCase):
    def test_audit_chain_copies_are_identical(self):
        self.assertEqual((REPO_ROOT / "ebm-rag/rag_core/common/audit_chain.py").read_bytes(),
                         (SERVER_ROOT / "server_app/infra/audit_chain.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
