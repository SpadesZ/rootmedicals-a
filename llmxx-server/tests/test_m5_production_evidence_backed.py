# 模組定位: Round 2 M5-4 回歸測試（審查 F3、F11，並覆蓋 F2 在 llmxx 端的第二道保險）。
# 主要責任: 鎖定 llmxx-server final gate 的正式環境行為：
#   - 正式（非 demo）RAG 結果只要 production claim gate pass、摘要句 supported、evidence_sufficiency=sufficient、
#     來源可追溯、ICD pass，就是 evidence_backed=true，不需要 demo_verifier（F3）；
#   - demo 產生的結果（fixture / demo_verifier 標記）在 ROOTMEDICALS_ENV≠dev 時不得綠燈或 evidence_backed（F11）；
#   - LLMXX_DEMO_FIXTURE_MODE=true 在正式環境不生效（F11）；
#   - 摘要句被判 contradicted、或 evidence_sufficiency 不是 sufficient 時不得綠燈（F2 / F6）。
# 輸入契約: 全部是合成資料；不連網、不呼叫 LLM。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import copy
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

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
DEMO_KEYS = ("demo_only", "demo_fixture_id", "demo_candidate_kind", "demo_verifier")


def _fixture_hits() -> dict:
    payload = FormalClientPayload(
        schema_version="llmxx-client-screenshot.v0.1",
        soap=SoapPayload(S="synthetic", O=CLINICAL.hx, A=CLINICAL.dx_text, P=CLINICAL.tx),
        icd10_code=CLINICAL.icd10_code,
        demo_mode="demo_fixture",
        demo_fixture_id="allergic_rhinitis_intranasal_steroid",
    )
    hits = copy.deepcopy(build_demo_ebm_fixture(payload, CLINICAL, enabled=True))
    assert hits is not None and hits["light_color"] == "green"
    return hits


def _production_hits() -> dict:
    """A production-shaped ebm-rag /check result: same evidence, but no demo markers at all."""
    hits = _fixture_hits()
    for key in DEMO_KEYS:
        hits.pop(key, None)
    hits["query_id"] = "rag-q-prod-0001"
    hits["warnings"] = []
    hits["claim_verify"] = {
        "verdict": "pass", "overall_claim_support": 1.0, "contradiction_count": 0,
        "claim_labels": ["supported", "supported"], "summary_claim_label": "supported",
    }
    hits["short_comment_claim_support"] = "supported"
    hits["evidence_sufficiency"] = "sufficient"
    return hits


def _final(hits: dict) -> dict:
    return build_success_response(
        session_id="s", client_session_id="c", correlation_id="r",
        clinical=CLINICAL, ebm_hits=hits, adjudication={},
    )["final_gate"]


PROD_ENV = {"ROOTMEDICALS_ENV": "vm"}


@patch.dict(os.environ, PROD_ENV)
class ProductionEvidenceBackedTests(unittest.TestCase):
    def test_verified_production_result_is_evidence_backed_without_demo_verifier(self):
        # F3：凍結版本只在 demo_verifier 存在時才 evidence_backed，正式結果永遠 false。
        gate = _final(_production_hits())
        self.assertEqual(gate["light_color"], "green")
        self.assertTrue(gate["evidence_backed"], gate)
        self.assertEqual(gate["display_mode"], "evidence_backed")

    def test_demo_fixture_result_outside_dev_is_not_green(self):
        # F11：fixture 結果帶著 demo_verifier pass，凍結版本在正式環境仍給 green + evidence_backed。
        gate = _final(_fixture_hits())
        self.assertNotEqual(gate["light_color"], "green")
        self.assertFalse(gate["evidence_backed"])
        self.assertIn("demo_payload_not_allowed", gate["reason_codes"])

    def test_demo_marker_on_otherwise_verified_result_blocks_green_outside_dev(self):
        hits = _production_hits()
        hits["demo_candidate_kind"] = "synthetic_ebm_candidate"
        gate = _final(hits)
        self.assertNotEqual(gate["light_color"], "green")
        self.assertFalse(gate["evidence_backed"])

    def test_contradicted_summary_is_not_green(self):
        # F2：摘要句被驗證器判為 contradicted（逐條主張 supported），凍結版本照樣綠燈。
        hits = _fixture_hits()
        hits["short_comment_claim_support"] = "contradicted"
        with patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev"}):
            gate = _final(hits)
        self.assertNotEqual(gate["light_color"], "green")
        self.assertFalse(gate["evidence_backed"])
        self.assertIn("summary_claim_not_verified", gate["reason_codes"])

    def test_evidence_sufficiency_not_sufficient_is_not_green(self):
        for value in ("limited", "insufficient", "none", None):
            with self.subTest(evidence_sufficiency=value):
                hits = _fixture_hits()
                if value is None:
                    hits.pop("evidence_sufficiency", None)
                else:
                    hits["evidence_sufficiency"] = value
                with patch.dict(os.environ, {"ROOTMEDICALS_ENV": "dev"}):
                    gate = _final(hits)
                self.assertNotEqual(gate["light_color"], "green")
                self.assertFalse(gate["evidence_backed"])

    def test_claim_verify_pass_number_without_upstream_pass_verdict_is_not_evidence_backed(self):
        hits = _production_hits()
        hits["claim_verify"] = {"overall_claim_support": 0.95, "contradiction_count": 0}
        gate = _final(hits)
        self.assertNotEqual(gate["light_color"], "green")
        self.assertFalse(gate["evidence_backed"])


def _settings_flags(env_overrides: dict) -> str:
    """Import settings in a fresh interpreter (defaults are read at import time)."""
    env = {k: v for k, v in os.environ.items() if k not in {"ROOTMEDICALS_ENV", "LLMXX_DEMO_FIXTURE_MODE",
                                                              "LLMXX_RAG_DEMO_SYNTHETIC_FALLBACK"}}
    env.update(env_overrides)
    code = (
        "import sys; sys.path.insert(0, sys.argv[1]);"
        "from server_app.infra.settings import Settings; s = Settings();"
        "print(f'{s.demo_fixture_mode} {s.rag_demo_synthetic_fallback}')"
    )
    out = subprocess.run([sys.executable, "-I", "-c", code, str(SERVER_ROOT)], env=env,
                         capture_output=True, text=True, timeout=60, check=True)
    return out.stdout.strip()


class DemoModeSettingsTests(unittest.TestCase):
    def test_demo_env_flags_are_ignored_outside_dev(self):
        for env_name in ("vm", "prod", "production", "local", ""):
            with self.subTest(ROOTMEDICALS_ENV=env_name):
                flags = _settings_flags({"ROOTMEDICALS_ENV": env_name, "LLMXX_DEMO_FIXTURE_MODE": "true",
                                         "LLMXX_RAG_DEMO_SYNTHETIC_FALLBACK": "true"})
                self.assertEqual(flags, "False False")

    def test_demo_env_flags_work_in_dev(self):
        flags = _settings_flags({"ROOTMEDICALS_ENV": "dev", "LLMXX_DEMO_FIXTURE_MODE": "true",
                                 "LLMXX_RAG_DEMO_SYNTHETIC_FALLBACK": "true"})
        self.assertEqual(flags, "True True")


if __name__ == "__main__":
    unittest.main()
