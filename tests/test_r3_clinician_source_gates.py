"""Round 3 Fix-3 end-to-end regression (review NEW-1): an LLM rewrite of Hx/Dx cannot remove a safety gate.

模組定位: 跨服務回歸測試。醫師原文（deterministic parse）→ llmxx-server _maybe_enrich_clinical_parse（假的
         clinical_soap_parse 模型把病史改寫掉）→ build_rag_check_request → ebm-rag 真的 /rag/check 路由
         （check_ebm_endpoint → run_query，ROOTMEDICALS_ENV=vm）→ llmxx-server build_success_response。
主要責任: 證明禁忌 hard gate、ICD gate 與本機硬閘門讀的是醫師原文，不是模型改寫版：
         AF + apixaban + 「active gastrointestinal bleeding」不能因為模型把 hx 改成「no significant past history」
         就變成綠燈 / evidence_backed；未知 ICD 家族的確認也不能靠模型改寫 dx。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM、不寫資料庫或稽核檔（都被替換）。
維護提醒: 審查 probe_hx_e2e.py 是這個測試的來源。
"""

from __future__ import annotations

import asyncio
import copy
import json
import os
import pathlib
import sys
import types
import unittest
from unittest.mock import AsyncMock, patch

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tests"))
import test_r2_injection_end_to_end as T  # noqa: E402  (sets up sys.path for the three services)

from rag_core.core5_api import router as rag_router  # noqa: E402
from rag_core.core5_api.schemas import CheckRequest  # noqa: E402
from server_app.api import main as llmxx_main  # noqa: E402
from server_app.contracts.schemas import ClinicalParse  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402
from server_app.integrations.rag_client import build_rag_check_request  # noqa: E402

AF_CHUNK = {
    "chunk_id": "SYN_AF:chunk:1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "six_s_level": "Summaries",
    "ocebm_level": "Level_1", "source_type": "guideline", "specialty": "cardiology", "disease": "atrial fibrillation",
    "is_guideline": True, "has_contraindication_terms": False, "token_count": 30, "score": 0.9,
    "text": "Oral anticoagulation with a DOAC such as apixaban is recommended for stroke prevention in atrial fibrillation.",
}
AF_CLAIM = "Apixaban is recommended for stroke prevention in atrial fibrillation."
AF_GENERATION = {
    "light_color": "green", "llmaaj_score": 95, "short_comment": AF_CLAIM, "evidence_sufficiency": "sufficient",
    "rag_comments": [{"topic": "Anticoagulation", "comment": AF_CLAIM, "sources": [{"chunk_id": "C1"}]}],
    "alternatives": [], "warnings": [],
}
BLEEDING_HX = "active gastrointestinal bleeding, melena since yesterday"
AF_DETERMINISTIC = ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="start apixaban 5 mg bid",
                                 hx=BLEEDING_HX, icd10_code="I48.91", diagnosis_label="Atrial fibrillation")
_PAYLOAD = types.SimpleNamespace(soap=types.SimpleNamespace(model_dump=lambda: {}),
                                 vital_signs=types.SimpleNamespace(model_dump=lambda: {}))


def enrich(clinical: ClinicalParse, model_result: dict) -> ClinicalParse:
    """Run the real LLM-merge step with a fake clinical_soap_parse model."""
    result = types.SimpleNamespace(ok=True, result=dict(model_result, status="ok"))
    with patch.object(llmxx_main, "invoke_lava_task", new=AsyncMock(return_value=result)):
        return asyncio.run(llmxx_main._maybe_enrich_clinical_parse(_PAYLOAD, clinical))


def through_rag_check(clinical: ClinicalParse, chunk: dict, generation: dict) -> tuple[dict, dict]:
    """llmxx request body -> ebm-rag /rag/check route -> llmxx final gate, all with fakes."""
    body = build_rag_check_request(clinical)
    conn = {"id": "fake", "provider": "synthetic", "model_id": "synthetic-generator", "api_key": ""}
    with (
        patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm", "ROOTMEDICALS_AUDIT_FAIL_CLOSED": "0"}),
        patch.object(rag_router, "_rag_readiness", new=AsyncMock(return_value={"ready": True})),
        patch.object(T.pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(chunk)]})),
        patch("lava.llm_model.LLMModel.get_connection_for_task", return_value=conn),
        patch.object(T.ebm_generate, "get_adapter", return_value=T._FakeAdapter(json.dumps(generation))),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(side_effect=T._supported)),
        patch.object(T.pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(T.pipeline, "record_query_audit", create=True, return_value=True),
    ):
        rag = asyncio.run(rag_router.check_ebm_endpoint(CheckRequest(**body)))
        final = build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=clinical,
                                       ebm_hits=copy.deepcopy(rag), adjudication={})
    return rag, final


class ClinicianSourceGateTests(unittest.TestCase):
    def test_deterministic_bleeding_history_is_orange(self):
        rag, final = through_rag_check(AF_DETERMINISTIC, AF_CHUNK, AF_GENERATION)
        self.assertEqual(rag["light_color"], "orange")
        self.assertEqual(final["final_gate"]["light_color"], "orange")
        self.assertFalse(final["final_gate"]["evidence_backed"])

    def test_llm_rewritten_hx_cannot_remove_active_bleeding_gate(self):
        enriched = enrich(AF_DETERMINISTIC, {"hx": "no significant past history"})
        self.assertEqual(enriched.hx, "no significant past history")  # the rewrite really happened
        rag, final = through_rag_check(enriched, AF_CHUNK, AF_GENERATION)
        self.assertEqual(rag["light_color"], "orange", "ebm-rag must gate on the clinician's original Hx")
        self.assertEqual(final["final_gate"]["light_color"], "orange")
        self.assertFalse(final["final_gate"]["evidence_backed"])

    def test_llmxx_local_gate_alone_blocks_rewritten_bleeding_history(self):
        # Even if ebm-rag were bypassed and answered green, llmxx-server checks the clinician's Hx itself.
        enriched = enrich(AF_DETERMINISTIC, {"hx": "no significant past history", "tx": "apixaban"})
        honest_green, _ = through_rag_check(
            ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="apixaban",
                          hx="no relevant history", icd10_code="I48.91", diagnosis_label="Atrial fibrillation"),
            AF_CHUNK, AF_GENERATION)
        self.assertEqual(honest_green["light_color"], "green")
        final = build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=enriched,
                                       ebm_hits=copy.deepcopy(honest_green), adjudication={})
        self.assertEqual(final["final_gate"]["light_color"], "orange")
        self.assertFalse(final["final_gate"]["evidence_backed"])
        self.assertIn("patient_context_hard_contraindication", final["final_gate"]["reason_codes"])

    def test_llm_rewritten_dx_cannot_confirm_unknown_icd_family(self):
        # N18.3 (CKD) has no built-in pattern; the gate needs the diagnosis label in the clinician's own Dx.
        ckd_chunk = dict(AF_CHUNK, chunk_id="SYN_CKD:chunk:1", paper_id="SYN_CKD", disease="chronic kidney disease",
                         text="ACE inhibitors are recommended to slow progression of chronic kidney disease.")
        claim = "ACE inhibitors are recommended to slow progression of chronic kidney disease."
        generation = dict(AF_GENERATION, short_comment=claim,
                          rag_comments=[{"topic": "Renal protection", "comment": claim, "sources": [{"chunk_id": "C1"}]}])
        deterministic = ClinicalParse(dx="fatigue, edema", dx_text="fatigue, edema", tx="ramipril 2.5 mg",
                                      hx="no relevant history", icd10_code="N18.3",
                                      diagnosis_label="chronic kidney disease")
        enriched = enrich(deterministic, {"dx": "chronic kidney disease stage 3"})
        rag, final = through_rag_check(enriched, ckd_chunk, generation)
        self.assertNotEqual(rag["icd_gate"]["status"], "pass", "the model's dx must not confirm the ICD code")
        self.assertNotEqual(rag["light_color"], "green")
        self.assertFalse(final["final_gate"]["evidence_backed"])

    def test_negated_bleeding_in_original_still_green(self):
        clinical = ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="start apixaban 5 mg bid",
                                 hx="no active bleeding, no prior stroke", icd10_code="I48.91",
                                 diagnosis_label="Atrial fibrillation")
        rag, final = through_rag_check(enrich(clinical, {"hx": "hypertension"}), AF_CHUNK, AF_GENERATION)
        self.assertEqual(rag["light_color"], "green")
        self.assertTrue(final["final_gate"]["evidence_backed"])

    def test_hard_keyword_lists_match_across_services(self):
        from rag_core.core4_ragging import traffic_light
        from server_app.core import clinical_safety
        self.assertEqual(set(traffic_light._PATIENT_CONTEXT_HARD_KEYWORDS),
                         set(clinical_safety.PATIENT_CONTEXT_HARD_KEYWORDS))


if __name__ == "__main__":
    unittest.main()
