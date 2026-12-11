# 模組定位: Round 2 M5-8 回歸測試（審查 F9）— ebm-rag 查詢稽核的完整性與防竄改。
# 主要責任:
#   - 每一次模型呼叫（rag_query_strategy、embedding、ebm_generate、claim_verify、demo 驗證器的 claim_verify）
#     都要出現在稽核 llm_calls；token 數不明時 token_usage.complete=false。
#     測法：數 mock 被呼叫的次數，和稽核裡記到的次數比（不依賴新函式名稱）。
#   - 正式環境（ROOTMEDICALS_ENV 非 dev）稽核寫不進去時不得交出臨床結果（fail closed）；可用
#     ROOTMEDICALS_AUDIT_FAIL_CLOSED=0 明確改回 fail open。
#   - 稽核行構成 SHA-256 雜湊鏈：本測試自己重算（不信任被測模組），改一行就斷。
# 安全邊界: 全部合成資料、mock LLM、暫存檔；不連網。
# ----------------------------------------------------------------------------------------------------

import asyncio
import copy
import hashlib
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

from rag_core.common import query_audit  # noqa: E402
from rag_core.core4_ragging import pipeline, retriever  # noqa: E402

HIGH = {"chunk_id": "SYNTH_M58:chunk:000001", "paper_id": "SYNTH_M58", "doi": "10.5555/synthetic.m58.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "text": "Synthetic guideline passage."}
GEN_MODEL = {"provider": "synthetic", "model_id": "synthetic-generator-1"}
VER_MODEL = {"provider": "synthetic", "model_id": "synthetic-verifier-1"}
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "icd10_code": "J30.9", "tx": "intranasal spray"}


def _generated():
    return {
        "light_color": "green", "llmaaj_score": 95, "short_comment": "Synthetic summary.",
        "evidence_sufficiency": "sufficient",
        "rag_comments": [{"topic": "t", "comment": "Synthetic supported claim.", "evidence_level": "Level_1",
                          "grade": "Grade_A", "sources": [{"chunk_id": "C1"}]}],
        "alternatives": [], "warnings": [],
    }


GEN = {"status": "ok", "ebm_hits": _generated(), "model": GEN_MODEL, "usage": {"input_tokens": 1000, "output_tokens": 200}}
CLAIM = {"status": "ok", "claims": [
    {"claim_index": 0, "support": "supported", "supporting_chunk_ids": [HIGH["chunk_id"]]},
    {"claim_index": 1, "support": "supported", "supporting_chunk_ids": [HIGH["chunk_id"]]},
], "model": VER_MODEL, "usage": {"input_tokens": 500, "output_tokens": 40}}


def _run(audit_path, *, filters=None, env=None, retrieve_mock=None, record=None):
    gen_mock = AsyncMock(return_value=copy.deepcopy(GEN))
    claim_mock = AsyncMock(return_value=copy.deepcopy(CLAIM))
    patches = [
        patch.object(pipeline, "summarize_chunk_quality", return_value={"query_safe": True}),
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate", new=gen_mock),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=claim_mock),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.dict(os.environ, {query_audit.AUDIT_LOG_ENV: str(audit_path), **(env or {})}),
    ]
    if retrieve_mock is not None:
        patches.append(patch.object(pipeline, "retrieve", new=retrieve_mock))
    if record is not None:
        patches.append(patch.object(pipeline, "record_query_audit", new=record))
    for p in patches:
        p.start()
    try:
        result = asyncio.run(pipeline.run_query("allergic rhinitis", dict(CASE), dict(filters or {})))
    finally:
        for p in reversed(patches):
            p.stop()
    return result, gen_mock, claim_mock


def _records(path):
    return [json.loads(line) for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _ok_retrieve():
    return AsyncMock(return_value={"status": "ok", "hits": [dict(HIGH)]})


class LlmCallCompletenessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = pathlib.Path(self.tmp.name) / "audit" / "q.jsonl"

    def test_retriever_strategy_and_embedding_calls_are_counted(self):
        strategy = AsyncMock(return_value={"status": "ok", "queries": ["allergic rhinitis intranasal steroid guideline"],
                                           "model": "synthetic-strategy-1", "connection_id": 1,
                                           "usage": {"input_tokens": 90, "output_tokens": 30}})
        embed = AsyncMock(side_effect=RuntimeError("synthetic embedding outage"))
        with patch("lava.matching_tasks.rag_query_strategy.execute_rag_query_strategy", new=strategy), \
                patch.object(retriever, "embed_texts", new=embed):
            _run(self.path, filters={"query_decomposition_mode": "llm_assisted"},
                 env={"ROOTMEDICALS_ENV": "dev"})
        self.assertEqual(strategy.await_count, 1)
        self.assertGreaterEqual(embed.await_count, 1)
        record = _records(self.path)[-1]
        tasks = [call["task"] for call in record.get("llm_calls") or []]
        self.assertEqual(tasks.count("rag_query_strategy"), strategy.await_count, tasks)
        self.assertEqual(tasks.count("embedding"), embed.await_count, tasks)
        # 嵌入失敗時不知道用了多少 token → 不能宣稱完整。
        self.assertIsNotNone(record.get("token_usage"))
        self.assertFalse(record["token_usage"]["complete"])

    def test_every_claim_verifier_invocation_is_audited_in_demo_mode(self):
        _result, gen_mock, claim_mock = _run(self.path, retrieve_mock=_ok_retrieve(),
                                             filters={"demo_synthetic_fallback": True},
                                             env={"ROOTMEDICALS_ENV": "dev"})
        record = _records(self.path)[-1]
        tasks = [call["task"] for call in record.get("llm_calls") or []]
        verify_tasks = [t for t in tasks if t in {"claim_verify", "demo_claim_verify"}]
        self.assertEqual(len(verify_tasks), claim_mock.await_count, tasks)
        self.assertEqual(tasks.count("ebm_generate"), gen_mock.await_count, tasks)


class FailClosedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = pathlib.Path(self.tmp.name) / "audit" / "q.jsonl"

    @staticmethod
    def _broken(record):
        raise OSError("synthetic disk full")

    def test_production_withholds_the_clinical_result_when_audit_fails(self):
        baseline, _g, _c = _run(self.path, retrieve_mock=_ok_retrieve(), env={"ROOTMEDICALS_ENV": "vm"})
        self.assertEqual(baseline["light_color"], "green")
        for env in ({"ROOTMEDICALS_ENV": "vm"}, {"ROOTMEDICALS_ENV": ""}, {"ROOTMEDICALS_ENV": "prod"}):
            with self.subTest(env=env):
                result, _g, _c = _run(self.path, retrieve_mock=_ok_retrieve(), env=env, record=self._broken)
                self.assertNotEqual(result.get("status"), "ok")
                self.assertNotEqual(result.get("light_color"), "green")
                self.assertEqual(result.get("rag_comments") or [], [])
                self.assertFalse(result.get("short_comment"))

    def test_explicit_fail_open_keeps_the_result(self):
        result, _g, _c = _run(self.path, retrieve_mock=_ok_retrieve(),
                              env={"ROOTMEDICALS_ENV": "vm", "ROOTMEDICALS_AUDIT_FAIL_CLOSED": "0"},
                              record=self._broken)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["light_color"], "green")


def _independent_digest(prev_hash: str, record: dict) -> str:
    body = {k: v for k, v in record.items() if k not in ("prev_hash", "record_hash")}
    canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(prev_hash.encode("ascii") + b"\n" + canonical).hexdigest()


def _independent_verify(lines):
    prev = "0" * 64
    for number, line in enumerate(lines, start=1):
        record = json.loads(line)
        if record.get("prev_hash") != prev or record.get("record_hash") != _independent_digest(prev, record):
            return number
        prev = record["record_hash"]
    return None


class HashChainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = pathlib.Path(self.tmp.name) / "audit" / "q.jsonl"

    def _write_three(self):
        for i in range(3):
            self.assertTrue(query_audit.append_audit_record({"schema": "synthetic", "request_id": f"r{i}",
                                                             "final_light": "yellow"}, str(self.path)))
        return self.path.read_text(encoding="utf-8").splitlines()

    def test_records_form_a_verifiable_sha256_chain(self):
        lines = self._write_three()
        self.assertEqual(len(lines), 3)
        self.assertIsNone(_independent_verify(lines))

    def test_editing_or_deleting_a_line_is_detected(self):
        lines = self._write_three()
        edited = json.loads(lines[1])
        edited["final_light"] = "green"
        tampered = [lines[0], json.dumps(edited, sort_keys=True), lines[2]]
        self.assertEqual(_independent_verify(tampered), 2)
        self.assertEqual(_independent_verify([lines[0], lines[2]]), 2)

    def test_module_verifier_agrees(self):
        from rag_core.common.audit_chain import verify_chain

        lines = self._write_three()
        self.assertTrue(verify_chain(str(self.path))["ok"])
        edited = json.loads(lines[2])
        edited["request_id"] = "forged"
        self.path.write_text("\n".join([lines[0], lines[1], json.dumps(edited, sort_keys=True)]) + "\n",
                             encoding="utf-8")
        self.assertEqual(verify_chain(str(self.path))["first_bad_line"], 3)


if __name__ == "__main__":
    unittest.main()
