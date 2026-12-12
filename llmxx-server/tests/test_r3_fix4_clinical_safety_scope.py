# 模組定位: Round 3 Fix-4 回歸測試（審查 r3a C1 / M6）：llmxx-server 本機硬禁忌閘門的否定範圍、中文與縮寫。
# 主要責任: 正式環境（ROOTMEDICALS_ENV=vm）下，一個本來會 green + evidence_backed 的 production 結果，
#   只要醫師病史寫了未被否定的出血（含審查原句、子句邊界、中文、縮寫、不確定寫法）→ final_gate 一律橘燈、
#   evidence_backed=False、reason_codes 含 patient_context_hard_contraindication；明確否定才維持綠燈。
# 輸入契約: 全部合成資料；不連網、不呼叫模型。
# 維護提醒: 表格與 ebm-rag/tests/test_r3_fix4_contraindication_scope.py 對應，兩邊一起加案例。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_m5_production_evidence_backed as base  # noqa: E402
from server_app.core.clinical_safety import patient_context_hard_contraindication  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402

REVIEWER_STRINGS = (
    "Denies chest pain and reports active gastrointestinal bleeding",
    "No fever and active bleeding from gastric ulcer",
    "Not on aspirin now major bleeding last week",
    "目前活動性腸胃道出血",
    "上週顱內出血",
    "active UGIB",
    "s/p ICH",
)
MORE_POSITIVE = (
    "no fever, active bleeding",
    "denies fever; melena since yesterday",
    "no headache but ICH on CT",
    "LGIB yesterday",
    "GIB 2 weeks ago",
    "SAH in 2019",
    "腸胃道出血",
    "消化道出血",
    "腦出血",
    "活動性出血",
    "出血",
    "沒有發燒，但有腸胃道出血",
    "否認胸痛並有黑便",
    "無胸痛且活動性出血",
    "無法排除出血",
    "cannot rule out ICH",
    "r/o ICH",
    "ＵＧＩＢ",
)
NEGATED = (
    "nasal congestion",
    "No active bleeding.",
    "denies active bleeding; no intracranial hemorrhage",
    "no history of GI bleeding",
    "無活動性出血",
    "否認腸胃道出血",
    "未見出血",
)


def final_gate(hx: str) -> dict:
    clinical = base.CLINICAL.model_copy(update={"hx": hx})
    return build_success_response(session_id="s", client_session_id="c", correlation_id="r",
                                  clinical=clinical, ebm_hits=base._production_hits(), adjudication={})["final_gate"]


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class LocalHardGateScopeTests(unittest.TestCase):
    def test_control_is_green_and_evidence_backed(self):
        gate = final_gate("nasal congestion")
        self.assertEqual(gate["light_color"], "green")
        self.assertTrue(gate["evidence_backed"])

    def test_reviewer_strings_block_green(self):
        for hx in REVIEWER_STRINGS:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "orange", f"{hx!r} -> {gate['light_color']}")
                self.assertFalse(gate["evidence_backed"])
                self.assertIn("patient_context_hard_contraindication", gate["reason_codes"])

    def test_clause_language_abbreviation_and_uncertain_variants_block_green(self):
        for hx in MORE_POSITIVE:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "orange", hx)
                self.assertFalse(gate["evidence_backed"])

    def test_explicit_negation_keeps_green(self):
        for hx in NEGATED:
            with self.subTest(hx=hx):
                self.assertEqual(final_gate(hx)["light_color"], "green", hx)

    def test_tx_and_dx_are_scanned_too(self):
        clinical = base.CLINICAL.model_copy(update={"tx": "hold apixaban, 上消化道出血", "hx": "nasal congestion"})
        self.assertTrue(patient_context_hard_contraindication(clinical))


if __name__ == "__main__":
    unittest.main()
