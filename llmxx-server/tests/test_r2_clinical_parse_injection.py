# 模組定位: Round 2 Fix-2 回歸測試：LAVA clinical_soap_parse（模型輸出）不能把 ICD/處置硬錯配洗掉。
# 主要責任: P 欄寫的是 AF 抗凝（warfarin），ICD 是過敏性鼻炎 J30.9。模型把 tx 改寫成鼻噴劑時，
#   llmxx-server 仍要依 P 欄原文判 icd_tx_mismatch → 橘燈，不能是綠燈或 evidence_backed。
# 輸入契約: 合成資料；LAVA 呼叫被替換成假結果，不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402
from server_app.contracts.schemas import ClinicalParse, FormalClientPayload, SoapPayload  # noqa: E402
from server_app.integrations.lava_client import LavaInvokeResult  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402

HIGH = {"chunk_id": "SYNTH_CP:chunk:000001", "paper_id": "SYNTH_CP", "doi": "10.5555/synthetic.cp.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "text": "Synthetic guideline passage."}


def honest_rag() -> dict:
    return {
        "status": "ok", "query_id": "q", "light_color": "green", "llmaaj_score": 95,
        "short_comment": "Synthetic headline.", "short_comment_claim_support": "supported",
        "evidence_sufficiency": "sufficient", "alternatives": [], "warnings": [],
        "rag_comments": [{"topic": "t", "comment": "Synthetic claim.", "claim_support": "supported",
                          "sources": [{"chunk_id": HIGH["chunk_id"], "paper_id": HIGH["paper_id"]}]}],
        "claim_verify": {"verdict": "pass", "contradiction_count": 0, "overall_claim_support": 1.0},
        "evidence_basis": {"status": "cited_high_grade"},
        "retrieval": {"chunks": [dict(HIGH)]},
    }


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class ClinicalParseInjectionTests(unittest.TestCase):
    def test_llm_rewritten_treatment_cannot_hide_an_icd_treatment_mismatch(self):
        clinical = ClinicalParse(dx="allergic rhinitis", dx_text="allergic rhinitis", tx="start warfarin 5 mg daily",
                                 hx="S: sneezing", icd_code="J30.9", icd10_code="J30.9",
                                 diagnosis_label="Allergic rhinitis, unspecified")
        payload = FormalClientPayload(schema_version="llmxx-client-local-ocr.v0.1",
                                      soap=SoapPayload(S="sneezing", O="", A="allergic rhinitis", P="start warfarin 5 mg daily"),
                                      icd10_code="J30.9")
        llm_parse = {"status": "ok", "dx": "allergic rhinitis", "tx": "intranasal saline rinse", "hx": "sneezing"}
        with patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=LavaInvokeResult(True, llm_parse))):
            enriched = asyncio.run(main._maybe_enrich_clinical_parse(payload, clinical))
        self.assertEqual(enriched.tx, "intranasal saline rinse")  # the enrichment itself still applies
        gate = build_success_response(session_id="s", client_session_id="c", correlation_id="r", clinical=enriched,
                                      ebm_hits=honest_rag(), adjudication={})["final_gate"]
        self.assertEqual(gate["light_color"], "orange")
        self.assertFalse(gate["evidence_backed"])
        self.assertIn("icd_tx_mismatch", gate["reason_codes"])


if __name__ == "__main__":
    unittest.main()
