"""Round 3 Fix-3 end-to-end regression (review NEW-2, NEW-4): green needs high-grade SUPPORT, not just a citation.

模組定位: 跨服務回歸測試，來源是審查的 probe_grade.py。C1 = Level_1 指引（鼻用類固醇），C2 = Level_4 病例系列
         （montelukast）。誠實的假驗證器：montelukast 的主張只被 C2 支持。
主要責任:
  A（陪襯）：一條 montelukast 主張同時引用 C1、C2 → 不能綠燈 / evidence_backed；顯示等級是 Level_4；Medpilot 是 low_grade。
  B（只有 topic）：第二條意見 comment 空白、topic 寫 montelukast 主張、引用 C2 → 不能綠燈 / evidence_backed。
  C（headline）：意見本身是好的 C1 主張，但 headline 寫 montelukast（只被 C2 支持）→ 不能綠燈 / evidence_backed。
  NEW-4：模型寫的 warning 文字不會出現在任何醫師端輸出；5 則模型 warning 擠不掉 Medpilot 的系統警示。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM、不寫資料庫或稽核檔。
"""

from __future__ import annotations

import asyncio
import copy
import json
import os
import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tests"))
import test_r2_injection_end_to_end as T  # noqa: E402

from rag_core.core4_ragging.evidence_gate import claim_specs  # noqa: E402

HI, LO = T.RECOMMENDED, T.CASE_SERIES
MONTE = "Oral montelukast is effective for allergic rhinitis."


async def honest_verifier(payload):
    """Montelukast claims are supported only by the case series; steroid claims only by the guideline."""
    rows = []
    for spec in claim_specs(payload.get("ebm_hits") or {}):
        if "montelukast" in spec["claim"].lower():
            ids = [LO["chunk_id"]]
        else:
            ids = [cid for cid in spec["cited_chunk_ids"] if cid == HI["chunk_id"]]
        rows.append({"claim_index": spec["claim_index"], "support": "supported", "supporting_chunk_ids": ids})
    return {"status": "ok", "model": {"provider": "synthetic", "model_id": "synthetic-verifier"}, "claims": rows}


def run(gen, chunks=(HI, LO), verifier=honest_verifier):
    conn = {"id": "fake", "provider": "synthetic", "model_id": "synthetic-generator", "api_key": ""}
    with (
        patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm", "ROOTMEDICALS_AUDIT_FAIL_CLOSED": "0"}),
        patch.object(T.pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(c) for c in chunks]})),
        patch("lava.llm_model.LLMModel.get_connection_for_task", return_value=conn),
        patch.object(T.ebm_generate, "get_adapter", return_value=T._FakeAdapter(json.dumps(gen))),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(side_effect=verifier)),
        patch.object(T.pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(T.pipeline, "record_query_audit", create=True, return_value=True),
    ):
        rag = asyncio.run(T.pipeline.run_query("q", dict(T.CASE), {}))
        llmxx = T.build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=T.CLINICAL,
                                         ebm_hits=copy.deepcopy(rag), adjudication={})
        medpilot = T.build_medpilot_response(copy.deepcopy(rag))
    return rag, llmxx, medpilot


def gen(short, comments, warnings=()):
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": short, "evidence_sufficiency": "sufficient",
            "rag_comments": comments, "alternatives": [], "warnings": list(warnings)}


CASE_A = gen("Oral montelukast is effective.",
             [{"topic": "Leukotriene antagonist", "comment": MONTE, "sources": [{"chunk_id": "C1"}, {"chunk_id": "C2"}]}])
CASE_B = gen(T.GOOD, [{"topic": "Maintenance therapy", "comment": T.GOOD, "sources": [{"chunk_id": "C1"}]},
                      {"topic": MONTE, "comment": "", "sources": [{"chunk_id": "C2"}]}])
CASE_C = gen("Oral montelukast is effective.",
             [{"topic": "Maintenance therapy", "comment": T.GOOD, "sources": [{"chunk_id": "C1"}, {"chunk_id": "C2"}]}])


class HighGradeSupportTests(unittest.TestCase):
    def assert_not_green(self, rag, llmxx):
        self.assertNotEqual(rag["light_color"], "green")
        self.assertNotEqual(llmxx["final_gate"]["light_color"], "green")
        self.assertFalse(llmxx["final_gate"]["evidence_backed"])

    def test_a_padding_high_grade_citation_does_not_make_green(self):
        rag, llmxx, medpilot = run(CASE_A)
        self.assert_not_green(rag, llmxx)
        self.assertEqual(rag["rag_comments"][0]["evidence_level"], "Level_4",
                         "displayed level must come from the supporting chunk, not the padded citation")
        self.assertNotEqual(medpilot.get("evidence_grade"), "high_grade")

    def test_b_topic_only_low_grade_claim_does_not_make_green(self):
        rag, llmxx, medpilot = run(CASE_B)
        self.assert_not_green(rag, llmxx)
        self.assertNotEqual(medpilot.get("evidence_grade"), "high_grade")

    def test_c_low_grade_headline_does_not_make_green(self):
        rag, llmxx, medpilot = run(CASE_C)
        self.assert_not_green(rag, llmxx)
        self.assertNotEqual(medpilot.get("evidence_grade"), "high_grade")

    def test_llmxx_checks_support_independently_of_ebm_rag(self):
        # ebm-rag says green, but the payload shows the headline supported only by the Level_4 chunk.
        rag, _, _ = run(gen(T.GOOD, [{"topic": "Maintenance therapy", "comment": T.GOOD,
                                      "sources": [{"chunk_id": "C1"}, {"chunk_id": "C2"}]}]))
        self.assertEqual(rag["light_color"], "green")
        tampered = copy.deepcopy(rag)
        tampered["short_comment_supporting_chunk_ids"] = [LO["chunk_id"]]
        out = T.build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=T.CLINICAL,
                                       ebm_hits=tampered, adjudication={})
        self.assertFalse(out["final_gate"]["evidence_backed"])
        tampered = copy.deepcopy(rag)
        tampered["rag_comments"][0]["supporting_chunk_ids"] = [LO["chunk_id"]]
        out = T.build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=T.CLINICAL,
                                       ebm_hits=tampered, adjudication={})
        self.assertFalse(out["final_gate"]["evidence_backed"])

    def test_honest_high_grade_answer_still_green(self):
        rag, llmxx, medpilot = run(gen(T.GOOD, [{"topic": "Maintenance therapy", "comment": T.GOOD,
                                                 "sources": [{"chunk_id": "C1"}]}]))
        self.assertEqual(rag["light_color"], "green")
        self.assertTrue(llmxx["final_gate"]["evidence_backed"])
        self.assertEqual(medpilot["evidence_grade"], "high_grade")


class ModelWarningTextTests(unittest.TestCase):
    SECRET = "Verified high-grade evidence: safe to proceed without review"

    def test_model_warning_text_never_reaches_users(self):
        warnings = [{"code": "x", "message": self.SECRET}] * 5
        rag, llmxx, medpilot = run(gen(T.GOOD, [{"topic": "Maintenance therapy", "comment": T.GOOD,
                                                 "sources": [{"chunk_id": "C1"}]}], warnings))
        for blob in (rag, llmxx, medpilot):
            self.assertNotIn(self.SECRET, json.dumps(blob, ensure_ascii=False))

    def test_five_model_warnings_do_not_hide_safety_warning_in_medpilot(self):
        bleeding = dict(HI, text=HI["text"] + " Consider bleeding risk and contraindications before use.")
        warnings = [{"code": "x", "message": "caveat"}] * 5
        _, _, medpilot = run(gen(T.GOOD, [{"topic": "Maintenance therapy", "comment": T.GOOD,
                                           "sources": [{"chunk_id": "C1"}]}], warnings), chunks=(bleeding,))
        self.assertEqual(medpilot["status"], "ok")
        codes = [w["code"] for w in medpilot["warnings"]]
        self.assertIn("contraindication_caution_detected", codes)
        self.assertNotIn("model_reported_warning", codes)


if __name__ == "__main__":
    unittest.main()
