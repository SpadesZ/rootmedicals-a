# 檔案路徑: rootmedicals/ebm-rag/tests/test_m5_retrieval_log_privacy.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: M5-9（審查 F10）回歸測試：retrieval_logs 不存病歷原文，且有保存期限。
# 主要責任:
#   1. save_retrieval_log 之後，整個 SQLite 檔（含 WAL）找不到 dx_summary / hx / labs / 檢索 query 原文。
#   2. /api/v1/rag/retrieval/{id} 不回原文，只回 HMAC 參照。
#   3. 舊版留下的原文列在 init_db 時被改寫；超過保存期限的列被刪除。
# 維護提醒: 測試用合成病歷文字，不放真實病人資料。
# ----------------------------------------------------------------------------------------------------

import asyncio
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from rag_core.common import state_db as sdb  # noqa: E402

DX = "Synthetic-Patient-Zeta 67M new onset atrial fibrillation CHA2DS2-VASc 4"
HX = "prior ischemic stroke 2019, CKD stage 3b (synthetic)"
LAB = "eGFR 38 (synthetic)"
QUERY = "anticoagulation atrial fibrillation Synthetic-Patient-Zeta"
SECRETS = (DX, HX, LAB, QUERY, "Synthetic-Patient-Zeta")


def _pipeline_shaped_call():
    """與 pipeline.run_query 寫 log 時相同的結構。"""
    request = {
        "dx_summary": DX,
        "case_context": {"age": 67, "sex": "M", "hx": HX, "labs": [LAB]},
        "top_k": 5,
    }
    hits = [{"chunk_id": "c1", "paper_id": "p1", "score": 0.91, "text": "DOACs reduce stroke risk."}]
    ebm_hits = {
        "query_id": "q-1",
        "status": "ok",
        "light_color": "yellow",
        "short_comment": "Evidence supports anticoagulation.",
        "rag_comments": [],
        "retrieval": {
            "queries": [QUERY, DX],
            "query_plan": {"base_queries": [QUERY], "llm_queries": [], "queries": [QUERY, DX]},
            "chunks": hits,
        },
    }
    return request, {"specialty": "cardiology"}, hits, ebm_hits


class RetrievalLogPrivacyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "rag_state.db")
        self.path_patch = patch.object(sdb, "RAG_DB_PATH", self.db_path)
        self.path_patch.start()
        self.env_patch = patch.dict(os.environ, {"RAG_RETRIEVAL_LOG_RETENTION_DAYS": ""})
        self.env_patch.start()
        asyncio.run(sdb.init_db())

    def tearDown(self):
        self.env_patch.stop()
        self.path_patch.stop()
        self.tmp.cleanup()

    def _all_bytes(self) -> bytes:
        data = b""
        for name in os.listdir(self.tmp.name):
            data += Path(self.tmp.name, name).read_bytes()
        return data

    def _rows(self):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute("SELECT query_id, dx_summary, request_json, ebm_hits_json, created_at FROM retrieval_logs").fetchall()
        finally:
            conn.close()

    def test_saved_log_contains_no_chart_text(self):
        request, filters, hits, ebm_hits = _pipeline_shaped_call()
        asyncio.run(sdb.save_retrieval_log("q-1", DX, request, filters, hits, ebm_hits))
        rows = self._rows()
        self.assertEqual(len(rows), 1)
        stored = json.dumps(rows, ensure_ascii=False)
        for secret in SECRETS:
            self.assertNotIn(secret, stored, f"retrieval_logs still stores chart text: {secret!r}")
        raw = self._all_bytes()
        for secret in SECRETS:
            self.assertNotIn(secret.encode("utf-8"), raw, f"database file still holds chart text: {secret!r}")
        self.assertTrue(rows[0][1].startswith("hmac-sha256:"), rows[0][1])
        # 文獻 chunk 與燈號保留，log 仍可用於工程診斷。
        self.assertIn("DOACs reduce stroke risk.", stored)
        self.assertIn('"light_color": "yellow"', rows[0][3])
        # 同一段文字得到同一個參照，可以比對。
        request2, filters2, hits2, ebm_hits2 = _pipeline_shaped_call()
        asyncio.run(sdb.save_retrieval_log("q-2", DX, request2, filters2, hits2, ebm_hits2))
        refs = {row[0]: row[1] for row in self._rows()}
        self.assertEqual(refs["q-1"], refs["q-2"])

    def test_retrieval_endpoint_returns_no_chart_text(self):
        from rag_core.core5_api import router

        request, filters, hits, ebm_hits = _pipeline_shaped_call()
        asyncio.run(sdb.save_retrieval_log("q-1", DX, request, filters, hits, ebm_hits))
        body = asyncio.run(router.get_retrieval_log_endpoint("q-1"))
        dumped = json.dumps(body, ensure_ascii=False)
        for secret in SECRETS:
            self.assertNotIn(secret, dumped, f"/retrieval/{{id}} returns chart text: {secret!r}")
        self.assertNotIn("dx_summary", body)
        self.assertTrue(body["dx_summary_ref"].startswith("hmac-sha256:"))

    def test_legacy_plaintext_rows_are_rewritten_on_startup(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO retrieval_logs (query_id, dx_summary, request_json, filters_json, hits_json, ebm_hits_json, created_at) VALUES (?,?,?,?,?,?,?)",
            ("legacy", DX, json.dumps({"dx_summary": DX, "case_context": {"hx": HX}}), "{}", "[]",
             json.dumps({"retrieval": {"queries": [QUERY]}}), time.time()),
        )
        conn.commit()
        conn.close()
        asyncio.run(sdb.init_db())
        stored = json.dumps(self._rows(), ensure_ascii=False)
        for secret in SECRETS:
            self.assertNotIn(secret, stored, f"legacy row still holds chart text after init_db: {secret!r}")

    def test_logs_older_than_retention_are_purged(self):
        old = time.time() - 31 * 86400
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "INSERT INTO retrieval_logs (query_id, dx_summary, request_json, filters_json, hits_json, ebm_hits_json, created_at) VALUES (?,?,?,?,?,?,?)",
            ("old", "hmac-sha256:00", "{}", "{}", "[]", "{}", old),
        )
        conn.commit()
        conn.close()
        request, filters, hits, ebm_hits = _pipeline_shaped_call()
        asyncio.run(sdb.save_retrieval_log("new", DX, request, filters, hits, ebm_hits))
        ids = sorted(row[0] for row in self._rows())
        self.assertEqual(ids, ["new"], "logs past the 30-day default retention must be deleted")

    def test_retention_is_configurable_and_bounded(self):
        from rag_core.common.log_privacy import retention_days

        self.assertEqual(retention_days({}), 30)
        self.assertEqual(retention_days({"RAG_RETRIEVAL_LOG_RETENTION_DAYS": "7"}), 7)
        self.assertEqual(retention_days({"RAG_RETRIEVAL_LOG_RETENTION_DAYS": "0"}), 1)
        self.assertEqual(retention_days({"RAG_RETRIEVAL_LOG_RETENTION_DAYS": "100000"}), 365)
        self.assertEqual(retention_days({"RAG_RETRIEVAL_LOG_RETENTION_DAYS": "bogus"}), 30)


if __name__ == "__main__":
    unittest.main()
