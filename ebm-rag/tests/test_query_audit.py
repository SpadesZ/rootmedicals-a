# 模組定位: M4-4 每次 EBM 查詢稽核紀錄的回歸測試。
# 主要責任: 以假 LLM 跑 pipeline.run_query，讀回真正寫出的 JSONL，鎖定：
#   - 每次查詢一行、append-only、欄位只有白名單；
#   - 有 model、提示版本、token、延遲、成本估算（有價格表時）、拒答/降級原因、引用 chunk、最終燈號；
#   - 病歷文字（dx_summary/case_context）、模型自由文字、未知 warning code、錯誤訊息一律不進稽核；
#   - 稽核寫入失敗不改變臨床結果。
# 輸入契約: 全部是明顯合成的資料（SYNTHPHI 標記字串只用來檢查是否外洩）。
# 安全邊界: 不連網、不呼叫真實 LLM；稽核檔寫在 pytest 暫存目錄（conftest 與本檔自行指定）。
# ----------------------------------------------------------------------------------------------------

import asyncio
import copy
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.common import query_audit
from rag_core.core4_ragging import pipeline

HIGH = {"chunk_id": "SYNTH_AUD:chunk:000001", "paper_id": "SYNTH_AUD", "doi": "10.5555/synthetic.aud.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "text": "Synthetic guideline passage."}
LOW = {"chunk_id": "SYNTH_AUD:chunk:000002", "paper_id": "SYNTH_AUD", "doi": "10.5555/synthetic.aud.2",
       "six_s_level": "Studies", "ocebm_level": "Level_4", "text": "Synthetic case series passage."}
DX_MARKER = "SYNTHPHI-DX-qz81 allergic rhinitis"
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis SYNTHPHI-DXTEXT-p2", "icd10_code": "J30.9",
        "tx": "SYNTHPHI-TX-k7 intranasal spray", "hx": "SYNTHPHI-HX-m4 synthetic history",
        "patient_uid": "SYNTHPHI-UID-0042", "patient_name": "SYNTHPHI-NAME Doe"}
COMMENT_MARKER = "SYNTHPHI-COMMENT-w5 claim supported by the cited passage."
ALLOWED_KEYS = {
    "schema", "ts", "service", "request_id", "client_id", "status", "model", "prompt_version", "llm_calls", "token_usage",
    "latency_ms", "cost_estimate_usd", "refusal_reason", "reason_codes", "unlisted_warning_count",
    "cited_chunk_ids", "evidence_basis", "claim_verdict", "retrieved_chunk_count", "final_light",
    "demo_synthetic_fallback", "prev_hash", "record_hash",
}
MODEL = {"provider": "synthetic", "model_id": "synthetic-model-1"}


def generated(refs=("C1",)):
    return {
        "light_color": "green",
        "llmaaj_score": 95,
        "short_comment": "SYNTHPHI-SHORT-r3 summary.",
        "evidence_sufficiency": "sufficient",  # Round 2 M5-7: required structured field
        "rag_comments": [{"topic": "t", "comment": COMMENT_MARKER, "evidence_level": "Level_1", "grade": "Grade_A",
                          "sources": [{"chunk_id": ref} for ref in refs]}],
        "alternatives": [],
        "warnings": [{"code": "SYNTHPHI-MODEL-WARN-free-text", "message": "SYNTHPHI-WARNMSG"}],
    }


def run(audit_path, gen_result=None, claim_result=None, record=None):
    gen = gen_result or {"status": "ok", "ebm_hits": generated(), "model": MODEL,
                         "usage": {"input_tokens": 1200, "output_tokens": 300}}
    # Round 2：supported 要附自己引用範圍內的 supporting_chunk_ids，摘要句（claim_index 1）也要驗證（M5-2/M5-3）。
    claim = claim_result or {"status": "ok", "claims": [
        {"claim_index": 0, "support": "supported", "supporting_chunk_ids": [HIGH["chunk_id"]]},
        {"claim_index": 1, "support": "supported", "supporting_chunk_ids": [HIGH["chunk_id"]]},
    ], "model": MODEL,
        "usage": {"input_tokens": 800, "output_tokens": 50}}
    patches = [
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(HIGH), dict(LOW)]})),
        patch.object(pipeline, "summarize_chunk_quality", return_value={"query_safe": True}),
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate", new=AsyncMock(return_value=copy.deepcopy(gen))),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(return_value=copy.deepcopy(claim))),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        # Round 2 Fix-2: the generator model ref now comes from the task result (gen_result["model"]), so the
        # F8 same-model check sees that this fixture uses one synthetic model for both tasks (kept that way so the
        # cost test can price every token with one row). The owner switch allows it; audit is what is tested here.
        patch.dict(os.environ, {query_audit.AUDIT_LOG_ENV: str(audit_path), "ROOTMEDICALS_ALLOW_SELF_VERIFICATION": "1"}),
    ]
    if record is not None:
        patches.append(patch.object(pipeline, "record_query_audit", new=record))
    for p in patches:
        p.start()
    try:
        return asyncio.run(pipeline.run_query(DX_MARKER, dict(CASE)))
    finally:
        for p in reversed(patches):
            p.stop()


def read_lines(path):
    return [json.loads(line) for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines()]


class QueryAuditRecordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "audit" / "q.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def test_one_allowlisted_record_per_query(self):
        result = run(self.path)
        records = read_lines(self.path)
        self.assertEqual(len(records), 1)
        rec = records[0]
        self.assertEqual(set(rec), ALLOWED_KEYS)
        self.assertEqual(rec["schema"], query_audit.AUDIT_SCHEMA)
        self.assertEqual(rec["request_id"], result["query_id"])
        self.assertEqual(rec["model"], MODEL)
        self.assertEqual(rec["prompt_version"], "ebm_generate.v0.7")  # Round 2 prompt bump (M5-7)
        self.assertEqual([c["task"] for c in rec["llm_calls"]], ["ebm_generate", "claim_verify"])
        self.assertEqual(rec["llm_calls"][1]["prompt_version"], "claim_verify.v0.4")  # Round 2 Fix-2 prompt bump (N6 topic)
        self.assertEqual(rec["token_usage"], {"input_tokens": 2000, "output_tokens": 350, "complete": True})
        self.assertIsInstance(rec["latency_ms"], float)
        self.assertIsNone(rec["cost_estimate_usd"])  # no price table configured
        self.assertEqual(rec["cited_chunk_ids"], [HIGH["chunk_id"]])
        self.assertEqual(rec["final_light"], "green")
        self.assertEqual(rec["final_light"], result["light_color"])
        self.assertIsNone(rec["refusal_reason"])
        self.assertEqual(rec["claim_verdict"], "pass")
        self.assertEqual(rec["retrieved_chunk_count"], 2)
        self.assertTrue(rec["ts"].endswith("Z"))
        self.assertEqual(oct(self.path.stat().st_mode & 0o777), "0o600")

    def test_no_clinical_text_or_identifiers_leak_into_audit_or_response_summary(self):
        result = run(self.path)
        raw = self.path.read_text(encoding="utf-8")
        summary = json.dumps(result["audit"], ensure_ascii=False)
        for blob in (raw, summary):
            self.assertNotIn("SYNTHPHI", blob)
            for forbidden in ("dx_summary", "case_context", "patient_uid", "patient_name", "comment\"", "message"):
                self.assertNotIn(forbidden, blob)
        self.assertEqual(read_lines(self.path)[0]["unlisted_warning_count"], 1)

    def test_records_are_appended_not_rewritten(self):
        run(self.path)
        first = self.path.read_text(encoding="utf-8")
        run(self.path)
        text = self.path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(first))
        self.assertEqual(len(read_lines(self.path)), 2)

    def test_downgrade_reason_is_recorded_as_system_code(self):
        claim = {"status": "ok", "claims": [{"claim_index": 0, "support": "contradicted"}], "model": MODEL}
        result = run(self.path, claim_result=claim)
        rec = read_lines(self.path)[0]
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(rec["final_light"], "yellow")
        self.assertEqual(rec["refusal_reason"], "claim_verification_failed")
        self.assertIn("claim_verification_failed", rec["reason_codes"])
        self.assertEqual(rec["claim_verdict"], "fail")
        self.assertEqual(rec["token_usage"]["complete"], False)

    def test_generation_failure_records_status_without_provider_error_text(self):
        gen = {"status": "failed", "error": "SYNTHPHI provider echoed the prompt", "ebm_hits": None, "model": MODEL,
               "usage": {"input_tokens": 10, "output_tokens": None}}
        result = run(self.path, gen_result=gen)
        rec = read_lines(self.path)[0]
        self.assertEqual(result["status"], "not_evaluable")
        self.assertEqual(rec["refusal_reason"], "status:not_evaluable")
        self.assertIn("ebm_generation_failed", rec["reason_codes"])
        self.assertEqual(rec["cited_chunk_ids"], [])
        self.assertNotIn("SYNTHPHI", self.path.read_text(encoding="utf-8"))

    def test_cost_estimate_uses_configured_price_table(self):
        prices = json.dumps({"synthetic-model-1": {"input_per_mtok_usd": 1.0, "output_per_mtok_usd": 4.0}})
        with patch.dict(os.environ, {query_audit.MODEL_PRICES_ENV: prices}):
            run(self.path)
        rec = read_lines(self.path)[0]
        self.assertAlmostEqual(rec["cost_estimate_usd"], (2000 * 1.0 + 350 * 4.0) / 1e6)

    def test_audit_write_failure_in_dev_does_not_change_clinical_result(self):
        # Round 2 M5-8（審查 F9）：原本這個測試鎖住「任何環境寫不進稽核都照樣回臨床結果」（fail open），
        # 審查指出正式環境應該 fail closed。fail open 現在只限 ROOTMEDICALS_ENV=dev 等開發環境，
        # 或明確設定 ROOTMEDICALS_AUDIT_FAIL_CLOSED=0；正式環境的行為在 test_m5_audit_integrity.py。
        with patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev", "ROOTMEDICALS_AUDIT_FAIL_CLOSED": ""}):
            baseline = run(self.path)
            broken = run(self.path, record=lambda record: (_ for _ in ()).throw(OSError("disk full")))
        self.assertEqual(broken["light_color"], baseline["light_color"])
        self.assertEqual(broken["status"], baseline["status"])
        self.assertNotIn("audit", broken)

    def test_unwritable_path_returns_false(self):
        self.path.parent.mkdir(parents=True)
        self.path.mkdir()  # a directory where the file should be
        self.assertFalse(query_audit.append_audit_record({"schema": "x"}, str(self.path)))


if __name__ == "__main__":
    unittest.main()
