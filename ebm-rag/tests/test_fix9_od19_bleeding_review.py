# 模組定位: Fix 9 回歸測試（擁有者決定 OD-19；審查 r3e H-1、H-2、M-1、M-2）。
# 主要責任:
#   1. OD-19 第三層（只會升燈，不會降燈）：病人端文字有出血相關字（血、bleed、hemo、melena、OB、guaiac、ooz、
#      transfus、PRBC、spotting、岀、外語出血字…）而且沒有被明確否定 → 至少黃燈，警示代碼 patient_bleeding_word_review。
#   2. 審查 r3e H-1 的 10 句（已寫出的出血事件）→ 橘燈；H-2「抗凝詞＋禁忌詞同子句、不論語序」→ 橘燈。
#   3. M-1：雙重否定（not without bleeding、不是沒有出血、並非無出血）與限時否定（no bleeding in the last 2 hours）
#      不算否定 → 橘燈。
#   4. M-2：AF 例行寫法（HAS-BLED score 1、Low bleeding risk、Bleeding precautions explained）不再是橘燈，經第三層最多黃燈；
#      明確否認（Denies melena or hematochezia、否認黑便及血便）維持綠燈；真正的出血事件不會因此變綠。
#   5. 性質測試：字根 × 句型的組合，沒被否定就一定不是綠燈；被否定才可能綠燈；第三層永遠不會把橘燈降成黃燈。
# 輸入契約: 合成病例；真的 apply_traffic_light（ICD gate、evidence_basis）與共用規則檔。不連網、不呼叫模型。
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
REVIEW_CODE = "patient_bleeding_word_review"

# 審查 r3e H-1 的 10 句（逐字，r3e 在 9a9f1ed 上都是綠燈＋evidence_backed）。
R3E_H1_EVENTS = (
    "Melanotic stools since yesterday.",
    "Heme-positive stool on rectal exam.",
    "Stool OB (+).",
    "糞便潛血：陽性。",
    "大便黑色兩天。",
    "胃鏡後傷口仍未止血。",
    "吐咖啡色物一次。",
    "昨日腦\u5c80血住院。",  # 岀（U+5C80，出的異體字）
    "Fresh PR blood this morning.",
    "Wound oozing at the incision site.",
)
# 審查 r3e H-2（逐字）與同一類的其他語序、藥名。
R3E_H2_ANTICOAG_CONTRA = (
    "Palpitations. Anticoagulation contraindicated per neurology.",
    "抗凝血劑禁忌（神經科會診）。",
    "DOAC contraindicated",
    "CI to anticoagulation",
    "禁用抗凝血劑",
    "不可使用抗凝血劑",
    "contraindication: anticoagulation",
    "Warfarin is contraindicated (recent fall with head injury).",
    "apixaban contraindicated per GI",
    "contraindicated: heparin",
    "抗凝治療禁忌",
)
R3E_H2_NEGATED = (
    "No contraindication to anticoagulation.",
    "Anticoagulation not contraindicated.",
    "Anticoagulation is not contraindicated per neurology.",
    "無抗凝禁忌",
    "抗凝血劑無禁忌",
    "Contraindications to anticoagulation: none.",
    "抗凝血劑禁忌：無",
    "heparin drip no contraindications",
)
# 審查 r3e M-1（逐字）：雙重否定、限時否定。
R3E_M1_NOT_NEGATED = (
    "not without bleeding",
    "never without bleeding",
    "不是沒有出血",
    "並非無出血",
    "No bleeding in the last 2 hours",
    "no bleeding x 2 days",
    "free of bleeding for only 2 days",
    "Not without bleeding after polypectomy.",
    "並非無出血，昨日仍有滲。",
    "過去兩小時沒有出血",
    "2小時內無出血",
    "not bleeding anymore",
)
# 審查 r3e M-2（逐字）：AF 例行寫法。風險／評估用語最多黃燈（OD-19 第三層），明確否認維持綠燈。
R3E_M2_RISK_WORDING = (
    "Palpitations. HAS-BLED score 1, CHA2DS2-VASc 3.",
    "Low bleeding risk.",
    "Bleeding precautions explained.",
    "high risk of bleeding discussed with patient",
    "低出血風險",
    "出血風險高",
)
R3E_M2_DENIALS = (
    "Denies melena or hematochezia.",
    "否認黑便及血便。",
    "denies hematemesis, melena, or hematochezia",
    "No melena and no hematochezia.",
    "否認吐血、黑便或血便",
)
# OD-19：不在硬閘門片語表、但有出血相關字、沒被否定 → 至少黃燈。
OD19_YELLOW = (
    "Hb dropped 13 -> 6.8 overnight, transfused 2 units PRBC",
    "guaiac positive?",
    "some spotting last week",
    "easy bruising on arms",
    "hemostasis achieved after clipping",
    "blood noted on the pillow",
    "OB",
    "pink-tinged urine, ? hematuria resolved",
    "抽完血後針孔一直有血",
    "輸血兩袋",
    "瘀血",
    "鼻衄",
    "Blut im Verband",
    "sangre en el apósito",
    "피가 남",
    "牙齦有血絲",
    "occult GI loss suspected",
    "HAS-BLED 2",
)
# 明確否定或檢驗陰性 → 綠燈；量測／檢驗／非出血的「血」字 → 綠燈（不能因為字根太寬把例行病歷全變黃）。
OD19_GREEN = (
    "no relevant history",
    "No bleeding.",
    "Denies blood in stool.",
    "Stool OB (-).",
    "FOBT negative",
    "occult blood: negative",
    "guaiac negative stool",
    "潛血陰性",
    "無出血",
    "沒有血便",
    "blood pressure 130/80, blood glucose 110",
    "BP 130/80, hemodynamically stable, hemoglobin 13.2 g/dL, hematocrit 40%",
    "blood cultures pending; on blood thinners before",
    "高血壓、高血糖、血脂異常",
    "抗凝血劑：apixaban；抗血小板藥：無",
    "心肌缺血病史，血管攝影正常，血小板 250k，血紅素 13",
    "ESRD on hemodialysis",
    "hematology consult for anemia work-up",
    "chemotherapy completed",
    "Blutdruck 130/80",
    "혈압 130/80",
    "OB/GYN follow-up",
    "Haemophilus influenzae pneumonia",
    "HemoCue 12.1",
    "blood-thinning medication reviewed",
    "BP 120/80, HR 80, abdominal pain",
    "warfarin, INR 2.5",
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


def medpilot_light_for(question: str) -> dict:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), {"medpilot_question": question})


def codes(out: dict) -> list:
    return [warning.get("code") for warning in out["warnings"]]


class ReviewerH1EventsAreOrangeTests(unittest.TestCase):
    def test_r3e_h1_sentences_are_orange_on_the_doctor_path_and_in_medpilot(self):
        for text in R3E_H1_EVENTS:
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)
                self.assertEqual(medpilot_light_for(f"AF patient with {text} can I start apixaban?")["light_color"],
                                 "orange", text)

    def test_variant_character_is_folded(self):
        self.assertEqual(rules.normalize_text("腦\u5c80血"), "腦出血")
        self.assertEqual(rules.normalize_text("鼻\u8842"), "鼻衄")

    def test_negated_forms_of_the_new_wordings_stay_green(self):
        for text in ("No melanotic stools.", "Stool OB (-).", "否認大便黑色", "wound not oozing", "no PR blood"):
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "green", text)


class AnticoagulantContraindicationTests(unittest.TestCase):
    def test_anticoagulant_and_contraindication_in_one_clause_is_orange_in_any_order(self):
        for text in R3E_H2_ANTICOAG_CONTRA:
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_property_every_drug_term_and_contra_term_in_both_orders(self):
        drugs = ("anticoagulation", "anticoagulants", "DOAC", "NOAC", "warfarin", "heparin", "enoxaparin",
                 "rivaroxaban", "dabigatran", "edoxaban", "抗凝血劑", "抗凝藥", "華法林", "肝素")
        contras = ("contraindicated", "contraindication", "禁忌", "禁用", "不可使用")
        for drug, contra in itertools.product(drugs, contras):
            for text in (f"{drug} {contra}", f"{contra} {drug}", f"{drug}：{contra}"):
                with self.subTest(text=text):
                    self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)

    def test_negated_contraindication_stays_green(self):
        for text in R3E_H2_NEGATED:
            with self.subTest(text=text):
                self.assertEqual(rules.find_unnegated(text, rules.HARD_KEYWORDS), "", text)
                self.assertEqual(light_for(text)["light_color"], "green", text)

    def test_contraindication_in_another_clause_is_not_this_rule(self):
        self.assertEqual(light_for("Start apixaban. NSAIDs contraindicated (CKD).")["light_color"], "green")


class DoubleAndTimeLimitedNegationTests(unittest.TestCase):
    def test_double_and_time_limited_negation_do_not_count_as_negation(self):
        for text in R3E_M1_NOT_NEGATED:
            with self.subTest(text=text):
                self.assertTrue(rules.find_unnegated(text, rules.HARD_KEYWORDS), text)
                self.assertEqual(light_for(text)["light_color"], "orange", text)

    def test_plain_negation_still_counts(self):
        for text in ("No bleeding.", "無出血", "沒有出血", "denies bleeding", "No bleeding noted."):
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "green", text)


class RiskWordingAndDenialListTests(unittest.TestCase):
    def test_risk_wording_is_not_orange_but_at_least_yellow(self):
        for text in R3E_M2_RISK_WORDING:
            with self.subTest(text=text):
                self.assertEqual(rules.find_unnegated(text, rules.HARD_KEYWORDS), "", text)
                out = light_for(text)
                self.assertEqual(out["light_color"], "yellow", text)
                self.assertIn(REVIEW_CODE, codes(out))
                self.assertNotIn("contraindication_hard_gate", codes(out))

    def test_explicit_denial_lists_stay_green(self):
        for text in R3E_M2_DENIALS:
            with self.subTest(text=text):
                self.assertEqual(rules.find_unnegated(text, rules.HARD_KEYWORDS), "", text)
                self.assertEqual(rules.find_bleeding_word(text), "", text)
                self.assertEqual(light_for(text)["light_color"], "green", text)

    def test_a_real_event_after_a_denial_list_is_still_orange(self):
        for text in ("Denies melena or hematochezia since yesterday", "denies melena but hematochezia today",
                     "Denies chest pain and reports active gastrointestinal bleeding", "否認黑便，但有血便",
                     "no melena, active bleeding from the stoma"):
            with self.subTest(text=text):
                self.assertEqual(light_for(text)["light_color"], "orange", text)


class OD19YellowPassTests(unittest.TestCase):
    def test_unnegated_bleeding_words_give_at_least_yellow_with_a_reason(self):
        for text in OD19_YELLOW:
            with self.subTest(text=text):
                self.assertTrue(rules.find_bleeding_word(text), text)
                out = light_for(text)
                self.assertIn(out["light_color"], {"yellow", "orange"}, text)
                if out["light_color"] == "yellow":
                    warning = next(w for w in out["warnings"] if w.get("code") == REVIEW_CODE)
                    self.assertTrue(warning.get("term"), warning)

    def test_medpilot_question_with_a_bleeding_word_is_yellow(self):
        out = medpilot_light_for("AF patient, HAS-BLED 2, transfused last month: start apixaban?")
        self.assertEqual(out["light_color"], "yellow")
        self.assertIn(REVIEW_CODE, codes(out))

    def test_clear_negation_and_non_bleeding_blood_words_stay_green(self):
        for text in OD19_GREEN:
            with self.subTest(text=text):
                self.assertEqual(rules.find_bleeding_word(text), "", text)
                out = light_for(text)
                self.assertEqual(out["light_color"], "green", text)
                self.assertNotIn(REVIEW_CODE, codes(out))

    def test_review_pass_never_lowers_orange(self):
        for text in R3E_H1_EVENTS + ("active gastrointestinal bleeding", "目前活動性腸胃道出血"):
            with self.subTest(text=text):
                out = light_for(text)
                self.assertEqual(out["light_color"], "orange")
                self.assertNotIn(REVIEW_CODE, codes(out))

    def test_review_pass_does_not_turn_a_low_evidence_answer_green(self):
        low = dict(AF_HIGH, six_s_level="Studies", ocebm_level="Level_4")
        out = apply_traffic_light([low], _green_generation(), _case("some spotting last week"))
        self.assertEqual(out["light_color"], "yellow")

    def test_structured_text_from_other_fields_is_read(self):
        case = dict(_case("no relevant history"), tx="transfuse 1 unit PRBC, then start apixaban")
        self.assertEqual(light_for_case(case)["light_color"], "yellow")


def light_for_case(case: dict) -> dict:
    return apply_traffic_light([dict(AF_HIGH)], _green_generation(), case)


# 性質測試的材料：每個字根配上幾種句型。沒被否定 → 不是綠燈；前面加明確否定 → 綠燈。
STEM_WORDS = ("blood", "bloody", "bleeding", "bled", "hemorrhage", "haematoma", "hematuria", "heme", "melena",
              "melanotic", "guaiac", "oozing", "transfusion", "PRBC", "spotting", "bruising", "ecchymosis",
              "petechiae", "epistaxis", "menorrhagia", "血", "出血", "止血", "瘀血", "輸血", "鼻衄",
              "sangrado", "saignement", "Blutung", "출혈")
FRAMES = ("{w}", "{w} noted", "Patient reports {w} yesterday", "{w} ++", "?{w}", "pt c/o {w} x1", "({w})",
          "S: {w}; O: stable", "{w}。", "主訴：{w}")
NEGATIONS = ("No {w}.", "Denies {w}.", "無{w}", "否認{w}", "without {w}")


class PropertyTests(unittest.TestCase):
    def test_any_unnegated_stem_in_any_frame_is_never_green(self):
        for word, frame in itertools.product(STEM_WORDS, FRAMES):
            text = frame.format(w=word)
            with self.subTest(text=text):
                self.assertNotEqual(light_for(text)["light_color"], "green", text)

    def test_negated_stems_are_green(self):
        english = [w for w in STEM_WORDS if w.isascii()]
        chinese = ("出血", "止血", "瘀血", "輸血", "鼻衄", "血便", "黑便")
        for negation, word in itertools.product(NEGATIONS, english + list(chinese)):
            if word.isascii() != negation.startswith(("No", "Denies", "without")):
                continue
            text = negation.format(w=word)
            with self.subTest(text=text):
                self.assertEqual(rules.find_bleeding_word(text), "", text)

    def test_third_pass_only_raises(self):
        # 對任何輸入：硬閘門命中 → 橘燈；否則第三層命中 → 黃燈；兩者都沒有 → 照原本（綠燈）。
        corpus = list(R3E_H1_EVENTS + R3E_H2_ANTICOAG_CONTRA + R3E_M1_NOT_NEGATED + R3E_M2_RISK_WORDING
                      + R3E_M2_DENIALS + OD19_YELLOW + OD19_GREEN)
        for text in corpus:
            with self.subTest(text=text):
                hard = bool(rules.find_unnegated(text, rules.HARD_KEYWORDS))
                review = bool(rules.find_bleeding_word(text))
                expected = "orange" if hard else "yellow" if review else "green"
                self.assertEqual(light_for(text)["light_color"], expected, text)


if __name__ == "__main__":
    unittest.main()
