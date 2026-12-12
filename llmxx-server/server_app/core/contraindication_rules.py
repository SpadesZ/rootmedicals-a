# 檔案路徑: contraindication_rules.py（ebm-rag rag_core/core4_ragging 與 llmxx-server server_app/core 兩份，內容逐位元組相同）
# 產生時間: 2026-12-12 +08:00
# 版本: v1.3（Fix 7，審查 r3d H-1）；v1.2（Fix 6，審查 r3c H-1）；v1.1（Fix 5，審查 r3b H-2／L-1、SAI 稽核 r2 H-1）；v1.0（Round 3 Fix-4，審查 r3a C1）
# 模組定位:
#   病人端「禁忌／出血」硬閘門與 caution 閘門共用的唯一一套規則：詞表（英文、常見縮寫、中文）與否定範圍判斷。
#   ebm-rag 的 traffic_light 與 llmxx-server 的 clinical_safety 都 import 這個檔；兩個服務各自部署、不跨服務
#   import，所以兩份檔案必須逐位元組相同（tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file 會比對 sha256）。
# 主要責任:
#   1. HARD_KEYWORDS / CAUTION_KEYWORDS：病人端詞表。HARD_KEYWORDS 另帶 stems（字根 regex，v1.1）。
#   2. find_unnegated(text, keywords)：回傳第一個「沒有被否定」的命中詞；全部都被否定（或沒命中）才回空字串。
#   3. find_hard_flag(value)：任何深度的結構化旗標（labs.active_bleeding=true 之類，v1.1，審查 r3b L-1）。
# v1.1 變更（只會讓燈號更嚴）:
#   - 字根比對：hemorrhag*/haemorrhag*、hematoma/haematoma、bleed*/bled、hemoptysis、hematuria、epistaxis、
#     coffee-ground、tarry、black／maroon／bloody stool、blood in stool、blood per rectum、blood loss、
#     hemothorax 等體腔出血；縮寫 brbpr、asah、iph、edh、ivh、dah；中文 溢血、流血、咳血、咯血、便血、柏油便、
#     柏油樣、咖啡渣、帶血、血尿、血腫、失血、滲血、流鼻血（含簡體 脑溢血、呕血、血肿、带血、渗血）。
#   - 正規化先折疊：去掉 Unicode 格式字元（類別 Cf：soft hyphen、zero-width、word joiner、雙向控制字元）、
#     去掉組合記號，把常見的 Cyrillic／Greek look-alike 字母換成拉丁字母，再做 NFKC 與小寫。
#   - 回歸清單在 tests/fixtures/hard_gate_bleeding_phrases.tsv（每列必須橘燈，只能加不能減）。
# v1.2 變更（審查 r3c H-1；只會讓燈號更嚴，原本命中的寫法全部照舊命中）:
#   - 多一組「容錯視角」：同一段文字另外產生 (1) 去掉中文字之間空白的版本（OCR 把文字框用空格接起來：
#     「腦 出 血」「出　血」）與 (2) 去掉英文斷字「hemor- rhage」的版本；任何一個版本有未否定的命中就算。
#   - 核心醫學字（bleeding、hemorrhage、hematoma、melena、hematemesis、hematochezia、hemoptysis、hematuria、
#     epistaxis、anaphylaxis／anaphylactic…）做容錯比對：先把連續重複字母縮成一個、rn 當成 m，
#     再允許編輯距離 1（插入、刪除、替換或相鄰對調，第一個字母不改），OCR 常見混淆
#     （i／l／1／|、d→i、o／0、e／c）不算距離。所以 hemmorhage、hemorhage、bleding、melana、bIeeding、
#     b1eeding、bleeiing 都會命中。容錯命中一樣走否定規則（「no bleding」仍是否定）。
#   - 新字根：anaphyla*（anaphylactic reaction／shock）、止血失敗（無法止血、止血困難、hemostasis not achieved）、
#     黑色大便／糞便、潛血陽性（潛血(+)、FOBT+、guaiac／hemoccult positive）、咖啡色嘔吐物、血崩。
#   - 否定範圍：命中詞後面同一個子句出現 until／till／since／except／直到／除了，就不算被否定
#     （「no history of GI bleeding until yesterday」＝昨天開始出血）。修飾語白名單拿掉 further、new
#     （「no further bleeding」「no new bleeding」表示之前有出血，往橘燈倒）。
# v1.3 變更（審查 r3d H-1；只會讓燈號更嚴：新規則放在「第二輪」，第一輪＝v1.2 的結果完全不變，第一輪沒命中才看第二輪）:
#   - 「血＋部位／動作」組合規則（EXTRA_STEMS）：vomiting／coughing up／spitting／passing／peeing… blood、
#     blood in／from／per／with／on＋部位（stool、vomit、emesis、sputum、urine、rectum、nose、mouth、NG…）、
#     部位＋with／containing／has／positive for…＋blood、bloody＋部位、blood-tinged／-streaked／-stained、
#     bright red／frank／fresh blood、dark／black／maroon／tarry stool（兩種語序）。blood 後面接 pressure、glucose、
#     test、culture、count、work… 不算（量測與檢驗用語）。
#   - 中文「血」與 吐 嘔 呕 咳 喀 咯 便 尿 痰 糞 相鄰（中間可夾 物／液、中／裡、有／帶／混有…）、下血（排除「以下血液」
#     「下血壓」這類）、血痰、黑色?的?便（含日文 黒）、鮮血、鼻血。
#   - 更寬的 OCR 容錯：中文字之間的符號（- . _ 、 · ・ / ~ * | 等）視角；英文核心字被空白或符號切成 2～3 段時，
#     接起來「完全等於」核心字（含混淆字母與重複字母）才算；混淆字母加 b／8、g／q；8leed*。
#   - 常見外語出血詞：韓文（출혈、토혈、객혈、각혈、혈변、흑색변、하혈、혈뇨、코피、혈종）、日文（下血、黒色便、
#     タール便、アナフィラキシー）、西班牙文（sangrado、hemorragia、rectorragia、hemoptisis、hematoquecia、
#     sangre en las heces、vómitos con sangre、heces negras）、德文（Blutung、blutet、Nasenbluten、Teerstuhl、
#     Blut im Stuhl、Bluterbrechen、Hämatemesis、Hämorrhagie、Hämoptyse、Hämatom）、法文（saignement、hémorragie、
#     hématémèse、hémoptysie、rectorragie、sang dans les selles、selles noires、vomissements de sang）、
#     義大利文與葡萄牙文（sanguinamento、emorragia、sangramento）。外語的否定詞不認得 → 一律往橘燈倒。
#   - 回歸清單 tests/fixtures/hard_gate_bleeding_phrases.tsv 加到 224 列；性質測試在
#     ebm-rag/tests/test_fix7_bleeding_wordings.py。
# 否定規則（保守，只會讓燈號更嚴格）:
#   - 否定詞只往後涵蓋同一個子句裡、緊接在後的詞：否定詞與命中詞之間只能出現「修飾語白名單」
#     （history of、any、active、gi、明顯、活動性、腸胃道…），出現任何其他字、任何標點（, ; . ， 。 ； 、 …）
#     或連接詞（and、but、with、但、並、且…）就代表範圍結束 → 視為「沒被否定」。
#   - 「無法」「不能排除」「cannot rule out」「r/o」「疑似」「suspected」都不是否定，命中就算數。
#   - 不認得的寫法一律當成沒被否定（fail toward orange / needs review），絕不因此給綠燈。
# 已知限制（寫在 SAI INV-M1 與 PROJECT_STATE）:
#   - 這仍是關鍵字規則，不是臨床斷言解析（NegEx/ConText 的保守子集：只有前置否定、白名單範圍）。
#   - 不讀數值（Hb 驟降、血小板 12k、INR 6.5 不會命中）；錯字只認核心字編輯距離 1 以內與 OCR 常見混淆，
#     兩處以上的錯字、第一個字母錯、短字（bleed、ich 這類）的錯字都不認。
#   - 只管已寫出的出血「事件」與過敏性休克（另有字面的 absolute contraindication／絕對禁忌／抗凝禁忌、
#     contraindication to／contraindicated for anticoagulation、fatal interaction 與 HARD_FLAG_KEYS 旗標）；
#     懷孕、機械瓣、腎／肝功能不全、一般藥物過敏、一般藥物交互作用都不檢查（SAI INV-M1「不在範圍」、PROJECT_STATE D21）。
#   - 出血「風險」狀態（消化性潰瘍、血小板低下、凝血異常、近期大手術、控制不良的高血壓、併用抗血小板劑或抗凝劑）
#     不經過硬閘門；其中 CAUTION_KEYWORDS 有的詞（coagulopathy、thrombocytopenia、peptic ulcer…）只在 ebm-rag
#     檢索到的文獻也提到禁忌或出血風險時把綠燈降黃（traffic_light.py 的 caution 閘門），其他的不檢查（PROJECT_STATE D19、D23）。
#   - 外語只認列出的常見出血詞，否定詞只認英文與中文。
# 維護提醒:
#   - 改詞表或規則時兩份一起改（直接複製整個檔案），並在 tests/fixtures/hard_gate_bleeding_phrases.tsv 加列。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import re
import unicodedata

RULES_VERSION = "contraindication-rules/1.3"



class Vocabulary(frozenset):
    """詞表（frozenset，保留 `"bleeding" in HARD_KEYWORDS` 這類用法）＋字根 regex（stems）。"""

    stems: tuple
    fuzzy: bool
    extra_stems: tuple

    def __new__(cls, words, stems=(), fuzzy=False, extra_stems=()):
        vocabulary = super().__new__(cls, words)
        vocabulary.stems = tuple((label, re.compile(pattern)) for label, pattern in stems)
        vocabulary.fuzzy = fuzzy  # v1.2：核心字容錯比對（只有硬禁忌詞表開）
        # v1.3：第二輪規則（只在第一輪沒命中時才看，所以不會改變第一輪的任何結果）。
        vocabulary.extra_stems = tuple((label, re.compile(pattern)) for label, pattern in extra_stems)
        return vocabulary


# v1.1 字根（審查 r3b H-2、SAI r2 H-1）。比對對象是 normalize_text 之後的文字（小寫、已折疊 look-alike）。
# 醫學字根（hemorrhag、hematoma、bleed…）在字中間也算（nonhemorrhagic、cephalhematoma、rebleeding 都往橘燈倒）；
# 一般英文字（bled、tarry、coffee、blood…）前面不能緊接英文字母，避免 enabled、starry 之類的巧合。
_EN = r"(?<![a-z])"
HARD_STEMS = (
    ("hemorrhag*", r"ha?emorrhag[a-z]*"),
    ("hematoma", r"ha?ematomas?"),
    ("bleed*", r"b[\s.\-_]?l[\s.\-_]?e[\s.\-_]?e+[\s.\-_]?d[a-z]*"),  # 也接 bleeeding、b l e e d i n g
    ("subdural", r"subdural"),
    ("bled", _EN + r"bled(?![a-z])"),
    ("hemoptysis", r"ha?emoptys[ie]s"),
    ("hematuria", r"ha?ematuria"),
    ("epistaxis", r"epistaxis"),
    ("hemo-cavity", r"ha?emo?(?:thorax|peritoneum|arthrosis|pericardium|bilia)"),
    ("coffee-ground", _EN + r"coffee[\s-]*grounds?"),
    ("tarry", _EN + r"tarry(?:\s+stools?)?"),
    ("dark stool", _EN + r"(?:black|maroon|bloody)\s+(?:tarry\s+)?stools?"),
    ("blood in stool", _EN + r"blood\s+in\s+(?:the\s+)?(?:stools?|feces|faeces|vomit|urine|sputum)"),
    ("blood per rectum", _EN + r"blood\s+per\s+rectum"),
    ("blood loss", _EN + r"blood\s+loss"),
    ("brbpr", _EN + r"brbpr(?![a-z0-9])"),
    ("asah", _EN + r"asah(?![a-z0-9])"),
    ("iph", r"(?<![a-z0-9])iph(?![a-z0-9])"),
    ("edh", r"(?<![a-z0-9])edh(?![a-z0-9])"),
    ("ivh", r"(?<![a-z0-9])ivh(?![a-z0-9])"),
    ("dah", r"(?<![a-z0-9])dah(?![a-z0-9])"),
    # v1.2（審查 r3c H-1）
    ("anaphyla*", r"anaphyla[a-z]*"),
    ("hemostasis failed", _EN + r"(?:(?:without|no|poor|failed|inadequate|incomplete)\s+ha?emostasis"
                          r"|ha?emostasis\s+(?:was\s+)?(?:not|never|could\s+not\s+be)\s+(?:achieved|obtained|secured)"
                          r"|(?:unable|failed)\s+to\s+(?:achieve|obtain|secure)\s+ha?emostasis)"),
    ("occult blood +", _EN + r"(?:occult\s+blood|fobt|fit|guaiac|hemoccult|haemoccult|gfobt)[\s:-]*"
                       r"(?:\(\s*\+\s*\)|\+|positive|pos(?![a-z]))"),
    # 中文（繁簡）
    ("溢血", r"溢血"),
    ("流血", r"流血"),
    ("咳血", r"[咳咯]血"),
    ("便血", r"便血"),
    ("柏油便", r"柏油(?:樣|样|狀|状)?(?:黑)?便|柏油樣|柏油样"),
    ("咖啡渣", r"咖啡渣"),
    ("帶血", r"[帶带]血"),
    ("血尿", r"血尿"),
    ("血腫", r"血[腫肿]"),
    ("失血", r"失血"),
    ("滲血", r"[滲渗]血"),
    ("流鼻血", r"流鼻血"),
    ("呕血", r"呕血"),
    # v1.2（審查 r3c H-1）
    ("止血失敗", r"(?:無法|难以|難以|未能|不能|無力)止血|止血(?:困難|困难|不易|失敗|失败|無效|无效)|止不住血|血流不止"),
    ("黑色大便", r"黑色?(?:大便|糞便|粪便|軟便|软便)"),
    ("潛血陽性", r"[潛潜]血(?:反應|反应|檢查|检查|試驗|试验)?\s*(?:\(\s*\+\s*\)|\+|陽性|阳性)"),
    ("咖啡色嘔吐物", r"咖啡色(?:的)?(?:液體|液体|嘔吐物|呕吐物|胃液|引流)"),
    ("血崩", r"血崩"),
)

# ---- v1.3 第二輪規則（審查 r3d H-1）：「血＋部位／動作」、外語、OCR 8→b。只會多認出寫法。 ----
# blood 後面接這些字是量測或檢驗用語，不算出血（blood pressure、blood glucose、blood cultures…）。
_BLOOD = (r"[b8]lood(?!\s*(?:pressure|sugar|glucose|tests?|testing|work|work-?up|cultures?|cx|counts?|draws?|drawn|"
          r"levels?|type|typing|group|gas|gases|bank|panel|chemistry|smear|film|lactate|alcohol|urea|cells?|vessels?|"
          r"flow|supply|donor|donation|thinners?|bp|samples?|specimens?)(?![a-z]))")
_QUAL = (r"(?:(?:some|fresh|bright|red|dark|frank|old|clotted|copious|gross|a\s+lot\s+of|lots\s+of|"
         r"(?:small|large|moderate)\s+amounts?\s+of|a\s+little|a\s+bit\s+of|streaks?\s+of|specks?\s+of|clots?\s+of|"
         r"traces?\s+of)\s+)*")
_SITE = (r"(?:stools?|feces|faeces|fecal|faecal|vomit[a-z]*|emesis|vomitus|sputum|phlegm|spit[a-z]*|saliva|"
         r"urine|rectum|rectal|anus|anal|nose|nostrils?|mouth|gums?|bowel[a-z]*|bms?|ng(?:\s+tube|\s+aspirate)?|"
         r"nasogastric(?:\s+tube|\s+aspirate)?|toilet|tissue|diaper|nappy|underwear|pad|catheter|foley|drain|"
         r"wip(?:e|es|ed|ing)|cough[a-z]*|chest\s+tube|airway|ett)")
_STOOL = r"(?:stools?|feces|faeces|bowel\s+movements?|bms?|motions?|poo[a-z]*|poop[a-z]*)"
_DARK = (r"(?:jet[\s-]*black|coal[\s-]*black|black|dark(?!\s*(?:brown|green|yellow|orange))|maroon|bloody|tarry|"
         r"tar[\s-]*like|currant[\s-]*jelly)")
EXTRA_STEMS = (
    ("verb+blood", _EN + r"(?:vomit[a-z]*|cough[a-z]*|spit[a-z]*|spat|pass[a-z]*|pee[a-z]*|urinat[a-z]*|puk[a-z]*|"
                   r"hack[a-z]*|(?:threw|throw[a-z]*|brought|bring[a-z]*)\s+up)\s+(?:up\s+)?(?:out\s+)?" + _QUAL + _BLOOD),
    ("blood+site", _EN + _QUAL + _BLOOD + r"\s+(?:(?:noted|seen|found|present|visible|observed|coming|came|oozing|"
                   r"dripping|mixed|streaked|clots?)\s+)?(?:in|from|per|with|on|out\s+of|through|via|within|into)\s+"
                   r"(?:(?:the|his|her|their|a|an|some|my)\s+)?" + _SITE + r"(?![a-z])"),
    ("site+blood", _EN + _SITE + r"\s+(?:(?:was|is|were|are|has|had|have|showed|shows|show|with|containing|contains|"
                   r"contained|mixed|streaked|tinged|stained|positive|for|of|that|looked|looks|like|full)\s+){1,3}"
                   + _QUAL + _BLOOD),
    ("bloody+site", _EN + r"bloody\s+(?:[a-z]+\s+)?(?:" + _SITE[3:-1] + r"|diarrh[a-z]*|discharge|mucus|secretions?|"
                    r"drainage|output|aspirate|effusion|tap|tears)(?![a-z])"),
    ("site+bloody", _EN + _SITE + r"\s*(?:(?:was|is|were|are|looked|looks|appeared|appears|became|turned|very|:|-)\s*)*"
                    r"bloody"),
    ("blood-tinged", _EN + r"[b8]lood[\s-]*(?:stained|streaked|tinged|stains?|streaks?)"),
    ("bright red blood", _EN + r"(?:bright|frank|fresh)\s+(?:red\s+)?" + _BLOOD),
    ("dark stool", _EN + _DARK + r"\s+(?:(?:tarry|colou?red|looking|loose|sticky|watery|foul|smelling|red)\s+)*" + _STOOL
                   + r"(?![a-z])"),
    ("stool dark", _EN + _STOOL + r"\s*(?:(?:are|is|was|were|have|has|been|look(?:ed|s)?|appear(?:ed|s)?|turned|became|"
                   r"very|now|:|-)\s*)*" + _DARK + r"(?![a-z])"),
    ("menorrhagia", r"(?:meno|metro|menometro)rr?h?agi"),
    ("8leed*", r"8[\s.\-_]?l[\s.\-_]?e[\s.\-_]?e+[\s.\-_]?d[a-z]*"),
    # 中文（繁簡）與日文漢字
    ("site+血", r"[吐嘔呕咳喀咯便尿痰糞粪](?:物|液|嗽)?[中裡里内內]?(?:有|帶|带|夾|夹|見|见|混有|混|含|出)?"
               r"(?:少量|大量|些許|些许|一些|少許|少许)?[鮮鲜]?(?:[紅红]色?)?血(?![壓压管糖脂液清球型氧庫库]|小板|[紅红]素|色素)"),
    ("下血", r"(?<![以如之上一])下血(?![壓压管糖脂液清球型氧庫库]|小板|[紅红]素)"),
    ("血痰", r"血痰"),
    ("黑色便", r"[黑黒]色?的?(?:大便|稀便|水便|軟便|软便|便|糞|粪)(?![祕秘利當当宜])"),
    ("鮮血", r"[鮮鲜]血(?![管])"),
    ("鼻血", r"鼻血"),
    # 日文
    ("タール便", r"タール(?:様|状)?便"),
    ("アナフィラキシー", r"アナフィラキシ"),
    # 韓文
    ("출혈", r"출혈|토혈|객혈|각혈|혈변|흑색\s*변|하혈|혈뇨|코피|혈종|피를\s*토|피\s*섞인|아나필락시스"),
    # 西班牙文、義大利文、葡萄牙文、法文、德文（重音在 normalize_text 已去掉；ä→a）
    ("hemorragia", r"(?:h|(?<![a-z]))(?:a|ae|e)morr?h?agi"),
    ("sangrado", _EN + r"(?:sangr(?:ado|ados|ando|ante|antes|amento|a|o)|sanguinament[oi])(?![a-z])"),
    ("sangre en", _EN + r"sangre\s+(?:en|por)\s+(?:(?:las?|los?|el)\s+)?(?:heces|orina|vomitos?|esputo|recto|nariz|boca|"
                  r"deposiciones|evacuaciones|materia\s+fecal)"),
    ("vomitos con sangre", _EN + r"(?:vomitos?|esputo|heces|orina|deposiciones|evacuaciones)\s+(?:con|de)\s+sangre"),
    ("heces negras", _EN + r"(?:heces|deposiciones|evacuaciones)\s+(?:negras|alquitranadas|sanguinolentas|con\s+sangre)"),
    ("rectorragia", r"rectorragi"),
    ("hematoquecia", r"h(?:a|ae|e)mato(?:quec|chez)"),
    ("hemoptisis", r"h(?:a|ae|e)mopt[iy]s"),
    ("hematemese", r"h(?:a|ae|e)matemes"),
    ("hamatom", _EN + r"h(?:a|ae)matom"),
    ("saignement", _EN + r"saign(?:ement|ements|e|ent|ait|er|ant|ants)(?![a-z])"),
    ("sang dans", _EN + r"sang\s+dans\s+(?:(?:les?|la)\s+)?(?:selles|urines?|crachats?|vomissements?|nez)"),
    ("vomissements de sang", _EN + r"(?:vomissements?|crachats?|selles|urines?)\s+(?:(?:de|avec|du|contenant)\s+)+sang"
                             r"(?![a-z])"),
    ("selles noires", _EN + r"(?:selles|crachats?|urines?|vomissements?)\s+(?:noires|sanglant[a-z]*|goudronneuses)"),
    ("blutung", r"blutung|blutet|blutend|bluten(?![a-z])|bluterbrechen|bluthusten|teerstuhl"),
    ("blut im stuhl", _EN + r"blut\s+im\s+(?:stuhl|urin|sputum|erbrochenen|auswurf)"),
    ("blutiger stuhl", _EN + r"blutig[a-z]*\s+(?:stuhl[a-z]*|urin|sputum|erbrochen[a-z]*|auswurf|durchfall|diarrho[a-z]*)"),
    ("schwarzer stuhl", _EN + r"schwarz[a-z]*\s+stuhl"),
)

# 病人端硬禁忌（命中且未被否定 → 橘燈、evidence_backed=False）。
# 出血類一律算硬禁忌：抗凝／抗血小板情境下「任何未被否定的出血」都需要醫師再看。
HARD_KEYWORDS = Vocabulary({
    # English
    "active bleeding",
    "active gastrointestinal bleeding",
    "active gi bleeding",
    "major bleeding",
    "severe bleeding",
    "bleeding",
    "bleed",
    "hemorrhage",
    "haemorrhage",
    "intracranial hemorrhage",
    "intracranial haemorrhage",
    "subarachnoid hemorrhage",
    "subarachnoid haemorrhage",
    "subdural hematoma",
    "subdural haematoma",
    "hemorrhagic stroke",
    "haemorrhagic stroke",
    "melena",
    "melaena",
    "hematemesis",
    "haematemesis",
    "hematochezia",
    "haematochezia",
    "absolute contraindication",
    "contraindication to anticoagulation",
    "contraindicated for anticoagulation",
    "fatal interaction",
    "anaphylaxis",
    # 常見縮寫（只在前後都不是英數字時才算，避免 "which" 命中 ich）
    "ugib",
    "lgib",
    "gib",
    "ich",
    "sah",
    "sdh",
    # 中文
    "出血",
    "活動性出血",
    "腸胃道出血",
    "胃腸道出血",
    "消化道出血",
    "上消化道出血",
    "下消化道出血",
    "顱內出血",
    "腦出血",
    "蜘蛛網膜下腔出血",
    "硬腦膜下出血",
    "出血性中風",
    "大出血",
    "黑便",
    "解黑便",
    "吐血",
    "嘔血",
    "血便",
    "絕對禁忌",
    "抗凝禁忌",
    "過敏性休克",
}, HARD_STEMS, fuzzy=True, extra_stems=EXTRA_STEMS)

# 結構化旗標（任何深度，值為真就算硬禁忌；審查 r3b L-1：labs.active_bleeding=true 以前沒人看）。
HARD_FLAG_KEYS = frozenset({
    "active_bleeding",
    "absolute_contraindication",
    "contraindication_present",
    "has_absolute_contraindication",
    "has_contraindication",
})

# 病人端 caution（比硬禁忌寬；ebm-rag 在文獻也提到禁忌／出血風險時把綠燈降黃）。
CAUTION_KEYWORDS = frozenset({
    "bleeding",
    "hemorrhage",
    "haemorrhage",
    "contraindication",
    "contraindicated",
    "coagulopathy",
    "thrombocytopenia",
    "peptic ulcer",
    "anticoagulant intolerance",
    "出血",
    "禁忌",
    "凝血異常",
    "凝血功能異常",
    "血小板低下",
    "血小板減少",
    "消化性潰瘍",
    "胃潰瘍",
})

# 前置否定詞。刻意不含：「無法」（無法排除＝可能有）、「未」單字（未控制的出血）、「不」單字（不明出血）、
# 「排除」（需排除＝疑似）、"r/o"、"rule out"、"non"。
_NEGATION_TRIGGER = re.compile(
    r"(?:(?<![a-z0-9])(?:no|not|without|denies|denied|deny|absent|never|negative\s+for|free\s+of)(?![a-z0-9])"
    r"|沒有|否認|未見|未有|未發現|未曾|從未|並無|無(?!法))"
)

# 否定詞與命中詞之間允許出現的修飾語（英文以詞為單位）。
_EN_SCOPE_FILLERS = frozenset({
    "a", "an", "any", "the", "of", "history", "hx", "sign", "signs", "symptom", "symptoms", "evidence",
    "episode", "episodes", "recent", "recently", "prior", "previous", "past", "known", "current", "currently",
    # v1.2：拿掉 further、new（「no further／new bleeding」表示之前有出血，審查 r3c H-1）。
    "obvious", "significant", "clinically", "clinical", "overt", "active", "actively", "acute",
    "major", "minor", "severe", "serious", "gi", "gastrointestinal", "upper", "lower", "intracranial", "gastric",
    "rectal", "ongoing", "documented", "reported", "visible", "frank",
})

# 否定詞與命中詞之間允許出現的修飾語（中文以詞為單位，貪婪由長到短吃掉）。
_ZH_SCOPE_FILLERS = tuple(sorted({
    "明顯", "任何", "活動性", "活動", "近期", "最近", "過去", "曾經", "曾", "急性", "嚴重", "大量",
    "腸胃道", "胃腸道", "消化道", "上消化道", "下消化道", "顱內", "腦部", "腦", "的", "相關", "病史",
}, key=len, reverse=True))

_MAX_SCOPE_TOKENS = 6
_ASCII_ABBREVIATION = re.compile(r"^[a-z]{2,4}$")


# Cyrillic／Greek 字母裡長得跟拉丁字母一樣的（look-alike），比對前換成拉丁字母（v1.1，審查 r3b H-2）。
_LOOKALIKES = str.maketrans({
    "А": "A", "а": "a", "В": "B", "Е": "E", "е": "e", "Ё": "E", "ё": "e", "К": "K", "к": "k", "М": "M",
    "Н": "H", "О": "O", "о": "o", "Р": "P", "р": "p", "С": "C", "с": "c", "Т": "T", "У": "Y", "у": "y",
    "Х": "X", "х": "x", "Ѕ": "S", "ѕ": "s", "І": "I", "і": "i", "Ї": "I", "ї": "i", "Ј": "J", "ј": "j",
    "Һ": "H", "һ": "h", "Ԁ": "D", "ԁ": "d", "Ԛ": "Q", "ԛ": "q", "Ԝ": "W", "ԝ": "w", "ӏ": "l", "Ӏ": "I",
    "Α": "A", "α": "a", "Β": "B", "Ε": "E", "ε": "e", "Ζ": "Z", "Η": "H", "Ι": "I", "ι": "i", "Κ": "K",
    "κ": "k", "Μ": "M", "Ν": "N", "ν": "v", "Ο": "O", "ο": "o", "Ρ": "P", "ρ": "p", "Τ": "T", "Υ": "Y",
    "υ": "u", "Χ": "X", "χ": "x", "ı": "i", "ɑ": "a", "ɡ": "g", "ɩ": "i", "ʟ": "l",
    # 呼叫端可能先轉小寫：大寫 look-alike 的小寫形也要換（М→м、Н→н、Т→т、В→в、Η→η、Μ→μ、Τ→τ、Β→β、Ζ→ζ）。
    "м": "m", "н": "h", "т": "t", "в": "b", "η": "h", "μ": "m", "τ": "t", "β": "b", "ζ": "z",
})


def _fold(text: str) -> str:
    """去掉格式字元（Cf）與組合記號（Mn），look-alike 換成拉丁字母。只會讓比對更容易命中。"""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(char for char in text if unicodedata.category(char) not in {"Cf", "Mn"})
    return unicodedata.normalize("NFC", text).translate(_LOOKALIKES)


def normalize_text(value) -> str:
    """折疊格式字元與 look-alike、NFKC（全形→半形）、去斷字、合併空白、轉小寫。"""
    text = unicodedata.normalize("NFKC", _fold(unicodedata.normalize("NFKC", str(value or ""))))
    text = text.replace("-\n", "").replace("\n", " ")
    return " ".join(text.split()).lower()


def _keyword_pattern(keyword: str) -> re.Pattern:
    escaped = re.escape(keyword)
    if _ASCII_ABBREVIATION.match(keyword):
        return re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])")
    return re.compile(escaped)


_PATTERN_CACHE: dict[str, re.Pattern] = {}


def _pattern(keyword: str) -> re.Pattern:
    pattern = _PATTERN_CACHE.get(keyword)
    if pattern is None:
        pattern = _PATTERN_CACHE[keyword] = _keyword_pattern(keyword)
    return pattern


def _keyword_spans(text: str, keywords) -> list[tuple[int, int, str]]:
    """所有命中位置；互相重疊的命中合併成一段（"無活動性出血" 的 出血 與 活動性出血 算同一段）。"""
    raw: list[tuple[int, int, str]] = []
    for keyword in keywords:
        for match in _pattern(keyword).finditer(text):
            raw.append((match.start(), match.end(), keyword))
    for label, pattern in getattr(keywords, "stems", ()):
        for match in pattern.finditer(text):
            raw.append((match.start(), match.end(), label))
    raw.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    merged: list[tuple[int, int, str]] = []
    for start, end, keyword in raw:
        if merged and start < merged[-1][1]:
            prev_start, prev_end, prev_keyword = merged[-1]
            if end > prev_end:
                merged[-1] = (prev_start, end, prev_keyword)
            continue
        merged.append((start, end, keyword))
    return merged


def _gap_is_scope_filler(gap: str) -> bool:
    """否定詞結尾到命中詞開頭之間的字串，是否只由修飾語白名單（與空白）組成。"""
    tokens = 0
    position = 0
    length = len(gap)
    while position < length:
        char = gap[position]
        if char == " ":
            position += 1
            continue
        if "a" <= char <= "z":
            end = position
            while end < length and ("a" <= gap[end] <= "z"):
                end += 1
            word = gap[position:end]
            if word not in _EN_SCOPE_FILLERS:
                return False
            tokens += 1
            position = end
            continue
        for filler in _ZH_SCOPE_FILLERS:
            if gap.startswith(filler, position):
                tokens += 1
                position += len(filler)
                break
        else:
            # 標點、數字、其他字 → 子句或範圍結束。
            return False
        if tokens > _MAX_SCOPE_TOKENS:
            return False
    return tokens <= _MAX_SCOPE_TOKENS


# v1.2：命中詞後面、同一個子句裡出現這些字，代表前面的否定只到某個時間點為止（until yesterday、
# since 2 hrs ago）或有例外（except）→ 否定不成立。只會讓燈號更嚴。
_SCOPE_REOPENERS = re.compile(r"(?<![a-z])(?:until|till|untill|since|except|apart\s+from)(?![a-z])|直到|除了")
_CLAUSE_END = re.compile(r"[,;.:!?，。；：、！？]")


def _scope_reopened(text: str, span_end: int) -> bool:
    suffix = text[span_end:span_end + 80]
    boundary = _CLAUSE_END.search(suffix)
    if boundary:
        suffix = suffix[:boundary.start()]
    return bool(_SCOPE_REOPENERS.search(suffix))


def _is_negated(text: str, span_start: int, span_end: int | None = None) -> bool:
    prefix = text[max(0, span_start - 120):span_start]
    for trigger in _NEGATION_TRIGGER.finditer(prefix):
        if _gap_is_scope_filler(prefix[trigger.end():]):
            return not (span_end is not None and _scope_reopened(text, span_end))
    return False


# ---- v1.2 容錯比對（審查 r3c H-1）：只會多認出寫法，不會少認 ----

_CJK = "\u2e80-\u2fdf\u3005-\u3007\u3021-\u3029\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
# 中文字之間的空白（OCR 把多個文字框用空格接起來；全形空白在 normalize_text 已變成半形）。
_CJK_INNER_SPACE = re.compile(rf"(?<=[{_CJK}])\s+(?=[{_CJK}])")
# 英文斷字：「hemor- rhage」「blee- ding」。
_SPLIT_HYPHEN = re.compile(r"(?<=[a-z])-\s+(?=[a-z])")


def _tolerant_views(normalized: str) -> list[str]:
    """同一段文字的其他寫法（去掉中文字間空白、接回英文斷字）；跟原文不同的才回傳。"""
    views = []
    joined = _SPLIT_HYPHEN.sub("", _CJK_INNER_SPACE.sub("", normalized))
    if joined != normalized:
        views.append(joined)
    return views


# 容錯比對的核心字（出血／過敏性休克的醫學名詞）。短字（bleed、bled、ich…）不做容錯，避免誤認一般英文字。
FUZZY_TARGETS = (
    "bleeding", "bleedings", "rebleeding", "hemorrhage", "hemorrhages", "hemorrhagic", "hemorrhaged",
    "haemorrhage", "haemorrhages", "haemorrhagic", "hematoma", "hematomas", "haematoma", "haematomas",
    "hematemesis", "haematemesis", "hematochezia", "haematochezia", "melena", "melaena", "hemoptysis",
    "haemoptysis", "hematuria", "haematuria", "epistaxis", "anaphylaxis", "anaphylactic",
)
# 真的英文／醫學字，和某個核心字只差一個字母，但不是出血（避免誤報；這些字在 v1.1 本來就不會命中）。
FUZZY_EXCLUDED_WORDS = frozenset({
    "binding", "bindings", "rebinding", "blending", "breeding", "bleeping", "blading", "bedding", "beddings",
    "bidding", "biding", "hepatoma", "hepatomas",
})
# OCR 與手寫常見的字形混淆：同一組的字母互換不算錯（只用在容錯比對）。
_CONFUSABLE_PAIRS = frozenset({
    frozenset(pair) for pair in (
        ("i", "l"), ("i", "1"), ("l", "1"), ("i", "|"), ("l", "|"), ("i", "!"), ("l", "!"),
        ("d", "i"), ("o", "0"), ("e", "c"), ("s", "5"), ("b", "6"), ("g", "9"),
        ("b", "8"), ("g", "q"),  # v1.3（審查 r3d H-1：「8leeding」）
    )
})
_FUZZY_TOKEN = re.compile(r"[a-z0-9|!]+")
_REPEATS = re.compile(r"(.)\1+")


def _collapse(word: str) -> str:
    return _REPEATS.sub(r"\1", word.replace("rn", "m"))


def _same(a: str, b: str) -> bool:
    return a == b or frozenset((a, b)) in _CONFUSABLE_PAIRS


def _within_one_edit(word: str, target: str) -> bool:
    """Damerau 編輯距離 <= 1（混淆字母不算距離），而且第一個字母相同或混淆。"""
    if not word or not target or not _same(word[0], target[0]):
        return False
    if abs(len(word) - len(target)) > 1:
        return False
    rows = len(word) + 1
    cols = len(target) + 1
    previous_previous = None
    previous = list(range(cols))
    for i in range(1, rows):
        current = [i] + [0] * (cols - 1)
        for j in range(1, cols):
            cost = 0 if _same(word[i - 1], target[j - 1]) else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if (previous_previous is not None and i > 1 and j > 1
                    and _same(word[i - 1], target[j - 2]) and _same(word[i - 2], target[j - 1])):
                current[j] = min(current[j], previous_previous[j - 2] + 1)
        previous_previous, previous = previous, current
    return previous[-1] <= 1


# 每個核心字比兩種形：原樣與「重複字母縮成一個、rn 當 m」。token 也比兩種形，同形相比（原樣對原樣、縮寫對縮寫）。
_TARGET_FORMS = tuple((target, target, _collapse(target)) for target in FUZZY_TARGETS)


def fuzzy_target(token: str) -> str:
    """token（小寫）像某個核心字的錯字或 OCR 誤讀 → 回傳那個核心字；不像就回空字串。"""
    if len(token) < 5 or token in FUZZY_EXCLUDED_WORDS or not any("a" <= char <= "z" for char in token):
        return ""
    raw_forms = {token, token.replace("rn", "m")}
    collapsed_forms = {_collapse(token), _REPEATS.sub(r"\1", token)}
    for target, raw_target, collapsed_target in _TARGET_FORMS:
        if len(collapsed_target) < 6:
            continue
        if any(_within_one_edit(form, raw_target) for form in raw_forms):
            return target
        if any(_within_one_edit(form, collapsed_target) for form in collapsed_forms):
            return target
    return ""


def _fuzzy_spans(text: str) -> list[tuple[int, int, str]]:
    spans = []
    for match in _FUZZY_TOKEN.finditer(text):
        target = fuzzy_target(match.group(0))
        if target:
            spans.append((match.start(), match.end(), target + "~"))
    return spans


# ---- v1.3 更寬的 OCR 容錯（審查 r3d H-1）----
# 中文字之間的 OCR 雜訊符號（「腦出-血」「出.血」「出、血」）。不含 ，。；：（子句標點），避免把兩個子句接成一個詞。
_CJK_INNER_SYMBOLS = re.compile(rf"(?<=[{_CJK}])[\s\-_.·・、/\\|~*'`^\"‧•]+(?=[{_CJK}])")
# 英文字被空白或符號切開（「hemor rhage」「blee ding」）：相鄰的 2～3 段。
_FRAGMENT_SEPARATOR = re.compile(r"^[\s.\-_]{1,2}$")


def _wider_views(normalized: str) -> list[str]:
    views = []
    joined = _SPLIT_HYPHEN.sub("", _CJK_INNER_SYMBOLS.sub("", normalized))
    if joined != normalized:
        views.append(joined)
    return views


def _same_letters(word: str, target: str) -> bool:
    return len(word) == len(target) and all(_same(a, b) for a, b in zip(word, target))


def _exact_target(word: str) -> str:
    """接起來的片段「完全等於」某個核心字（混淆字母、重複字母、rn→m 不算差）→ 回傳核心字。"""
    if len(word) < 6:
        return ""
    forms = {word, word.replace("rn", "m"), _collapse(word), _REPEATS.sub(r"\1", word)}
    for target, raw_target, collapsed_target in _TARGET_FORMS:
        if any(_same_letters(form, raw_target) or _same_letters(form, collapsed_target) for form in forms):
            return target
    return ""


def _joined_fragment_spans(text: str) -> list[tuple[int, int, str]]:
    tokens = list(_FUZZY_TOKEN.finditer(text))
    spans = []
    for index in range(len(tokens)):
        for size in (2, 3):
            group = tokens[index:index + size]
            if len(group) < size:
                break
            if not all(_FRAGMENT_SEPARATOR.match(text[a.end():b.start()]) for a, b in zip(group, group[1:])):
                break
            target = _exact_target("".join(match.group(0) for match in group))
            if target:
                spans.append((group[0].start(), group[-1].end(), target + "~joined"))
                break
    return spans


def _extra_spans(text: str, keywords) -> list[tuple[int, int, str]]:
    raw = list(_keyword_spans(text, keywords))
    for label, pattern in getattr(keywords, "extra_stems", ()):
        for match in pattern.finditer(text):
            raw.append((match.start(), match.end(), label))
    raw.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    merged: list[tuple[int, int, str]] = []
    for start, end, keyword in raw:
        if merged and start < merged[-1][1]:
            prev_start, prev_end, prev_keyword = merged[-1]
            if end > prev_end:
                merged[-1] = (prev_start, end, prev_keyword)
            continue
        merged.append((start, end, keyword))
    return merged


def _first_unnegated(text: str, spans) -> str:
    for start, end, keyword in spans:
        if not _is_negated(text, start, end):
            return keyword
    return ""


def find_unnegated(text: str, keywords) -> str:
    """回傳第一個沒有被否定的命中詞（依出現位置）；沒有就回空字串。text 會先 normalize_text。

    v1.2：原文找不到時，再看容錯視角（中文字間空白、英文斷字），HARD_KEYWORDS 另做核心字容錯比對。
    v1.3：前面都沒命中時，第二輪看 extra_stems（血＋部位／動作、外語、8leed）、中文字間 OCR 符號視角與
    被切開的英文核心字。每一步只會多認出命中，原本命中的寫法結果不變。
    """
    normalized = normalize_text(text)
    if not normalized:
        return ""
    views = [normalized] + _tolerant_views(normalized)
    for view in views:
        hit = _first_unnegated(view, _keyword_spans(view, keywords))
        if hit:
            return hit
    if getattr(keywords, "fuzzy", False):
        for view in views:
            hit = _first_unnegated(view, _fuzzy_spans(view))
            if hit:
                return hit
    if getattr(keywords, "extra_stems", ()):
        # v1.3 第二輪：第一輪（v1.2）沒命中才到這裡，所以 v1.2 的任何結果都不會改變。
        wider = views + [view for view in _wider_views(normalized) if view not in views]
        for view in wider:
            hit = _first_unnegated(view, _extra_spans(view, keywords))
            if hit:
                return hit
        for view in wider:
            hit = (_first_unnegated(view, _fuzzy_spans(view))
                   or _first_unnegated(view, _joined_fragment_spans(view)))
            if hit:
                return hit
    return ""


def has_unnegated(text: str, keywords) -> bool:
    return bool(find_unnegated(text, keywords))


def _truthy(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "on", "y", "是"}
    if isinstance(value, (int, float)):
        return value != 0
    return False


def find_hard_flag(value, _depth: int = 0) -> str:
    """任何深度（最多 8 層）的 HARD_FLAG_KEYS 旗標為真 → 回傳旗標名稱；沒有就回空字串。"""
    if _depth > 8:
        return ""
    if isinstance(value, dict):
        for key, item in value.items():
            name = str(key).strip().lower()
            if name in HARD_FLAG_KEYS and _truthy(item):
                return name
        for item in value.values():
            hit = find_hard_flag(item, _depth + 1)
            if hit:
                return hit
    elif isinstance(value, (list, tuple)):
        for item in value:
            hit = find_hard_flag(item, _depth + 1)
            if hit:
                return hit
    return ""
