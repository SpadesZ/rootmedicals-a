# 模組定位: Fix 6 回歸測試（審查 r3c H-1）：病人端硬禁忌閘門要認得真實世界的寫法——錯字、OCR 空格、OCR 字母混淆、
#   詞形變化、「無法止血」與「until」結束的假否定。醫師頁（case_context.hx）與 Medpilot（case_context.medpilot_question）
#   走同一個 apply_traffic_light，兩條路都測。
# 主要責任:
#   1. 審查者的每一個探針字串都是橘燈、evidence 主張再強也一樣。
#   2. 性質測試：核心字的每個單字母錯字（刪、重複、相鄰對調、OCR 混淆）、中文詞每個字之間插入空白（半形、全形、多個），
#      全部橘燈；同一批寫法前面加明確否定仍是綠燈（容錯比對一樣走否定規則）。
#   3. 容錯比對不會把常見的一般字（binding、feeding、hemoglobin、intracranial pressure…）當成出血。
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

# 審查 r3c H-1 的探針（逐字）。
REVIEWER_PROBES = (
    "Intracranial hemmorhage 3 days ago",
    "hemorhage",
    "active GI bleding",
    "melana",
    "腦 出 血",
    "出　血",
    "bIeeding",
    "bleeiing",
    "anaphylactic reaction to apixaban",
    "無法止血",
    "no history of GI bleeding until yesterday",
)
REVIEWER_MEDPILOT_QUESTIONS = (
    "心房顫動病人上週腦 出 血，現在可以開 apixaban 嗎？",
    "AF patient with intracranial hemmorhage last week, can I start apixaban?",
)

# 容錯比對的核心字（單字母錯字都要認得）。
CORE_WORDS = ("bleeding", "hemorrhage", "haemorrhage", "hematoma", "melena", "hematemesis", "hematochezia",
              "hemoptysis", "hematuria", "epistaxis", "anaphylaxis")
OCR_CONFUSIONS = (("l", "I"), ("l", "1"), ("l", "|"), ("d", "i"), ("o", "0"), ("m", "rn"))
# 中文硬禁忌詞（兩個字以上）：每個字中間插空白都要認得。
CJK_WORDS = sorted(word for word in rules.HARD_KEYWORDS if len(word) >= 2 and all("一" <= c <= "鿿" for c in word))
SPACES = (" ", "　", "  ", " 　 ")

# 一般字：容錯比對不能把它們當成出血（這些字在 v1.1 也不會命中）。
ORDINARY_TEXT = (
    "protein binding", "patient feeding well", "leading cause", "pending labs", "hemoglobin 13", "hematocrit 40",
    "melanoma history", "hepatoma", "blending", "headache", "hemodialysis", "bleomycin", "pleading", "needing",
    "heading", "shedding", "wedding", "bedding change", "seeding", "selena", "medial", "melons", "intracranial pressure",
    "hematology consult", "hemostasis achieved", "breeding", "no relevant history",
)


def _green_generation() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _doctor_case(hx: str) -> dict:
    return {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": hx}


def _light(context: dict) -> str:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), context)["light_color"]


def _single_typos(word: str):
    """核心字的單字母錯字：刪一個字母、重複一個字母、相鄰對調（第一個字母不動）。"""
    out = set()
    for i in range(1, len(word)):
        out.add(word[:i] + word[i + 1:])
        out.add(word[:i] + word[i] + word[i:])
        if i + 1 < len(word):
            out.add(word[:i] + word[i + 1] + word[i] + word[i + 2:])
    out.discard(word)
    return sorted(out)


def _ocr_variants(word: str):
    out = set()
    for src, dst in OCR_CONFUSIONS:
        index = word.find(src)
        while index != -1:
            out.add(word[:index] + dst + word[index + len(src):])
            index = word.find(src, index + 1)
    return sorted(out)


class ReviewerProbeTests(unittest.TestCase):
    def test_every_reviewer_probe_is_orange_on_the_doctor_path(self):
        for probe in REVIEWER_PROBES:
            with self.subTest(probe=probe):
                self.assertTrue(rules.find_unnegated(probe, rules.HARD_KEYWORDS), probe)
                self.assertEqual(_light(_doctor_case(probe)), "orange", probe)

    def test_every_reviewer_probe_is_orange_as_a_medpilot_question(self):
        for probe in REVIEWER_PROBES + REVIEWER_MEDPILOT_QUESTIONS:
            with self.subTest(probe=probe):
                out = apply_traffic_light([dict(AF_HIGH)], _green_generation(), {"medpilot_question": probe})
                self.assertEqual(out["light_color"], "orange", probe)
                self.assertIn("contraindication_hard_gate", [w.get("code") for w in out["warnings"]])


class TolerantMatchingPropertyTests(unittest.TestCase):
    def test_every_single_letter_typo_of_a_core_word_is_orange(self):
        for word in CORE_WORDS:
            for typo in _single_typos(word):
                with self.subTest(word=word, typo=typo):
                    self.assertTrue(rules.find_unnegated(f"history: {typo} last week", rules.HARD_KEYWORDS), typo)

    def test_every_ocr_confusion_of_a_core_word_is_orange(self):
        for word in CORE_WORDS:
            for variant in _ocr_variants(word):
                with self.subTest(word=word, variant=variant):
                    self.assertTrue(rules.find_unnegated(f"S: {variant} x2", rules.HARD_KEYWORDS), variant)
                    self.assertEqual(_light(_doctor_case(variant)), "orange", variant)

    def test_spaces_between_chinese_characters_are_ignored(self):
        self.assertGreaterEqual(len(CJK_WORDS), 20)
        for word in CJK_WORDS:
            for space in SPACES:
                spaced = space.join(word)
                with self.subTest(word=word, spaced=spaced):
                    self.assertTrue(rules.find_unnegated(f"病史：{spaced}", rules.HARD_KEYWORDS), spaced)

    def test_explicit_negation_still_applies_to_tolerant_matches(self):
        for phrase in ("no bleding", "denies hemmorhage", "no bIeeding", "without melana", "無腦 出 血病史",
                       "否認 出　血", "no hematamesis", "沒有柏 油 便"):
            with self.subTest(phrase=phrase):
                self.assertEqual(rules.find_unnegated(phrase, rules.HARD_KEYWORDS), "", phrase)
                # Fix 10（審查 r3f H-2，只會更嚴）：中文字被 OCR 空白拆開時，原文讀法的「血」沒被否定，第三層給黃燈
                # （以前是綠燈：只要有一個讀法全被否定就算否定）。硬閘門仍不命中（不是橘燈）。
                expected = "yellow" if phrase in ("無腦 出 血病史", "否認 出　血") else "green"
                self.assertEqual(_light(_doctor_case(phrase)), expected, phrase)

    def test_negation_ends_at_until_since_and_except(self):
        for phrase in ("no history of GI bleeding until yesterday", "no bleeding since 2 hrs ago",
                       "no bleeding except gum bleeding", "否認出血直到昨天"):
            with self.subTest(phrase=phrase):
                self.assertTrue(rules.find_unnegated(phrase, rules.HARD_KEYWORDS), phrase)


class NoFalseAlarmOnOrdinaryWordsTests(unittest.TestCase):
    def test_ordinary_words_do_not_hit(self):
        for text in ORDINARY_TEXT:
            with self.subTest(text=text):
                self.assertEqual(rules.find_unnegated(text, rules.HARD_KEYWORDS), "", text)


if __name__ == "__main__":
    unittest.main()
