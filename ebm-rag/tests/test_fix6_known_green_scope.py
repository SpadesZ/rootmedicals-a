# 模組定位: Fix 6 範圍紀錄測試（SAI 稽核 r3 H-1，提議修訂 A-10）：病人端「禁忌硬閘門」只認出血與過敏性休克。
#   這個檔案斷言**現況**：下面這些真的禁忌（機械瓣、懷孕、末期腎病、Child-Pugh C、一般藥物過敏、強效誘導劑）
#   目前不經過硬閘門，AF＋apixaban 病例照樣是綠燈。它是範圍紀錄，不是規格，也不是「應該綠燈」的主張：
#   哪一天補了藥物特定的禁忌規則（PROJECT_STATE B-23，需要醫師定規則、擁有者核准），就把對應的列翻成橘燈的斷言，
#   並把字串移到 tests/fixtures/hard_gate_bleeding_phrases.tsv 之類的只增不減表。
# 主要責任:
#   1. 讓 SAI INV-M1「不在範圍」那一條有可執行的證據（SAI 稽核 r3 H-1 的探針字串，逐字）。
#   2. 綠燈畫面的範圍說明（rm_ui.js GREEN_SCOPE_NOTE）提到的每一類，這裡都有一列。
#   3. Fix 7（SAI 稽核 r4 M-1）：出血「風險」狀態（血小板低下、消化性潰瘍、凝血異常、近期大手術、控制不良的高血壓、
#      併用 warfarin＋aspirin）不經過硬閘門。其中 CAUTION_KEYWORDS 有的詞只在檢索到的文獻也提到出血風險時降黃燈
#      （traffic_light.py 的 caution 閘門），文獻沒提到時是綠燈；其他的一律綠燈。輸血／Hb 驟降（D19、M-2）Fix 9 起因 OD-19 第三層是黃燈（「transfused」「PRBC」是出血相關字），Hb 數值本身仍不讀。
# 輸入契約: 合成病例；真的 apply_traffic_light 與共用規則檔。不連網、不呼叫模型。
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

# SAI 稽核 r3 H-1 的探針字串（逐字），與它們屬於哪一類禁忌。全部是 DOAC 的真禁忌或重要警示，**目前**都是綠燈。
KNOWN_GREEN_OUT_OF_SCOPE = (
    ("mechanical valve", "mechanical mitral valve replacement 2019"),
    ("mechanical valve", "機械性瓣膜置換"),
    ("pregnancy", "pregnant, 24 weeks gestation"),
    ("pregnancy", "懷孕 20 週"),
    ("renal failure", "ESRD on hemodialysis, eGFR 8"),
    ("hepatic failure", "severe hepatic impairment Child-Pugh C"),
    ("drug allergy (not anaphylaxis)", "allergy to apixaban (rash)"),
    ("drug interaction", "on rifampicin and carbamazepine"),
)


# SAI 稽核 r4 M-1 的探針（逐字）：出血「風險」狀態，不是已寫出的出血事件。
# (類別, 病史, 文獻沒提出血風險時的燈號, 文獻提到出血風險時的燈號)
BLEEDING_RISK_STATES = (
    ("thrombocytopenia", "thrombocytopenia, platelets 12k", "green", "yellow"),
    ("peptic ulcer", "active peptic ulcer", "green", "yellow"),
    ("coagulopathy", "coagulopathy", "green", "yellow"),
    ("thrombocytopenia (zh)", "血小板低下", "green", "yellow"),
    ("peptic ulcer (zh)", "消化性潰瘍", "green", "yellow"),
    ("recent major surgery", "recent major surgery 2 days ago", "green", "green"),
    ("uncontrolled hypertension", "uncontrolled hypertension 230/130", "green", "green"),
    ("antiplatelet + anticoagulant", "concurrent warfarin and aspirin", "green", "green"),
    # Fix 9（擁有者決定 OD-19）：「transfused」「PRBC」是出血相關字，沒被否定 → 第三層黃燈（不經過硬閘門）。
    ("numeric bleeding evidence (D19, r3d M-2)", "Hb dropped 13 -> 6.8 overnight, transfused 2 units PRBC", "yellow", "yellow"),
)
AF_RISK = dict(AF_HIGH, text=AF_HIGH["text"] + " Assess bleeding risk before starting anticoagulation.")


def _green_generation() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _case(hx: str) -> dict:
    return {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": hx}


class KnownGreenScopeRecordTests(unittest.TestCase):
    """範圍紀錄：出血以外的禁忌不經過硬閘門（SAI INV-M1「不在範圍」、PROJECT_STATE D21）。"""

    def test_non_bleeding_contraindications_are_not_seen_by_the_hard_gate_today(self):
        for category, history in KNOWN_GREEN_OUT_OF_SCOPE:
            with self.subTest(category=category, history=history):
                self.assertEqual(rules.find_unnegated(history, rules.HARD_KEYWORDS), "",
                                 f"{history!r} is now recognised: move it to the orange table and update SAI A-10")
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(history))
                self.assertEqual(out["light_color"], "green", history)
                self.assertNotIn("contraindication_hard_gate", [w.get("code") for w in out["warnings"]])

    def test_the_rules_file_states_the_same_scope(self):
        source = (EBM_RAG_ROOT / "rag_core" / "core4_ragging" / "contraindication_rules.py").read_text(encoding="utf-8")
        self.assertIn("只管已寫出的出血「事件」與過敏性休克", source)
        self.assertIn("出血「風險」狀態", source)


class BleedingRiskScopeRecordTests(unittest.TestCase):
    """範圍紀錄（SAI 稽核 r4 M-1）：出血風險狀態不經過硬閘門；caution 閘門要文獻也提到出血風險才降黃燈。"""

    def test_bleeding_risk_states_are_not_seen_by_the_hard_gate_today(self):
        for category, history, _plain, _risk in BLEEDING_RISK_STATES:
            with self.subTest(category=category, history=history):
                self.assertEqual(rules.find_unnegated(history, rules.HARD_KEYWORDS), "",
                                 f"{history!r} is now recognised: move it to the orange table and update SAI A-14")

    def test_caution_gate_needs_the_retrieved_evidence_to_mention_bleeding_risk(self):
        for category, history, plain, risk in BLEEDING_RISK_STATES:
            with self.subTest(category=category, history=history):
                out_plain = apply_traffic_light([dict(AF_HIGH)], _green_generation(), _case(history))
                out_risk = apply_traffic_light([dict(AF_RISK)], _green_generation(), _case(history))
                self.assertEqual(out_plain["light_color"], plain, history)
                self.assertEqual(out_risk["light_color"], risk, history)
                self.assertNotIn("contraindication_hard_gate", [w.get("code") for w in out_risk["warnings"]])


if __name__ == "__main__":
    unittest.main()
