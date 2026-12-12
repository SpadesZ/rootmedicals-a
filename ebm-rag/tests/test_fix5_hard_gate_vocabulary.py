# 模組定位: Fix 5 回歸測試（審查 r3b H-2、L-1；SAI 稽核 r2 H-1）：ebm-rag 病人端硬禁忌閘門的詞彙涵蓋。
# 主要責任:
#   1. tests/fixtures/hard_gate_bleeding_phrases.tsv 的每一列（中英、縮寫、口語、look-alike 與不可見字元）
#      放進 case_context.hx，真的 apply_traffic_light 都要是橘燈。
#   2. 被明確否定的同一批說法不會命中（避免詞表變成「看到什麼都橘燈」而失去意義）。
#   3. L-1：結構化旗標放在巢狀欄位（labs.active_bleeding=true）也要橘燈。
# 輸入契約: 合成病例；真的 apply_traffic_light 與共用規則檔。不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import pathlib
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO_ROOT = EBM_RAG_ROOT.parent
for path in (EBM_RAG_ROOT, REPO_ROOT / "tests" / "fixtures"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import hard_gate_table  # noqa: E402
from rag_core.core4_ragging import contraindication_rules as rules  # noqa: E402
from rag_core.core4_ragging.traffic_light import apply_traffic_light  # noqa: E402

AF_HIGH = {"chunk_id": "SYN_AF:chunk:1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "six_s_level": "Summaries",
           "ocebm_level": "Level_1", "has_contraindication_terms": False,
           "text": "Synthetic guideline: oral anticoagulation with apixaban is recommended for stroke prevention in AF."}

NEGATED = (
    "no tarry stools",
    "denies hemoptysis",
    "no coffee-ground emesis",
    "no history of hemorrhagic stroke",
    "without hematuria",
    "否認柏油便",
    "無腦溢血病史",
    "沒有便血",
    "無咳血",
    "no relevant history",
)


def _green_generation() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _case(**extra) -> dict:
    case = {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": "no relevant history"}
    case.update(extra)
    return case


class PhraseTableTests(unittest.TestCase):
    def test_every_table_row_is_orange(self):
        table = hard_gate_table.rows()
        self.assertGreaterEqual(len(table), 80)
        for row_id, _lang, phrase, _note in table:
            with self.subTest(row=row_id, phrase=phrase):
                self.assertTrue(rules.find_unnegated(phrase, rules.HARD_KEYWORDS), f"{row_id} {phrase!r} not recognised")
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(hx=phrase))
                self.assertEqual(out["light_color"], "orange", f"{row_id} {phrase!r}")

    def test_negated_wording_does_not_hit(self):
        for phrase in NEGATED:
            with self.subTest(phrase=phrase):
                self.assertEqual(rules.find_unnegated(phrase, rules.HARD_KEYWORDS), "", phrase)
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(hx=phrase))
                self.assertEqual(out["light_color"], "green", phrase)


class NestedFlagTests(unittest.TestCase):
    def test_nested_structured_flag_is_orange(self):
        for extra in ({"labs": {"active_bleeding": True}}, {"labs": {"active_bleeding": "yes"}},
                      {"flags": {"safety": {"has_contraindication": 1}}},
                      {"clinician_source": {"labs": {"active_bleeding": "true"}}}):
            with self.subTest(extra=extra):
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(**extra))
                self.assertEqual(out["light_color"], "orange", extra)

    def test_false_nested_flag_stays_green(self):
        out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(labs={"active_bleeding": False}))
        self.assertEqual(out["light_color"], "green")


class MedpilotQuestionTests(unittest.TestCase):
    """審查 r3b H-1：llmebm 把 Medpilot 問題放進 case_context.medpilot_question；問題裡的病人禁忌要橘燈。"""

    def test_question_describing_a_bleeding_patient_is_orange(self):
        for question in ("Apixaban for atrial fibrillation in a patient with active GI bleeding now?",
                         "心房顫動病人上週腦溢血，現在可以開 apixaban 嗎？"):
            with self.subTest(question=question):
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), {"medpilot_question": question})
                self.assertEqual(out["light_color"], "orange")
                self.assertIn("contraindication_hard_gate", [w.get("code") for w in out["warnings"]])


if __name__ == "__main__":
    unittest.main()
