"""Round 3 Fix-4 (review r3a C1 / M6): one shared contraindication rule set, checked across both services.

模組定位: 跨服務回歸測試。
主要責任:
  1. ebm-rag 與 llmxx-server 的 contraindication_rules.py 必須逐位元組相同（同一套詞表與否定範圍規則）。
  2. 審查 r3a C1 的原句走完整條路：llmxx 請求 → ebm-rag 真的 /rag/check 路由（ROOTMEDICALS_ENV=vm，
     假的檢索／生成／驗證器）→ llmxx final gate；兩個服務都要給橘燈、evidence_backed=False。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM。
"""

from __future__ import annotations

import hashlib
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tests"))
import test_r3_clinician_source_gates as G  # noqa: E402  (sets up the three services and the fakes)

from server_app.contracts.schemas import ClinicalParse  # noqa: E402

RULE_COPIES = (
    REPO_ROOT / "ebm-rag" / "rag_core" / "core4_ragging" / "contraindication_rules.py",
    REPO_ROOT / "llmxx-server" / "server_app" / "core" / "contraindication_rules.py",
)

REVIEWER_STRINGS = (
    "Denies chest pain and reports active gastrointestinal bleeding",
    "No fever and active bleeding from gastric ulcer",
    "Not on aspirin now major bleeding last week",
    "目前活動性腸胃道出血",
    "上週顱內出血",
    "active UGIB",
    "s/p ICH",
)


def af_case(hx: str) -> ClinicalParse:
    return ClinicalParse(dx="atrial fibrillation", dx_text="atrial fibrillation", tx="start apixaban 5 mg bid",
                         hx=hx, icd10_code="I48.91", diagnosis_label="Atrial fibrillation")


class SharedRuleSetTests(unittest.TestCase):
    def test_both_services_ship_the_same_rule_file(self):
        digests = {path.relative_to(REPO_ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
                   for path in RULE_COPIES if path.exists()}
        self.assertEqual(len(digests), 2, f"both copies must exist: {sorted(digests)}")
        self.assertEqual(len(set(digests.values())), 1, f"rule files differ: {digests}")


class CrossServiceGateTests(unittest.TestCase):
    def test_control_negated_history_is_green_end_to_end(self):
        rag, final = G.through_rag_check(af_case("no relevant history"), G.AF_CHUNK, G.AF_GENERATION)
        self.assertEqual(rag["light_color"], "green")
        self.assertTrue(final["final_gate"]["evidence_backed"])

    def test_reviewer_strings_are_orange_in_both_services(self):
        for hx in REVIEWER_STRINGS:
            with self.subTest(hx=hx):
                rag, final = G.through_rag_check(af_case(hx), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "orange", f"ebm-rag: {hx!r}")
                self.assertEqual(final["final_gate"]["light_color"], "orange", f"llmxx-server: {hx!r}")
                self.assertFalse(final["final_gate"]["evidence_backed"])


if __name__ == "__main__":
    unittest.main()
