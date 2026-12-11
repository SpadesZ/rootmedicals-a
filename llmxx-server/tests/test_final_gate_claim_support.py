# 模組定位: M4-3 final gate 回歸測試：主張驗證未通過的 RAG 結果不得在醫師端顯示綠燈。
# 主要責任: 用 demo fixture 產生可追溯的綠燈 ebm_hits，再把 claim_verify 換成 fail / error / 缺漏，
#           確認 build_success_response 只降級（green→yellow），通過時維持 evidence_backed。
# 輸入契約: 合成的 ClinicalParse 與 repo 內建 demo fixture；不連網、不呼叫 LLM。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import copy
import os
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.contracts.schemas import ClinicalParse, FormalClientPayload, SoapPayload  # noqa: E402
from server_app.core.demo_fixtures import build_demo_ebm_fixture  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402

CLINICAL = ClinicalParse(
    dx="allergic rhinitis",
    tx="intranasal corticosteroid spray",
    hx="nasal congestion",
    icd_code="J30.9",
    icd10_code="J30.9",
    diagnosis_label="Allergic rhinitis, unspecified",
    dx_text="allergic rhinitis",
)


def _green_hits() -> dict:
    payload = FormalClientPayload(
        schema_version="llmxx-client-screenshot.v0.1",
        soap=SoapPayload(S="synthetic", O=CLINICAL.hx, A=CLINICAL.dx_text, P=CLINICAL.tx),
        icd10_code=CLINICAL.icd10_code,
        demo_mode="demo_fixture",
        demo_fixture_id="allergic_rhinitis_intranasal_steroid",
    )
    hits = build_demo_ebm_fixture(payload, CLINICAL, enabled=True)
    assert hits is not None and hits["light_color"] == "green"
    return hits


def _final(hits: dict) -> dict:
    return build_success_response(
        session_id="s", client_session_id="c", correlation_id="r",
        clinical=CLINICAL, ebm_hits=hits, adjudication={},
    )["final_gate"]


# Round 2 M5-4：demo fixture 產生的結果只在 ROOTMEDICALS_ENV=dev 才可能綠燈，因此這組以 fixture 為基底的
# 測試明確設定 dev；正式環境（非 dev）的行為由 test_m5_production_evidence_backed.py 鎖住。
@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev"})
class FinalGateClaimSupportTests(unittest.TestCase):
    def test_verified_green_stays_green_and_evidence_backed(self):
        gate = _final(_green_hits())
        self.assertEqual(gate["light_color"], "green")
        self.assertTrue(gate["evidence_backed"])

    def test_failed_or_errored_claim_verification_downgrades_green(self):
        for claim_verify in (
            {"verdict": "fail", "overall_claim_support": 0.5, "contradiction_count": 0},
            {"verdict": "error", "overall_claim_support": 0.0},
            # 上游判 fail 時，即使數字看起來很高也不能翻回綠燈。
            {"verdict": "fail", "overall_claim_support": 1.0, "contradiction_count": 0},
            {"overall_claim_support": 0.9, "contradiction_count": 1},
        ):
            with self.subTest(claim_verify=claim_verify):
                hits = copy.deepcopy(_green_hits())
                hits["claim_verify"] = claim_verify
                gate = _final(hits)
                self.assertEqual(gate["light_color"], "yellow")
                self.assertFalse(gate["evidence_backed"])
                self.assertIn("claim_support_below_evidence_backed_threshold", gate["reason_codes"])

    def test_missing_claim_verification_downgrades_green(self):
        hits = copy.deepcopy(_green_hits())
        hits.pop("claim_verify", None)
        hits["demo_verifier"].pop("claim_verification", None)
        self.assertEqual(_final(hits)["light_color"], "yellow")


if __name__ == "__main__":
    unittest.main()
