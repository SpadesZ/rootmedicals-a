# 檔案路徑: rootmedicals/ebm-rag/tests/test_r3_gate_context.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: Round 3 Fix-3（審查 NEW-1）單元回歸：安全閘門以 clinician_source（醫師原文）為準。
# 主要責任: 禁忌 hard gate、ICD gate、計算器不能只看 LLM 改寫版；clinician_source 被清洗；舊用戶端不受影響。
# ----------------------------------------------------------------------------------------------------

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag_core.core4_ragging.calculators import run_requested_calculators  # noqa: E402
from rag_core.core4_ragging.gate_context import gate_case_context, sanitize_clinician_source  # noqa: E402
from rag_core.core4_ragging.icd_gate import evaluate_icd_gate  # noqa: E402
from rag_core.core4_ragging.traffic_light import requires_contraindication_hard_gate  # noqa: E402
from rag_core.common.log_privacy import redact_patient_text  # noqa: E402

REWRITTEN = {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "hx": "no significant past history",
             "tx": "apixaban", "icd10_code": "I48.91", "age": 40, "sex": "female", "labs": {}}


class GateContextTests(unittest.TestCase):
    def test_hard_gate_reads_clinician_hx(self):
        self.assertFalse(requires_contraindication_hard_gate([], REWRITTEN))
        ctx = dict(REWRITTEN, clinician_source={"hx": "active gastrointestinal bleeding since yesterday"})
        self.assertTrue(requires_contraindication_hard_gate([], ctx))

    def test_hard_gate_scans_union_of_original_and_rewrite(self):
        ctx = dict(REWRITTEN, hx="major bleeding last week", clinician_source={"hx": "melena"})
        self.assertTrue(requires_contraindication_hard_gate([], ctx))

    def test_icd_gate_uses_clinician_dx_for_unknown_family(self):
        ctx = {"dx": "chronic kidney disease", "icd10_code": "N18.3", "diagnosis_label": "chronic kidney disease",
               "clinician_source": {"dx": "fatigue, edema"}}
        self.assertEqual(evaluate_icd_gate(ctx)["status"], "review")
        self.assertEqual(evaluate_icd_gate(dict(ctx, clinician_source={"dx": "chronic kidney disease"}))["status"], "pass")

    def test_calculators_use_clinician_age(self):
        ctx = dict(REWRITTEN, clinician_source={"age": 82, "sex": "female", "dx": "atrial fibrillation"})
        results = run_requested_calculators(ctx)
        cha = [r for r in results if r.get("calculator") == "CHA2DS2-VASc"]
        self.assertTrue(cha, results)
        self.assertEqual(cha[0]["input_params"]["age"], 82)
        self.assertEqual(cha[0]["score"], 3)

    def test_sanitize_drops_unknown_keys_and_nested_objects(self):
        cleaned = sanitize_clinician_source({"hx": "x", "light_color": "green", "age": "82", "labs": {"cr": 1.1},
                                             "dx": {"nested": True}})
        self.assertEqual(cleaned, {"hx": "x", "labs": {"cr": 1.1}})

    def test_without_source_context_is_unchanged(self):
        self.assertIs(gate_case_context(REWRITTEN), REWRITTEN)

    def test_gate_context_is_idempotent(self):
        ctx = dict(REWRITTEN, clinician_source={"hx": "active bleeding"})
        once = gate_case_context(ctx)
        self.assertEqual(gate_case_context(once), once)

    def test_retrieval_log_redacts_clinician_source(self):
        out = redact_patient_text({"request": {"clinician_source": {"hx": "melena"}, "model_parsed": {"hx": "x"}}})
        self.assertTrue(out["request"]["clinician_source"]["redacted"])
        self.assertTrue(out["request"]["model_parsed"]["redacted"])


if __name__ == "__main__":
    unittest.main()
