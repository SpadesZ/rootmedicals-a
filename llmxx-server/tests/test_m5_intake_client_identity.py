# 模組定位: Round 2 M5-6 回歸測試（審查 F5）— llmxx-server intake 稽核紀錄寫入是哪個具名 client 送的請求。
# 主要責任: 用 TestClient 打真正的 /api/intake（RAG 回 unavailable → degraded 路徑），以具名 client key 驗證，
#   讀回 JSONL 確認 client_id；撤銷後同一把 key 立即 401。
# 安全邊界: 合成資料；DB、稽核檔、登錄檔都在暫存目錄；不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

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
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402
from server_app.infra import query_audit  # noqa: E402
from server_app.infra.state_db import StateDB  # noqa: E402
from server_app.integrations.lava_client import LavaInvokeResult  # noqa: E402
from server_app.integrations.rag_client import RagResult  # noqa: E402


def _payload(session_id: str) -> dict:
    return {
        "schema_version": "llmxx-client-local-ocr.v0.1",
        "session_id": session_id,
        "patient_uid": "SYNTH-UID-1",
        "soap": {"S": "synthetic", "O": "congestion", "A": "allergic rhinitis", "P": "intranasal corticosteroid spray"},
        "icd10_code": "J30.9",
        "diagnosis_label": "Allergic rhinitis, unspecified",
        "dx_text": "allergic rhinitis",
    }


class IntakeClientIdentityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.audit_path = root / "audit" / "intake.jsonl"
        self.registry = root / "client_keys.json"
        self.client_key = secrets.token_urlsafe(32)
        self._write(revoked=False)
        self.patches = [
            patch.object(main, "db", StateDB(root / "state.db")),
            patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=LavaInvokeResult(False, {}, "lava_unbound"))),
            patch.object(main, "adjudicate", new=AsyncMock(return_value={"status": "fallback"})),
            patch.object(main, "call_rag_check", new=AsyncMock(return_value=(RagResult(False, {}, "rag_unavailable"), {}))),
            patch.dict(os.environ, {
                "LLMXX_SERVER_API_KEY": secrets.token_urlsafe(32),
                "ROOTMEDICALS_CLIENT_KEYS_FILE": str(self.registry),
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

    def _write(self, revoked: bool):
        entry = {"client_id": "ward-7-thin-client", "sha256": hashlib.sha256(self.client_key.encode()).hexdigest(),
                 "services": ["LLMXX_SERVER_API_KEY"], "revoked": revoked}
        self.registry.write_text(json.dumps({"clients": [entry]}), encoding="utf-8")
        os.utime(self.registry, ns=(1, 10**18 + (1 if revoked else 0)))

    def test_audit_records_the_named_client(self):
        response = self.client.post("/api/intake", json=_payload("synthetic-client-id-1"),
                                    headers={"X-API-Key": self.client_key})
        self.assertIn(response.status_code, (200, 202), response.text)
        records = [json.loads(line) for line in self.audit_path.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].get("client_id"), "ward-7-thin-client")

    def test_revoked_client_is_rejected_immediately(self):
        self._write(revoked=True)
        response = self.client.post("/api/intake", json=_payload("synthetic-client-id-2"),
                                    headers={"X-API-Key": self.client_key})
        self.assertEqual(response.status_code, 401)
