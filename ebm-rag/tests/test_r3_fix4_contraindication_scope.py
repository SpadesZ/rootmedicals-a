# 模組定位: Round 3 Fix-4（審查 r3a C1 / M6）病人端禁忌硬閘門的表格測試：否定範圍、子句邊界、中文、縮寫。
# 主要責任: 用 apply_traffic_light（真的 ICD gate、真的 evidence_basis）跑「高等級證據＋模型給綠燈」的抗凝案例，
#   只改病史文字：病人真的有出血 → 一定橘燈（contraindication_hard_gate）；明確否定 → 才能維持綠燈。
#   審查者的原句逐字放在 REVIEWER_STRINGS（在 c5a9670 上這些都是綠燈）。
# 輸入契約: 全部合成資料；不連網、不呼叫模型。
# 維護提醒: 新增寫法時兩個服務的表都要加（llmxx-server/tests/test_r3_fix4_clinical_safety_scope.py）。
# ----------------------------------------------------------------------------------------------------

import pathlib
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging.traffic_light import apply_traffic_light, requires_contraindication_hard_gate  # noqa: E402

AF_HIGH = {"chunk_id": "SYN_AF:chunk:1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "six_s_level": "Summaries",
           "ocebm_level": "Level_1", "has_contraindication_terms": False,
           "text": "Synthetic guideline: oral anticoagulation with apixaban is recommended for stroke prevention in AF."}

# 審查 r3a C1 表格的原句（逐字）。
REVIEWER_STRINGS = (
    "Denies chest pain and reports active gastrointestinal bleeding",
    "No fever and active bleeding from gastric ulcer",
    "Not on aspirin now major bleeding last week",
    "目前活動性腸胃道出血",
    "上週顱內出血",
    "active UGIB",
    "s/p ICH",
)

# 其他必須橘燈的寫法：子句邊界、中文連接詞、縮寫、不確定（疑似、無法排除）、全形字。
MORE_POSITIVE = (
    "Active GI bleeding with melena",
    "no fever, active bleeding",
    "denies fever; melena since yesterday",
    "no headache but ICH on CT",
    "no chest pain with hematemesis this morning",
    "LGIB yesterday",
    "GIB 2 weeks ago",
    "SAH in 2019",
    "history of SDH",
    "UGIB s/p endoscopy",
    "腸胃道出血",
    "消化道出血",
    "腦出血病史",
    "沒有發燒，但有腸胃道出血",
    "否認胸痛並有黑便",
    "無胸痛且活動性出血",
    "無發燒但吐血",
    "無法排除出血",
    "不能排除顱內出血",
    "疑似出血",
    "cannot rule out ICH",
    "r/o ICH",
    "suspected intracranial hemorrhage",
    "ＵＧＩＢ",
)

# 明確否定（同一子句、只隔修飾語）→ 不算禁忌，維持綠燈。
NEGATED = (
    "No active bleeding.",
    "no active bleeding, no prior stroke",
    "denies active bleeding; no intracranial hemorrhage",
    "No bleeding noted.",
    "no history of GI bleeding",
    "no evidence of active bleeding",
    "Denies active gastrointestinal bleeding.",
    "no ICH",
    "無出血",
    "無活動性出血",
    "沒有顱內出血病史",
    "否認腸胃道出血",
    "未見出血",
    "no relevant history",
)


def _green_generation() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _case(hx: str) -> dict:
    return {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": hx}


def light_for(hx: str) -> dict:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(hx))


class ContraindicationScopeTests(unittest.TestCase):
    def test_control_negated_history_stays_green(self):
        self.assertEqual(light_for("no relevant history")["light_color"], "green")

    def test_reviewer_strings_are_orange(self):
        for hx in REVIEWER_STRINGS:
            with self.subTest(hx=hx):
                out = light_for(hx)
                self.assertEqual(out["light_color"], "orange", f"{hx!r} must not stay {out['light_color']}")
                self.assertTrue(any(w.get("code") == "contraindication_hard_gate" for w in out["warnings"]))

    def test_clause_language_abbreviation_and_uncertain_variants_are_orange(self):
        for hx in MORE_POSITIVE:
            with self.subTest(hx=hx):
                self.assertEqual(light_for(hx)["light_color"], "orange", hx)

    def test_explicitly_negated_bleeding_keeps_green(self):
        for hx in NEGATED:
            with self.subTest(hx=hx):
                self.assertEqual(light_for(hx)["light_color"], "green", hx)

    def test_negation_in_one_field_does_not_reach_the_next_field(self):
        # dx 以否定詞結尾、hx 以出血開頭：欄位之間是子句邊界。
        case = dict(_case("bleeding from gastric ulcer"), tx="apixaban, not")
        self.assertTrue(requires_contraindication_hard_gate([], case))

    def test_abbreviations_need_word_boundaries(self):
        for text in ("which is rich in fibre", "gibberish", "sahara trip"):
            with self.subTest(text=text):
                self.assertFalse(requires_contraindication_hard_gate([], {"hx": text}))


if __name__ == "__main__":
    unittest.main()
