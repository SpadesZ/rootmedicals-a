# 模組定位: Round 3 Fix-3 回歸測試（審查 NEW-1）：llmxx-server 的醫師原文快照與本機硬禁忌閘門。
# 主要責任: LLM 補強會保存原文 source_fields；送 ebm-rag 的 request 帶 clinician_source；原文的硬禁忌
#   （未否定）在成功與降級回應都會橘燈、evidence_backed=False；被否定的詞不觸發。
# 輸入契約: 合成資料；LAVA 呼叫被替換成假結果，不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from server_app.api import main  # noqa: E402
from server_app.contracts.schemas import ClinicalParse  # noqa: E402
from server_app.core.clinical_safety import patient_context_hard_contraindication  # noqa: E402
from server_app.core.response_builder import build_degraded_response  # noqa: E402
from server_app.integrations.rag_client import build_rag_check_request  # noqa: E402

DET = ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="apixaban 5 mg bid",
                    hx="active GI bleeding, melena", icd10_code="I48.91", age=81, sex="male",
                    labs={"hb_g_dl": 7.9})
PAYLOAD = types.SimpleNamespace(soap=types.SimpleNamespace(model_dump=lambda: {}),
                                vital_signs=types.SimpleNamespace(model_dump=lambda: {}))


def enriched(model_result):
    result = types.SimpleNamespace(ok=True, result=dict(model_result, status="ok"))
    with patch.object(main, "invoke_lava_task", new=AsyncMock(return_value=result)):
        return asyncio.run(main._maybe_enrich_clinical_parse(PAYLOAD, DET))


class ClinicianSourceTests(unittest.TestCase):
    def test_enrichment_keeps_original_fields(self):
        out = enriched({"hx": "unremarkable", "age": 41, "labs": {}, "dx": "AF"})
        self.assertEqual(out.hx, "unremarkable")
        self.assertEqual(out.source_fields["hx"], "active GI bleeding, melena")
        self.assertEqual(out.source_fields["age"], 81)
        self.assertEqual(out.source_fields["labs"], {"hb_g_dl": 7.9})

    def test_request_carries_clinician_source(self):
        body = build_rag_check_request(enriched({"hx": "unremarkable", "age": 41}))
        self.assertEqual(body["hx"], "unremarkable")
        self.assertEqual(body["clinician_source"]["hx"], "active GI bleeding, melena")
        self.assertEqual(body["clinician_source"]["age"], 81)

    def test_degraded_response_is_orange_for_original_active_bleeding(self):
        out = build_degraded_response(session_id="s", client_session_id="c", correlation_id="x",
                                      clinical=enriched({"hx": "unremarkable"}), error_code="rag_timeout")
        self.assertEqual(out["final_gate"]["light_color"], "orange")
        self.assertIn("patient_context_hard_contraindication", out["final_gate"]["reason_codes"])
        self.assertFalse(out["final_gate"]["evidence_backed"])

    def test_negated_terms_do_not_trigger(self):
        clinical = ClinicalParse(dx="AF", hx="denies active bleeding; no intracranial hemorrhage")
        self.assertEqual(patient_context_hard_contraindication(clinical), "")
        self.assertEqual(patient_context_hard_contraindication(ClinicalParse(dx="AF", hx="Active bleeding")),
                         "active bleeding")


if __name__ == "__main__":
    unittest.main()
