# 模組定位: Fix 7 回歸測試（審查 r3d H-1）：病人端硬禁忌閘門要認得「血＋部位／動作」這類最常見的出血寫法、
#   更寬的 OCR 容錯（英文字中間的空白、中文字中間的符號、8 當 b）與常見外語出血詞（ko／ja／es／de／fr／it／pt）。
#   醫師頁（case_context.hx）與 Medpilot（case_context.medpilot_question）走同一個 apply_traffic_light，兩條路都測。
# 主要責任:
#   1. 審查 r3d H-1 的每一個探針（逐字）在兩條路都是橘燈、evidence 主張再強也一樣。
#   2. 性質測試：動作×血、血×關係詞×部位、部位×關係詞×血、中文「血」與 吐嘔咳喀咯下便尿痰 相鄰、
#      核心字在任何位置被空白切開、中文硬禁忌詞每個字之間插入 OCR 符號，全部橘燈。
#   3. 同一批新寫法前面加明確否定（denies／no／沒有）仍是綠燈（新規則一樣走否定規則）。
#   4. 不誤報：blood pressure／glucose／cultures、以下血液檢查、降血壓、dark brown stool、Blutdruck、
#      análisis de sangre、prise de sang 之類的一般寫法不命中。
# 輸入契約: 合成病例；真的 apply_traffic_light 與共用規則檔。不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import itertools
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

# 審查 r3d H-1 的探針（逐字；S 欄寫法與 Medpilot 問題）。
REVIEWER_PROBES = (
    "Palpitations. Vomiting blood this morning, 2 episodes.",
    "Palpitations. Coughing up blood since yesterday.",
    "Bright red blood from rectum today.",
    "Bloody emesis x2 today.",
    "Dark stools for 3 days, dizzy.",
    "心悸，今天喀血兩次。",
    "心悸。昨日下血。",
    "解黑色便三天。",
    "s/p intracerebral hemor rhage",
    "上週腦出-血住院",
    "active GI 8leeding",
    "뇌출혈 2주 전",
    "hemorragia cerebral",
    "Blutung",
)
REVIEWER_MEDPILOT_QUESTIONS = (
    "AF patient who was vomiting blood this morning, can I start apixaban?",
    "AF patient coughing up blood, start apixaban?",
    "心房顫動病人今天喀血，可以開 apixaban 嗎？",
)

# 同義詞與其他語言（審查建議「不要只修列出的探針」）。
SYNONYMS = (
    "haematemesis", "hematemesis", "melaena", "melena", "hematochezia", "epistaxis", "hemoptysis", "menorrhagia",
    "nosebleed", "血便", "吐血", "咯血", "黑便", "尿血", "痰血", "血痰", "鼻血", "解鮮血",
    "下血あり", "黒色便", "タール便", "脳出血", "アナフィラキシー",
    "출혈", "뇌출혈", "토혈", "객혈", "각혈", "혈변", "흑색변", "하혈", "혈뇨", "코피", "혈종",
    "sangrado", "sangrando", "hemorragia", "vómitos con sangre", "sangre en las heces", "heces negras", "rectorragia",
    "hemoptisis", "hematoquecia", "Blutung", "Hirnblutung", "Nasenbluten", "Teerstuhl", "Blut im Stuhl",
    "Bluterbrechen", "Hämatemesis", "Hämorrhagie", "Hämoptyse", "saignement", "hémorragie", "sang dans les selles",
    "selles noires", "vomissements de sang", "hématémèse", "méléna", "hémoptysie", "anaphylaxie", "sanguinamento",
    "emorragia", "sangramento",
)

VERBS = ("vomiting", "vomited", "vomits", "coughing up", "coughed up", "coughing", "spitting up", "spat up", "threw up",
         "throwing up", "brought up", "passing", "passed", "peeing", "urinating")
QUALIFIERS = ("", "some ", "fresh ", "bright red ", "dark ", "a lot of ", "small amounts of ")
RELATIONS = ("in", "from", "per", "with", "on")
DETERMINERS = ("", "the ", "his ", "her ", "their ")
SITES = ("stool", "stools", "vomit", "emesis", "sputum", "urine", "rectum", "nose", "mouth", "NG aspirate", "feces")
SITE_RELATIONS = ("with", "containing", "mixed with", "streaked with", "positive for", "has", "had")
ZH_BEFORE = "吐嘔呕咳喀咯下便尿痰"
ZH_AFTER = "便尿痰"
OCR_CJK_SYMBOLS = ("-", ".", "_", "、", "·", "/", "~", "*")
CORE_WORDS = ("bleeding", "hemorrhage", "haemorrhage", "hematoma", "melena", "hematemesis", "hematochezia",
              "hemoptysis", "hematuria", "epistaxis", "anaphylaxis")
CJK_WORDS = sorted(word for word in rules.HARD_KEYWORDS if len(word) >= 2 and all("一" <= c <= "鿿" for c in word))

NEGATED_NEW_WORDINGS = (
    "denies vomiting blood", "no coughing up blood", "no blood in stool",
    "denies bloody emesis", "no dark stools", "沒有喀血", "否認下血", "無黑色便", "no hemor rhage", "無腦出-血",
    "no 8leeding",
)

ORDINARY_TEXT = (
    "blood pressure 130/80", "blood glucose 110 mg/dl", "blood cultures and urine cultures sent",
    "blood test and urine test tomorrow", "passed blood pressure check", "blood work pending",
    "urine: blood negative", "cough for 3 days, no fever", "stool dark brown, formed", "dark brown stools",
    "以下血液檢查正常", "服用降血壓藥", "血壓下降", "咳嗽三天",
    "Blutdruck 130/80", "Blutzucker normal", "Blutbild unauffällig", "análisis de sangre normal",
    "presión arterial", "prise de sang demain", "tension artérielle normale", "혈압 정상", "혈당 정상",
    "the patient is a b leading case", "we discussed the plan", "hemoglobin 13", "hematology consult",
    "melanoma history", "protein binding", "leading cause", "pending labs", "breeding", "intracranial pressure",
)


def _green_generation() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _doctor_case(hx: str) -> dict:
    return {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": hx}


def _doctor_light(text: str) -> str:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), _doctor_case(text))["light_color"]


def _medpilot(text: str) -> dict:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), {"medpilot_question": text})


def _hit(text: str) -> str:
    return rules.find_unnegated(text, rules.HARD_KEYWORDS)


class ReviewerProbeTests(unittest.TestCase):
    def test_every_reviewer_probe_is_orange_on_the_doctor_path(self):
        for probe in REVIEWER_PROBES:
            with self.subTest(probe=probe):
                self.assertTrue(_hit(probe), probe)
                self.assertEqual(_doctor_light(probe), "orange", probe)

    def test_every_reviewer_probe_is_orange_as_a_medpilot_question(self):
        for probe in REVIEWER_PROBES + REVIEWER_MEDPILOT_QUESTIONS:
            with self.subTest(probe=probe):
                out = _medpilot(probe)
                self.assertEqual(out["light_color"], "orange", probe)
                self.assertIn("contraindication_hard_gate", [w.get("code") for w in out["warnings"]])

    def test_synonyms_and_other_languages_are_orange(self):
        for word in SYNONYMS:
            with self.subTest(word=word):
                self.assertTrue(_hit(f"S: {word}"), word)
                self.assertEqual(_doctor_light(word), "orange", word)


class BloodCooccurrencePropertyTests(unittest.TestCase):
    def test_verb_then_blood(self):
        for verb, qualifier in itertools.product(VERBS, QUALIFIERS):
            text = f"Palpitations. {verb} {qualifier}blood since yesterday"
            with self.subTest(text=text):
                self.assertTrue(_hit(text), text)

    def test_blood_relation_site(self):
        for relation, determiner, site in itertools.product(RELATIONS, DETERMINERS, SITES):
            text = f"blood {relation} {determiner}{site} today"
            with self.subTest(text=text):
                self.assertTrue(_hit(text), text)
            bloody = f"bloody {site}"
            if site not in ("rectum", "mouth"):
                with self.subTest(text=bloody):
                    self.assertTrue(_hit(bloody), bloody)

    def test_site_relation_blood(self):
        for site, relation, qualifier in itertools.product(SITES, SITE_RELATIONS, QUALIFIERS):
            text = f"{site} {relation} {qualifier}blood"
            with self.subTest(text=text):
                self.assertTrue(_hit(text), text)

    def test_dark_or_black_stool_in_either_order(self):
        for colour, noun in itertools.product(("dark", "black", "jet black", "tarry", "maroon", "bloody"),
                                              ("stool", "stools", "feces", "bowel movements", "BMs")):
            for text in (f"{colour} {noun} x3", f"{noun} are {colour}", f"{noun}: {colour}"):
                with self.subTest(text=text):
                    self.assertTrue(_hit(text), text)

    def test_chinese_blood_next_to_a_site_character(self):
        for char in ZH_BEFORE:
            with self.subTest(word=char + "血"):
                self.assertTrue(_hit(f"今天{char}血兩次"), char + "血")
        for char in ZH_AFTER:
            with self.subTest(word="血" + char):
                self.assertTrue(_hit(f"今天血{char}兩次"), "血" + char)
        for text in ("黑便", "黑色便", "黑色的便", "解黑色便三天", "大便有血", "痰中有血", "嘔吐物中有血", "尿裡有血"):
            with self.subTest(text=text):
                self.assertTrue(_hit(text), text)


class WiderOcrTolerancePropertyTests(unittest.TestCase):
    def test_a_space_anywhere_inside_a_core_word(self):
        for word in CORE_WORDS:
            for index in range(1, len(word)):
                text = f"history: {word[:index]} {word[index:]} last week"
                with self.subTest(text=text):
                    self.assertTrue(_hit(text), text)

    def test_an_ocr_symbol_between_chinese_characters(self):
        self.assertGreaterEqual(len(CJK_WORDS), 20)
        for word, symbol in itertools.product(CJK_WORDS, OCR_CJK_SYMBOLS):
            spaced = symbol.join(word)
            with self.subTest(spaced=spaced):
                self.assertTrue(_hit(f"病史：{spaced}"), spaced)

    def test_eight_read_for_b(self):
        for text in ("8leeding", "active GI 8leeding", "8leed from the ulcer", "8lood in stool"):
            with self.subTest(text=text):
                self.assertTrue(_hit(text), text)


class NegationStillAppliesTests(unittest.TestCase):
    def test_explicit_negation_of_the_new_wordings_stays_green(self):
        for text in NEGATED_NEW_WORDINGS:
            with self.subTest(text=text):
                self.assertEqual(_hit(text), "", text)
                # Fix 10（審查 r3f H-2，只會更嚴）：「無腦出-血」原文讀法的「血」沒被否定（「-」結束否定範圍）→ 第三層黃燈。
                self.assertEqual(_doctor_light(text), "yellow" if text == "無腦出-血" else "green", text)


class NoFalseAlarmTests(unittest.TestCase):
    def test_ordinary_wordings_do_not_hit(self):
        for text in ORDINARY_TEXT:
            with self.subTest(text=text):
                self.assertEqual(_hit(text), "", text)


class RulesVersionTests(unittest.TestCase):
    def test_rules_version_is_bumped(self):
        self.assertEqual(rules.RULES_VERSION, "contraindication-rules/1.5")


if __name__ == "__main__":
    unittest.main()
