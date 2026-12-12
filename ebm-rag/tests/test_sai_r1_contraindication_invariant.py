# 模組定位: SAI 稽核 r1（H-2）INV-M1 修訂 A-01 的不變量測試，補 Fix 4 表格測試沒有直接寫出的兩件事：
#   1. 禁忌硬閘門只會讓燈號變嚴，不會變寬：模型給黃／橘／灰時，任何病史寫法（否定、陽性、不確定）都不會變綠。
#   2. 不認得的寫法往橘燈倒（fail toward orange）：規則不認得的否定說法、跨子句、跨欄位、
#      不確定語氣，一律當成「沒被否定」，命中禁忌詞就是橘燈；只有白名單內的明確否定才不算。
# 輸入契約: 合成病例；真的 apply_traffic_light 與共用規則檔 contraindication_rules.find_unnegated。不連網、不呼叫模型。
# 維護提醒: 這是 SAI INV-M1 的證據之一（docs/SAI.md 第 6 節與第 18 節 A-01）；改規則時兩個服務的表都要加案例。
# ----------------------------------------------------------------------------------------------------

import pathlib
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import contraindication_rules as rules  # noqa: E402
from rag_core.core4_ragging.traffic_light import apply_traffic_light  # noqa: E402

AF_HIGH = {"chunk_id": "SYN_AF:chunk:1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "six_s_level": "Summaries",
           "ocebm_level": "Level_1", "has_contraindication_terms": False,
           "text": "Synthetic guideline: oral anticoagulation with apixaban is recommended for stroke prevention in AF."}

HISTORIES = (
    "no relevant history",
    "No active bleeding.",
    "無活動性出血",
    "Denies chest pain and reports active gastrointestinal bleeding",
    "目前活動性腸胃道出血",
    "r/o ICH",
    "疑似出血",
)

# 規則不認得的否定或排除說法：臨床上可能是「沒有」，但規則不能確定 → 必須往橘燈倒。
UNRECOGNISED_OR_UNCERTAIN = (
    "bleeding ruled out",
    "bleeding was excluded",
    "unlikely bleeding",
    "possible GI bleeding",
    "rule out bleeding",
    "need to exclude ICH",
    "排除出血",
    "需排除顱內出血",
    "出血不明",
    "不明原因出血",
    "未控制的出血",
    "no fever. melena",
    "no fever 3 days bleeding",
)


def _generation(light: str) -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": light, "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _case(hx: str) -> dict:
    return {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": hx}


class GateOnlyTightensTests(unittest.TestCase):
    def test_a_non_green_model_light_never_becomes_green(self):
        for model_light in ("yellow", "orange", "gray"):
            for hx in HISTORIES:
                with self.subTest(model_light=model_light, hx=hx):
                    out = apply_traffic_light([dict(AF_HIGH)], _generation(model_light), _case(hx))
                    self.assertNotEqual(out["light_color"], "green")

    def test_orange_stays_orange_whatever_the_history_says(self):
        for hx in HISTORIES:
            with self.subTest(hx=hx):
                out = apply_traffic_light([dict(AF_HIGH)], _generation("orange"), _case(hx))
                self.assertEqual(out["light_color"], "orange")


class FailTowardOrangeTests(unittest.TestCase):
    def test_unrecognised_negation_and_uncertain_wording_count_as_present(self):
        for hx in UNRECOGNISED_OR_UNCERTAIN:
            with self.subTest(hx=hx):
                self.assertTrue(rules.find_unnegated(hx, rules.HARD_KEYWORDS), f"{hx!r} was treated as negated")
                out = apply_traffic_light([dict(AF_HIGH)], _generation("green"), _case(hx))
                self.assertEqual(out["light_color"], "orange", hx)

    def test_rules_version_is_pinned(self):
        # 改規則要改版本號，SAI A-01 與兩個服務的表測試一起更新。
        self.assertEqual(rules.RULES_VERSION, "contraindication-rules/1.0")


if __name__ == "__main__":
    unittest.main()
