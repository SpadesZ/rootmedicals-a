# 模組定位: Fix 10 回歸測試（審查 r3f H-1、H-2、M-1、M-2，SAI 稽核 r6 H-1、L-4；擁有者決定 OD-19）。
# 主要責任（每一類都要「真正的出血事件永遠不是綠燈」；只會讓燈號更嚴）:
#   1. SAI r6 H-1／r3f M-2：否定清單規則。逗號只在最後一個連接詞之前延續清單；清單成員之間夾修飾語（active、rectal、
#      gi、ongoing、severe、today、時間字）就是新子句；混用 or 與 and、連接詞之後的「、」也結束清單。性質測試：
#      否定清單（2～3 個出血字）＋（逗號、分號、或混用的 and）＋任何出血事件 → 一定不是綠燈。
#   2. r3f H-1：中文「血液／血中／血球」。部位＋（中有）血液 → 橘燈；輸血中、輸了兩袋血液、輸注紅血球 → 至少黃燈；
#      檢查／科別寫法（血液檢查、血液科、血液透析、血中濃度、紅血球 4.5M）照舊綠燈。英文與中文成對的性質測試：
#      中文寫法的燈號一定和英文一樣或更嚴。
#   3. r3f H-2、SAI r6 L-4：第三層要「每一個讀法都全被否定」才算否定；欄位界線（：、 / 換行 -）結束否定範圍。
#   4. r3f M-1：顏色、血塊、縮寫描述的出血（大便呈鮮紅色、暗紅色大便、紅色尿液、red stools、clots per rectum、BRB PR、
#      bld in stool、tar-colored stools、瘀青／瘀斑）至少黃燈；英文 bruising 與中文 瘀青 一樣是黃燈。
#   5. Medpilot 路徑（medpilot_question）同樣不是綠燈。
# 輸入契約: 合成病例；真的 apply_traffic_light（ICD gate、evidence_basis）與共用規則檔。不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import itertools
import pathlib
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (EBM_RAG_ROOT, EBM_RAG_ROOT / "tests"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from rag_core.core4_ragging import contraindication_rules as rules  # noqa: E402
from test_fix9_od19_bleeding_review import codes, light_for, medpilot_light_for  # noqa: E402

RANK = {"green": 0, "yellow": 1, "orange": 2}

# SAI 稽核 r6 H-1（逐字；在 9870c97 都是橘燈，在 5abb864 都是綠燈）。
SAI_R6_H1 = (
    "No hematemesis or melena, active bleeding from the stoma",
    "denies melena or hematochezia, rectal bleeding today",
    "No melena or hematochezia, GI bleed 2 days ago",
    "denies melena or hematochezia, ICH last week",
    "Denies melena or hematochezia, coffee-ground emesis today",
    "Denies hematemesis or melena, hematochezia this morning.",
    "denies melena or hematochezia and ICH last week",
    "Patient denies melena and hematochezia, rectal bleeding 2 days ago",
)
# 審查 r3f M-2（逐字）。
R3F_M2 = ("No hematuria and active rectal bleeding", "No melena and ongoing hematemesis", "Denies melena and severe epistaxis")
# 已寫出的出血事件（字本身在硬閘門裡）→ 必須橘燈。
EVENTS = ("active bleeding from the stoma", "rectal bleeding today", "GI bleed 2 days ago", "ICH last week",
          "coffee-ground emesis today", "hematochezia this morning", "hematemesis yesterday", "active bleeding",
          "severe epistaxis", "ongoing hematemesis", "melena x2", "BRBPR this morning")
# 第三層才認得的字 → 至少黃燈。
REVIEW_EVENTS = ("petechiae noted", "bruising on both arms", "transfused 2 units")
DENIAL_WORDS = ("melena", "hematochezia", "hematemesis", "hematuria", "bleeding", "bruising", "epistaxis")
DENIAL_TRIGGERS = ("No", "Denies", "Patient denies", "Negative for", "without")


def _denial_lists():
    for trigger in DENIAL_TRIGGERS:
        for first, second in itertools.permutations(DENIAL_WORDS[:4], 2):
            yield f"{trigger} {first} or {second}", "or"
            yield f"{trigger} {first}/{second}", "or"
            yield f"{trigger} {first} and {second}", "and"
        yield f"{trigger} melena, hematochezia, or hematemesis", "or"
        yield f"{trigger} melena, hematochezia and hematuria", "and"


class DenialListTests(unittest.TestCase):
    def test_sai_r6_h1_sentences_are_never_green(self):
        for text in SAI_R6_H1 + R3F_M2:
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_property_denial_list_then_a_real_event_is_never_green(self):
        # 否定清單 ＋ 逗號（最後一個連接詞之後）／分號／「，」／混用的 and ＋ 任何出血事件 → 硬閘門事件橘燈，第三層事件至少黃燈。
        for (denial, conjunction), event in itertools.product(_denial_lists(), EVENTS + REVIEW_EVENTS):
            joints = [", ", "; ", "，"] + ([" and "] if conjunction == "or" else [])
            for joint in joints:
                text = f"{denial}{joint}{event}"
                with self.subTest(text=text):
                    light = light_for(text)["light_color"]
                    expected = "orange" if event in EVENTS else "yellow"
                    self.assertGreaterEqual(RANK[light], RANK[expected], text)

    def test_property_a_modifier_between_members_starts_a_new_clause(self):
        modifiers = ("active", "rectal", "GI", "ongoing", "severe", "today", "recent", "massive")
        for trigger, first, modifier in itertools.product(DENIAL_TRIGGERS, ("melena", "hematuria"), modifiers):
            for conjunction in (" or ", " and ", ", "):
                text = f"{trigger} {first}{conjunction}{modifier} bleeding"
                with self.subTest(text=text):
                    self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_property_a_member_that_starts_with_a_modifier_starts_a_new_clause(self):
        for trigger, first in itertools.product(DENIAL_TRIGGERS, ("melena", "hematuria", "hematemesis")):
            for conjunction in (" or ", " and "):
                text = f"{trigger} {first}{conjunction}active bleeding"
                with self.subTest(text=text):
                    self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_chinese_list_rules(self):
        for text in ("否認黑便或血便，昨天吐血", "否認黑便或血便、吐血", "否認黑便及血便，今早解血便",
                     "無黑便或血便；目前活動性出血", "否認黑便或活動性出血"):
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_clear_denial_lists_stay_green(self):
        for text in ("Denies melena or hematochezia.", "denies hematemesis, melena, or hematochezia",
                     "No melena, hematochezia, or hematemesis.", "No melena and no hematochezia.",
                     "denies melena/hematochezia", "Denies melena or hematochezia today", "否認黑便及血便。",
                     "否認吐血、黑便或血便", "無黑便或血便", "否認黑便、血便", "denies melena and BRBPR"):
            with self.subTest(text=text):
                self.assertEqual(rules.find_unnegated(text, rules.HARD_KEYWORDS), "", text)
                self.assertEqual(light_for(text)["light_color"], "green", text)


# 審查 r3f H-1（逐字或同句型）。
R3F_H1_SITE_BLOOD = ("心悸。痰中有血液。", "心悸，大便中有血液兩天。", "嘔吐物中有血液", "尿中有血液", "痰裡帶血液",
                     "尿液中有血液")
R3F_H1_TRANSFUSION = ("心悸，目前輸血中，Hb 7.1。", "病人昨天輸了兩袋血液", "昨日輸注紅血球 2U", "今天輸血小板一袋",
                      "輸注血漿 2U")
NOT_BLEEDING_BLOOD_WORDS = ("血液檢查正常", "血液科門診追蹤", "血液透析每週三次", "血液培養陰性", "血中濃度偏低",
                            "血液中酒精濃度", "紅血球 4.5M", "白血球 8000", "輸液 500ml", "輸液後血壓上升", "血液常規正常")
# 英文硬閘門的「blood＋部位」與輸血寫法，配中文同義寫法：中文的燈號要和英文一樣或更嚴。
EN_ZH_PAIRS = (
    ("Palpitations. Blood in sputum.", "心悸。痰中有血液。"),
    ("Palpitations. Blood in stool for two days.", "心悸，大便中有血液兩天。"),
    ("Blood in vomit.", "嘔吐物中有血液。"),
    ("Blood in urine.", "尿中有血液。"),
    ("Blood in urine.", "尿液中有血液。"),
    ("Sputum with blood.", "痰中有血。"),
    ("Vomiting blood.", "吐血。"),
    ("Coughing up blood.", "咳血。"),
    ("Bloody stools.", "血便。"),
    ("Transfused 2 units last month for anemia.", "上個月因貧血輸了兩袋血液。"),
    ("Transfusion ongoing.", "目前輸血中。"),
    ("PRBC transfusion today.", "今天輸注紅血球。"),
    ("Easy bruising.", "容易瘀青。"),
    ("Ecchymosis on the arm.", "手臂瘀斑。"),
    ("Maroon stools.", "暗紅色大便。"),
    ("Black tarry stools.", "瀝青樣便。"),
    ("Bright red blood per rectum.", "大便呈鮮紅色。"),
)


class ChineseBloodWordTests(unittest.TestCase):
    def test_site_plus_blood_liquid_is_orange(self):
        for text in R3F_H1_SITE_BLOOD:
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_transfusion_is_at_least_yellow(self):
        for text in R3F_H1_TRANSFUSION:
            with self.subTest(text=text):
                self.assertTrue(rules.find_bleeding_word(text), text)
                self.assertIn(light_for(text)["light_color"], {"yellow", "orange"}, text)

    def test_test_and_department_words_stay_green(self):
        for text in NOT_BLEEDING_BLOOD_WORDS:
            with self.subTest(text=text):
                self.assertEqual(rules.find_bleeding_word(text), "", text)
                self.assertEqual(light_for(text)["light_color"], "green", text)

    def test_negated_forms_stay_green(self):
        for text in ("痰中沒有血液", "否認輸血", "無輸血", "沒有瘀青", "無紅色尿液", "否認大便呈鮮紅色"):
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "green", text)

    def test_property_chinese_wording_is_at_least_as_strict_as_english(self):
        for english, chinese in EN_ZH_PAIRS:
            with self.subTest(english=english, chinese=chinese):
                en_light = light_for(english)["light_color"]
                zh_light = light_for(chinese)["light_color"]
                self.assertNotEqual(en_light, "green", english)
                self.assertGreaterEqual(RANK[zh_light], RANK[en_light], f"{english!r}={en_light} {chinese!r}={zh_light}")


# 審查 r3f H-2（逐字）與 SAI r6 L-4（逐字）。
R3F_H2_FIELD_LISTS = ("胸痛：無/血絲痰", "藥物過敏：無、潛血 3+", "過敏史：無、輸血史：有", "外傷：無、瘀血多處",
                      "發燒：無、血跡於衛生紙")
SAI_R6_L4 = ("無-輸血", "無 / 輸血 2U")


class ReadingNegationTests(unittest.TestCase):
    def test_reviewer_field_lists_are_not_green(self):
        for text in R3F_H2_FIELD_LISTS + SAI_R6_L4:
            with self.subTest(text=text):
                self.assertTrue(rules.find_bleeding_word(text), text)
                self.assertNotEqual(light_for(text)["light_color"], "green", text)

    def test_property_a_field_separator_ends_the_negation(self):
        fields = ("胸痛", "藥物過敏", "過敏史", "外傷", "發燒", "手術史")
        separators = ("、", "/", "／", " / ", "-", "\n", "；")
        words = ("血絲痰", "潛血 3+", "輸血史：有", "瘀血多處", "血跡", "瘀青", "輸血 2U", "紅色尿液")
        for field, separator, word in itertools.product(fields, separators, words):
            text = f"{field}：無{separator}{word}"
            with self.subTest(text=text):
                self.assertNotEqual(light_for(text)["light_color"], "green", text)

    def test_newline_is_a_field_boundary_for_the_hard_gate_too(self):
        for text in ("過敏史：無\n吐血兩次", "No\nactive bleeding from the stoma", "外傷：無\n解黑便"):
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_a_negation_in_every_reading_still_counts(self):
        for text in ("無出血", "否認輸血", "沒有瘀血", "No bleeding.", "無 輸血"):
            with self.subTest(text=text):
                self.assertEqual(rules.find_bleeding_word(text), "", text)
                self.assertEqual(light_for(text)["light_color"], "green", text)


# 審查 r3f M-1（逐字）：顏色、血塊、縮寫。硬閘門認得的（大便顏色、血塊、BRB、bld）是橘燈，其他至少黃燈。
R3F_M1_ORANGE = ("心悸，大便呈鮮紅色三次。", "解暗紅色大便", "大便顏色暗紅", "red stools x3", "stool was red",
                 "Palpitations. Passing clots per rectum since this morning.", "bladder clots", "Palpitations. BRB PR x2 today.",
                 "bld in stool", "tar-colored stools", "瀝青樣便", "clots PR")
R3F_M1_YELLOW = ("嘔吐物呈紅色", "導尿管有紅色尿液", "尿液呈粉紅色", "皮下瘀斑", "大量瘀青", "抽血處瘀青", "pink urine",
                 "urine looked red", "red-tinged sputum")
COLOUR_NOT_BLEEDING = ("紅疹", "皮膚紅腫", "red rash on arms", "red eyes", "urine clear yellow", "粉紅色皮膚", "紅色藥丸",
                       "stool brown, formed", "clot in left atrial appendage", "LA clot on TEE", "tea-colored urine")


class ColourClotAbbreviationTests(unittest.TestCase):
    def test_reviewer_colour_clot_and_abbreviation_wordings(self):
        for text in R3F_M1_ORANGE:
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "orange", text)
        for text in R3F_M1_YELLOW:
            with self.subTest(text=text):
                self.assertIn(light_for(text)["light_color"], {"yellow", "orange"}, text)

    def test_english_bruising_and_chinese_bruise_words_match(self):
        for english, chinese in (("bruising", "瘀青"), ("ecchymosis", "瘀斑"), ("petechiae", "瘀點"), ("purpura", "紫斑")):
            with self.subTest(english=english, chinese=chinese):
                self.assertEqual(light_for(english)["light_color"], light_for(chinese)["light_color"])
                self.assertEqual(light_for(chinese)["light_color"], "yellow")

    def test_ordinary_colour_words_stay_green(self):
        for text in COLOUR_NOT_BLEEDING:
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "green", text)


class MedpilotPathTests(unittest.TestCase):
    """Medpilot 的顏色由警示代碼決定（llmebm：contraindication_hard_gate → 橘燈、patient_bleeding_word_review → 黃燈），
    不看 light_color（問題沒有 ICD，light_color 本來就不是綠燈）。所以這裡斷言警示代碼。"""

    HARD = ("心房顫動病人痰中有血液，可以開 apixaban 嗎？",
            "atrial fibrillation patient passing clots per rectum, start apixaban?",
            "AF patient, denies melena or hematochezia, rectal bleeding today, start apixaban?",
            "AF patient, No hematuria and active rectal bleeding, start apixaban?",
            "心房顫動病人大便呈鮮紅色，apixaban？")
    REVIEW = ("心房顫動病人胸痛：無/血絲痰，apixaban？", "心房顫動病人目前輸血中，可以開 apixaban 嗎？",
              "心房顫動病人手臂大量瘀青，apixaban？")

    def test_new_hard_classes_raise_the_hard_gate_in_medpilot(self):
        for text in self.HARD:
            with self.subTest(text=text):
                self.assertIn("contraindication_hard_gate", codes(medpilot_light_for(text)), text)

    def test_new_review_classes_raise_the_review_warning_in_medpilot(self):
        for text in self.REVIEW:
            with self.subTest(text=text):
                self.assertIn("patient_bleeding_word_review", codes(medpilot_light_for(text)), text)


if __name__ == "__main__":
    unittest.main()
