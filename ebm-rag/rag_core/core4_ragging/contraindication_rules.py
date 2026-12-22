# 檔案路徑: contraindication_rules.py（ebm-rag rag_core/core4_ragging 與 llmxx-server server_app/core 兩份，內容逐位元組相同）
# 產生時間: 2026-12-12 +08:00
# 版本: v1.5（Fix 10，審查 r3f H-1、H-2、M-1、M-2、SAI 稽核 r6 H-1、L-4）；v1.4（Fix 9，擁有者決定 OD-19；審查 r3e H-1、H-2、M-1、M-2）；v1.3（Fix 7，審查 r3d H-1）；v1.2（Fix 6，審查 r3c H-1）；v1.1（Fix 5，審查 r3b H-2／L-1、SAI 稽核 r2 H-1）；v1.0（Round 3 Fix-4，審查 r3a C1）
# 模組定位:
#   病人端「禁忌／出血」硬閘門與 caution 閘門共用的唯一一套規則：詞表（英文、常見縮寫、中文）與否定範圍判斷。
#   ebm-rag 的 traffic_light 與 llmxx-server 的 clinical_safety 都 import 這個檔；兩個服務各自部署、不跨服務
#   import，所以兩份檔案必須逐位元組相同（tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file 會比對 sha256）。
# 主要責任:
#   1. HARD_KEYWORDS / CAUTION_KEYWORDS：病人端詞表。HARD_KEYWORDS 另帶 stems（字根 regex，v1.1）。
#   2. find_unnegated(text, keywords)：回傳第一個「沒有被否定」的命中詞；全部都被否定（或沒命中）才回空字串。
#   3. find_hard_flag(value)：最多 8 層巢狀的結構化旗標（labs.active_bleeding=true 之類，v1.1，審查 r3b L-1）。
#   4. find_bleeding_word(text)（v1.4，OD-19 第三層）：出血相關字根沒被明確否定 → 回傳字根類別（至少黃燈，只會升燈）。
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
# v1.4 變更（Fix 9；擁有者決定 OD-19「沒被明確否定的出血字至少黃燈」；審查 r3e H-1、H-2、M-1、M-2）:
#   - OD-19 第三層 find_bleeding_word()：BLEEDING_REVIEW_STEMS（blood、bleed／bled、hem-／haem-、heme、melena／melanotic、
#     occult、OB、guaiac／FOBT、ooz*、transfus*、PRBC、spotting、bruis*／ecchymosis／petechiae／purpura、-rrhagia、
#     epistaxis、出血縮寫、中文「血」「衄」「黑便」類、外語 sangr／saign／blut／출혈／피가）。量測與檢驗用語
#     （blood pressure、hemoglobin、hemodynamic、血壓、血糖、凝血、缺血、血小板、血紅素…）不算。
#     否定沿用下面的否定規則，另外：命中詞後面緊接「negative／(-)／陰性／none」也算否定（檢驗陰性），
#     被硬閘門判為「已否定」的片段裡的字根也算否定。呼叫端只能用它把綠燈降成黃燈，不能降橘燈。
#   - 硬閘門新寫法（審查 r3e H-1）：melanotic stools、heme-positive、stool OB (+)、潛血：陽性（允許冒號）、
#     大便黑色、仍未止血、吐咖啡色物、PR blood、wound oozing（膿／漿液除外）、鼻衄；異體字 岀→出、衂→衄。
#   - 抗凝禁忌（審查 r3e H-2）：抗凝詞（anticoagula*、DOAC、NOAC、warfarin、heparin、apixaban…、抗凝（血）（劑）、
#     華法林、肝素）與禁忌詞（contraindicat*、CI、禁忌、禁用、不可使用…）在同一子句（40 字內，逗號、句號、分號為界）
#     不論語序 → 硬禁忌；禁忌詞前緊接否定（not contraindicated、無禁忌）才算否定。
#   - 否定（審查 r3e M-1，只會更嚴）：雙重否定（not without、never without、不是沒有、並非無、不無）不算否定；
#     限時否定（in the last 2 hours、x 2 days、for only 2 days、anymore、過去兩小時、2小時內、已兩天）不算否定。
#   - 否定清單（審查 r3e M-2）：「denies A or B」「否認 A、B 或 C」這種用 or／nor／and／及／或／與／和／、 連起來的出血詞，
#     第一個被否定，後面的也算被否定（只用逗號連的不算；後面的詞若接 since／until 等仍重開範圍）。
#   - 風險用語（審查 r3e M-2）：出血詞後面緊接 risk／precautions／score／風險，或前面是 risk of／HAS-，不進硬閘門，
#     改由第三層給黃燈（HAS-BLED score 1、Low bleeding risk、Bleeding precautions explained、出血風險）。
# v1.5 變更（Fix 10；審查 r3f H-1、H-2、M-1、M-2，SAI 稽核 r6 H-1、L-4；只會讓燈號更嚴）:
#   - 否定清單收緊（SAI r6 H-1、r3f M-2）：清單成員之間只能是連接詞或逗號，不能夾任何其他字（active、rectal、gi、
#     ongoing、severe、today、時間字…夾在中間就是新子句）；逗號只在最後一個連接詞之前延續清單（「A, B, or C」），
#     最後一個連接詞之後的逗號結束清單（「denies A or B, rectal bleeding today」的 rectal bleeding 沒被否定）；
#     「、」在連接詞之後也結束清單；同一清單混用不同連接詞（or 與 and）就在第二種連接詞處結束；
#     清單後面的成員自己以修飾語開頭（active bleeding、活動性出血）也是新子句。
#   - 中文「血液」（r3f H-1）：「血液」只在後面接檢查／科別字（血液檢查、血液科、血液透析、血液培養…）時才排除；
#     「部位＋（中有）血液」進硬閘門（痰中有血液、大便中有血液、嘔吐物中有血液、尿中有血液）；「血中」只在
#     「血中濃度／含量／值」這類寫法排除；「輸（注／了…）＋血／血液／紅血球／血小板／血漿」進第三層（目前輸血中、
#     輸了兩袋血液、輸注紅血球）。
#   - 第三層讀法（r3f H-2、SAI r6 L-4）：所有讀法（原文、去中文字間空白、去中文字間符號、接回斷字、換行當欄位界線）
#     都沒有未否定的出血字才算否定；任何一個讀法有就算有（原文讀法優先回報）。換行（與 ：、/）是欄位界線，結束否定範圍。
#   - 顏色／血塊／縮寫（r3f M-1）：硬閘門加 紅色／鮮紅／暗紅＋大便（兩種語序）、瀝青樣便、red／tar-colored stools、
#     clots per rectum／PR、bladder clots、clot retention、passing clots、BRB（PR）、bld（＝blood）；第三層加
#     紅色／粉紅色尿液、嘔吐物、痰（兩種語序，中英文）、瘀青／瘀斑／瘀點／瘀傷、紫斑。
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

RULES_VERSION = "contraindication-rules/1.5"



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
# v1.4（審查 r3e H-2）：抗凝詞與禁忌詞。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-04。
_ANTICOAG = (r"(?<![a-z])(?:anti[\s-]?coagula[a-z]*|doacs?|noacs?|warfarin|coumadin|heparins?|lmwh|enoxaparin|dalteparin|"
             r"tinzaparin|fondaparinux|apixaban|rivaroxaban|dabigatran|edoxaban|eliquis|xarelto|pradaxa|lixiana|savaysa)"
             r"(?![a-z])|抗凝(?:血)?(?:劑|剂|藥物|药物|藥|药|治療|治疗|療法|疗法)?|華法林|华法林|可邁丁|可迈丁|(?:低分子量?)?肝素")
_CONTRA = (r"(?<![a-z])(?:contra[\s-]?indicat[a-z]*|ci(?=\s+(?:to|for)\s)|ci(?![a-z0-9])(?=\s*(?:$|[.;,:()])))|禁忌|禁用|不可使用|不可用|"
           r"不宜使用|不能使用|不得使用|不應使用|不应使用")
ANTICOAG_CONTRA_LABEL = "anticoagulant+contraindication"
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
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-02（heme-positive、OB (+)）。
    ("occult blood +", _EN + r"(?:occult\s+blood|i?fobt|fit|guaiac|hemoccult|haemoccult|gfobt|heme|"
                       r"(?:stool\s+)?o\.?b\.?(?![a-z0-9]))[\s:=-]*"
                       r"(?:\(\s*\+\s*\)|\+|positive|pos(?![a-z])|陽性|阳性)"),  # v1.4：heme-positive、OB (+)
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
    ("止血失敗", r"(?:無法|难以|難以|未能|不能|無力)止血|止血(?:困難|困难|不易|失敗|失败|無效|无效)|止不住血|血流不止"
              r"|(?:仍|尚|還|还|依然|仍然|一直)?未(?:能)?止(?:住)?血|(?:沒有|没有|沒|没)止住血"),  # v1.4：仍未止血
    ("黑色大便", r"黑色?(?:大便|糞便|粪便|軟便|软便)"),
    ("潛血陽性", r"[潛潜]血(?:反應|反应|檢查|检查|試驗|试验)?[\s:=-]*(?:\(\s*\+\s*\)|\+|陽性|阳性|positive)"),
    ("咖啡色嘔吐物", r"咖啡色(?:的)?(?:液體|液体|嘔吐物|呕吐物|胃液|引流)"),
    ("血崩", r"血崩"),
    # v1.4（審查 r3e H-1）
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-02（每個寫法的術語來源）。
    ("melanotic stool", _EN + r"(?:melanotic|melenic|melaenic)(?:\s+(?:stools?|bms?|bowel\s+movements?|feces|faeces|"
                        r"motions?))?(?![a-z])(?<!melanotic)"),
    ("大便黑色", r"(?:大便|糞便|粪便|解便|排便)(?:的)?(?:顏色|颜色)?(?:呈現|呈现|呈|為|为|是|偏|有點|有点|變成|变成|變|变|"
               r"轉為|转为|轉|转)*\s*[黑黒](?:色|的)?(?![板白名])"),
    ("吐咖啡色", r"[吐嘔呕](?:出)?(?:了)?(?:一些|少量|大量|一次)?咖啡(?:色|渣)|咖啡色(?:的)?(?:液|物|東西|东西|分泌物|胃液|"
               r"嘔吐|呕吐|引流|便)"),
    ("pr blood", r"(?<![a-z0-9])p\.?r\.?\s+(?:bleed[a-z]*|blood|ha?emorrhag[a-z]*)|"
                 r"(?<![a-z])(?:bleed[a-z]*|blood)\s+p\.?r\.?(?![a-z0-9])"),
    ("oozing", _EN + r"ooz(?:e|es|ed|ing|y)(?![a-z])(?!\s+(?:of\s+)?(?:pus|purulent|serous|seropurulent|serosanguineous|clear|"
               r"yellow|lymph|fluid|discharge|bile|csf|urine)(?![a-z]))"),
    ("衄", r"衄"),
    # v1.4（審查 r3e H-2）：抗凝詞與禁忌詞在同一子句、不論語序。否定只認禁忌詞前緊接的否定（見 _ANTICOAG_INNER_NEGATION）。
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-04。
    (ANTICOAG_CONTRA_LABEL, r"(?:" + _ANTICOAG + r")[^.;!?。；！？,\n]{0,40}?(?:" + _CONTRA + r")|(?:" + _CONTRA
                            + r")[^.;!?。；！？,\n]{0,40}?(?:" + _ANTICOAG + r")"),
)

# ---- v1.3 第二輪規則（審查 r3d H-1）：「血＋部位／動作」、外語、OCR 8→b。只會多認出寫法。 ----
# blood 後面接這些字是量測或檢驗用語，不算出血（blood pressure、blood glucose、blood cultures…）。
_BLOOD = (r"(?:[b8]lood|bld)(?!\s*(?:pressure|sugar|glucose|tests?|testing|work|work-?up|cultures?|cx|counts?|draws?|drawn|"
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
         r"tar[\s-]*like|tar[\s-]*colou?red|tar[\s-]*black|(?:bright\s+|dark\s+)?red(?:dish)?|currant[\s-]*jelly)")
# v1.5（審查 r3f H-1）：「血液」後面接這些字才是檢查、科別或量測（血液檢查、血液科、血液透析、血液培養、血液中濃度…）。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-02。
_ZH_BLOOD_TEST = (r"(?:[檢检][查驗验測测]|[檢检]|化[驗验]|培[養养]|常[規规]|生化|報告|报告|樣本|样本|[科學学]|透析|腫瘤|肿瘤|循[環环]|"
                  r"動力|动力|氣體|气体|疾病|成[分份]|製劑|制剂|[淨净]化|過濾|过滤|灌流|分析|指[數数]|[數数]據|[濃浓]度|中[^，。；,.;]{0,6}?"
                  r"(?:[濃浓]度|含量|值|水平))")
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
               r"(?:少量|大量|些許|些许|一些|少許|少许)?[鮮鲜]?(?:[紅红]色?)?血(?![壓压管糖脂清球型氧庫库]|小板|[紅红]素|色素)"
               r"(?!液" + _ZH_BLOOD_TEST + r")"),  # v1.5（r3f H-1）：痰中有血液、大便中有血液
    ("下血", r"(?<![以如之上一])下血(?![壓压管糖脂液清球型氧庫库]|小板|[紅红]素)"),
    ("血痰", r"血痰"),
    ("黑色便", r"[黑黒]色?的?(?:大便|稀便|水便|軟便|软便|便|糞|粪)(?![祕秘利當当宜])"),
    ("鮮血", r"[鮮鲜]血(?![管])"),
    ("鼻血", r"鼻血"),
    # v1.5（審查 r3f M-1）：顏色、血塊、縮寫描述的出血（只會多抓）。
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-04。
    ("大便紅色", r"(?:大便|糞便|粪便|解便|排便|便便)(?:的)?(?:顏色|颜色)?(?:呈現|呈现|呈|為|为|是|偏|有點|有点|變成|变成|變|变|"
                r"轉為|转为|轉|转|帶|带)*\s*(?:[鮮鲜暗醬酱]?[紅红])(?:色)?(?![血])"),
    ("紅色大便", r"[鮮鲜暗醬酱]?[紅红]色?的?(?:大便|稀便|水便|軟便|软便|糞便|粪便|便)(?![祕秘利當当宜])"),
    ("瀝青樣便", r"[瀝沥]青(?:樣|样|狀|状|色)?(?:黑)?的?(?:大便|糞便|粪便|便)"),
    ("clots", _EN + r"(?:(?:large|small|big|blood|multiple|several|some|fresh|dark)\s+)*clots?\s+(?:per\s+(?:rectum|vagina|urethra)|"
              r"p\.?[rv]\.?(?![a-z0-9])|(?:in|from|with)\s+(?:the\s+)?(?:urine|stools?|vomit[a-z]*|sputum|catheter|foley|bladder|"
              r"rectum|nose|drain)(?![a-z]))|bladder\s+clots?(?![a-z])|clot\s+retention|pass(?:ing|ed|es)?\s+(?:(?:large|small|big|blood|"
              r"multiple|several|some|fresh|dark)\s+)*clots?(?![a-z])"),
    ("brb", r"(?<![a-z0-9])b\.?r\.?b\.?(?![a-z0-9])"),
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
    # v1.4（審查 r3e H-1）：中文異體字（輸入法與 OCR 常見）。岀（U+5C80）→ 出、衂（U+8842）→ 衄。
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-03。
    "\u5c80": "出", "\u8842": "衄",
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


# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-03。
# v1.5（審查 r3f H-2）：換行是欄位界線（「過敏史：無\n輸血史：有」）。normalize_text 把換行變成空白，
# 所以另外產生一個「換行當成分號」的讀法；只會多一個讀法，任何讀法有未否定的命中就算有。
_LINE_BREAKS = re.compile(r"[\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029]+")


def _line_view(value) -> str:
    raw = unicodedata.normalize("NFKC", str(value or "")).replace("-\r\n", "").replace("-\n", "")
    if not _LINE_BREAKS.search(raw):
        return ""
    return normalize_text(_LINE_BREAKS.sub(" ; ", raw))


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
# v1.4（審查 r3e M-1）：限時否定（「最近 2 小時沒有」＝之前有）也重開範圍。只會讓燈號更嚴。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-05。
_NUM = r"(?:[0-9]+|a|an|one|two|three|four|five|six|seven|eight|nine|ten|twelve|several|few|couple(?:\s+of)?)"
_ZH_NUM = r"[0-9一二兩两三四五六七八九十幾几半]+"
_UNIT = r"(?:min|mins|minutes?|h|hr|hrs|hours?|d|days?|wk|wks|weeks?|mo|mos|months?|nights?)"
_ZH_UNIT = r"(?:個|个)?\s*(?:小時|小时|鐘頭|钟头|天|日|週|周|星期|禮拜|礼拜|分鐘|分钟|月)"
_SCOPE_REOPENERS = re.compile(
    r"(?<![a-z])(?:until|till|untill|since|except|apart\s+from|anymore|any\s+more)(?![a-z])"
    r"|(?<![a-z])(?:in|for|over|during|within)\s+(?:the\s+)?(?:last|past|previous|recent)(?![a-z])"
    r"|(?<![a-z])(?:for|over|within)\s+(?:only\s+|just\s+)?" + _NUM + r"\s*-?\s*" + _UNIT + r"(?![a-z])"
    r"|(?<![a-z])(?:x|×)\s*[0-9]+\s*-?\s*" + _UNIT + r"(?![a-z])"
    r"|直到|除了|已(?:經|经)?\s*" + _ZH_NUM + r"\s*" + _ZH_UNIT + r"|" + _ZH_NUM + r"\s*" + _ZH_UNIT + r"(?:了|內|内|以來|以来)")
_CLAUSE_END = re.compile(r"[,;.:!?，。；：、！？]")
# 否定詞前面的時間限定（「過去兩小時沒有出血」「2小時內無出血」「For the last 2 hours, no bleeding」）。
_TIME_LIMIT_BEFORE = re.compile(
    r"(?:(?<![a-z])(?:in|for|over|during|within)\s+(?:the\s+)?(?:last|past|previous)\s+(?:" + _NUM + r"\s*-?\s*)?"
    + _UNIT + r"|(?:過去|过去|最近|近|這|这|此|已經|已经|已)\s*" + _ZH_NUM + r"\s*" + _ZH_UNIT
    + r"(?:內|内|以來|以来|來|来)?|" + _ZH_NUM + r"\s*" + _ZH_UNIT + r"\s*(?:內|内|以來|以来))\s*[,，]?\s*(?:pt\s+|patient\s+)?$")
# v1.4（審查 r3e M-1）：否定詞前面緊接另一個否定（not without、不是沒有、並非無、不無）＝雙重否定＝有。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-05。
_DOUBLE_NEGATION_BEFORE = re.compile(
    r"(?:(?<![a-z])(?:not|never|no|isn't|wasn't|aren't|weren't|cannot|can't|is\s+not|was\s+not)"
    r"|不是|並非|并非|並不是|并不是|絕非|绝非|未必|非|不)\s*$")


def _scope_reopened(text: str, span_end: int) -> bool:
    suffix = text[span_end:span_end + 80]
    boundary = _CLAUSE_END.search(suffix)
    if boundary:
        suffix = suffix[:boundary.start()]
    return bool(_SCOPE_REOPENERS.search(suffix))


def _is_negated(text: str, span_start: int, span_end: int | None = None) -> bool:
    window_start = max(0, span_start - 120)
    prefix = text[window_start:span_start]
    for trigger in _NEGATION_TRIGGER.finditer(prefix):
        if _gap_is_scope_filler(prefix[trigger.end():]):
            before = text[max(0, window_start + trigger.start() - 60):window_start + trigger.start()]
            if _DOUBLE_NEGATION_BEFORE.search(before) or _TIME_LIMIT_BEFORE.search(before):
                return False
            return not (span_end is not None and _scope_reopened(text, span_end))
    return False


# v1.4（審查 r3e M-2）：「denies A or B」「否認 A、B 或 C」：用連接詞連起來的出血詞是同一個否定清單。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-01（現行邊界；「and」清單的來源衝突也寫在那裡）、EV-RM-F9-06（Fix 9 版本）。
# 只有逗號（沒有 or／and／及／或／、）的不算清單（「no melena, hematemesis this morning」仍是有）。
_LIST_JOINT = re.compile(r"\s*([,、])?\s*(?:(and/or|or|nor|and|以及|或是|或者|或|及|與|与|和|跟|/)(?![a-z]))?\s*")


def _joint_kind(gap: str) -> str:
    """兩個相鄰命中之間的連接：conj（連接詞）、enum（「、」）、comma（逗號或緊接）、空字串（不是清單）。

    v1.5（SAI r6 H-1、r3f M-2）：連接詞或逗號以外夾了任何字（active、rectal、gi、ongoing、severe、today、時間字…）
    就是新子句，不是清單。
    """
    match = _LIST_JOINT.match(gap)
    if gap[match.end():]:
        return ""
    comma, conjunction = match.group(1), match.group(2)
    if conjunction:
        return "conj:" + _CONJ_FAMILY.get(conjunction, conjunction)
    if comma == "、":
        return "enum"
    if comma == "," or not gap:
        return "comma"  # 只有逗號（或 OCR 視角拿掉了「、」而緊接）：要後面還有連接詞才算清單
    return ""


# 同一種意思的連接詞算同一種（or／nor／或…算一種，and／及／與／和…算一種）；混用兩種就在第二種之前結束清單。
_CONJ_FAMILY = {"or": "or", "nor": "or", "and/or": "or", "/": "or", "或": "or", "或是": "or", "或者": "or",
                "and": "and", "以及": "and", "及": "and", "與": "and", "与": "and", "和": "and", "跟": "and"}
# 清單後面的成員自己以修飾語開頭（active bleeding、活動性出血）＝新子句（有出血），不延伸前面的否定。
_MEMBER_MODIFIER_START = re.compile(
    r"(?:active|actively|ongoing|severe|major|acute|significant|gross|frank|fresh|recurrent|new|rectal|gi|gastrointestinal|"
    r"upper|lower|intracranial|massive|heavy|persistent|continued|current|recent)(?![a-z])"
    r"|活動性|持續|持续|嚴重|严重|大量|急性|新|仍|再次|反覆|反复")


def _list_members(text: str, spans, start_index: int) -> list[int]:
    """從 start_index 開始的否定清單成員（含第一個）。

    v1.5 清單規則（SAI r6 H-1、r3f M-2；只會讓燈號更嚴）：
      - 成員之間只能是連接詞、逗號或「、」（_joint_kind）；
      - 逗號只在最後一個連接詞之前延續清單（「A, B, or C」）；最後一個連接詞之後的逗號結束清單；
      - 「、」在第一個連接詞之後結束清單；沒有連接詞時，只用「、」連的中文列舉算清單，只用逗號連的不算；
      - 同一清單混用不同種連接詞（or 與 and）就在第二種連接詞之前結束；
      - 後面的成員自己以修飾語開頭（active bleeding、活動性出血）就結束清單。
    """
    members = [start_index]
    kinds: list[str] = []
    while members[-1] + 1 < len(spans):
        current, following = spans[members[-1]], spans[members[-1] + 1]
        kind = _joint_kind(text[current[1]:following[0]])
        if not kind:
            break
        conj_families = {item for item in kinds if item.startswith("conj:")}
        if kind.startswith("conj:") and conj_families and kind not in conj_families:
            break  # 混用 or 與 and
        if kind == "enum" and conj_families:
            break  # 連接詞之後的「、」
        if _MEMBER_MODIFIER_START.match(text, following[0]):
            break
        kinds.append(kind)
        members.append(members[-1] + 1)
    last_conj = max((index for index, kind in enumerate(kinds) if kind.startswith("conj:")), default=-1)
    if last_conj >= 0:
        return members[:last_conj + 2]  # 最後一個連接詞之後的逗號不延續清單
    keep = 1
    for kind in kinds:
        if kind != "enum":
            break
        keep += 1
    return members[:keep]


def _negation_flags(text: str, spans) -> list[bool]:
    """每個命中是否被否定：自己前面有否定詞，或屬於一個被否定的出血詞清單（第一個被否定、見 _list_members）。"""
    flags = [_is_negated(text, start, end) for start, end, _keyword in spans]
    index = 0
    while index < len(spans):
        group = _list_members(text, spans, index)
        if len(group) > 1 and flags[group[0]]:
            for member in group[1:]:
                if not _scope_reopened(text, spans[member][1]):
                    flags[member] = True
        index = group[-1] + 1
    return flags


# v1.4（審查 r3e M-2）：風險／評估用語不是已寫出的出血事件，不進硬閘門（由第三層 find_bleeding_word 給黃燈）。
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F9-07。
_RISK_AFTER = re.compile(r"\s*(?:-\s*)?(?:risks?|precautions?|scores?|risk\s+factors?)(?![a-z])|(?:的)?(?:風險|风险|危險性|危险性)")
_RISK_BEFORE = re.compile(
    r"(?:(?<![a-z])(?:risks?|risk\s+factors?)\s+(?:of|for)\s+(?:(?:major|minor|serious|significant|clinically|relevant|gi|"
    r"gastrointestinal|intracranial|recurrent|increased|higher|lower|further|any)\s+)*|(?<![a-z])has[\s-]?)$")
_BLEEDING_LABEL = re.compile(r"bleed|bled|ha?emorrhag|出血|^(?:ich|gib|ugib|lgib|sah|sdh)$")


def _is_risk_wording(text: str, start: int, end: int, keyword: str) -> bool:
    if not _BLEEDING_LABEL.search(keyword):
        return False
    return bool(_RISK_AFTER.match(text, end) or _RISK_BEFORE.search(text[max(0, start - 60):start]))


# 「contraindications to anticoagulation: none」「抗凝血劑禁忌：無」＝否定（禁忌詞清單的結果寫在後面）。
_ANTICOAG_TRAILING_NEGATION = re.compile(
    r"\s*(?:(?:were|was|is|are)\s+)?(?:(?:reviewed|checked|screened|assessed)\s*)?[:=,-]?\s*(?:none|nil|negative|not\s+(?:found|present|"
    r"identified)|無|无|沒有|没有)(?![a-z])")
_ANTICOAG_INNER_NEGATION = re.compile(
    r"(?:(?<![a-z])(?:not|no|never|without)[\s-]+(?:an?\s+|any\s+)?|無|无|沒有|没有|並無|并无)(?:contra|ci(?![a-z])|禁)")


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


def _first_unnegated(text: str, spans, hard: bool = False) -> str:
    if hard:
        # v1.4：風險用語不進硬閘門；抗凝＋禁忌組合裡，禁忌詞前緊接否定（not contraindicated、無禁忌）＝否定。
        spans = [span for span in spans if not _is_risk_wording(text, *span)]
    flags = _negation_flags(text, spans)
    for (start, end, keyword), negated in zip(spans, flags):
        if negated:
            continue
        if keyword == ANTICOAG_CONTRA_LABEL and (_ANTICOAG_INNER_NEGATION.search(text[start:end])
                                                 or _ANTICOAG_TRAILING_NEGATION.match(text, end)):
            continue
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
    hard = bool(getattr(keywords, "fuzzy", False))
    views = [normalized] + _tolerant_views(normalized)
    line = _line_view(text)  # v1.5：換行是欄位界線
    if line and line not in views:
        views.append(line)
    for view in views:
        hit = _first_unnegated(view, _keyword_spans(view, keywords), hard)
        if hit:
            return hit
    if getattr(keywords, "fuzzy", False):
        for view in views:
            hit = _first_unnegated(view, _fuzzy_spans(view), hard)
            if hit:
                return hit
    if getattr(keywords, "extra_stems", ()):
        # v1.3 第二輪：第一輪沒命中才到這裡。
        wider = views + [view for view in _wider_views(normalized) if view not in views]
        for view in wider:
            hit = _first_unnegated(view, _extra_spans(view, keywords), hard)
            if hit:
                return hit
        for view in wider:
            hit = (_first_unnegated(view, _fuzzy_spans(view), hard)
                   or _first_unnegated(view, _joined_fragment_spans(view), hard))
            if hit:
                return hit
    return ""


def has_unnegated(text: str, keywords) -> bool:
    return bool(find_unnegated(text, keywords))


# ---- v1.4 OD-19 第三層：出血相關字根，沒被明確否定 → 至少黃燈（只會升燈） ----
# 證據：docs/commercial-grade/EVIDENCE.md EV-RM-OD19（擁有者決定）、EV-RM-F9-01（字根層的來源與論證）。
# 擁有者決定 OD-19（2026-12-22）：「a bleeding word that is not clearly negated gives at least a yellow light」。
# 這層比硬閘門寬很多（字根，不是詞表）：寧可多黃燈，不讓不認得的出血寫法變綠燈。量測與檢驗用語排除。
_BLOOD_MEASURES = (r"pressures?|sugars?|glucose|tests?|testing|work|work-?up|cultures?|cx|counts?|draws?|drawn|levels?|type|"
                   r"typing|group|gas|gases|bank|panel|chemistry|smear|film|lactate|alcohol|urea|cells?|vessels?|flow|supply|"
                   r"donors?|donation|thinners?|thinning|bp|samples?|specimens?|stream|brain\s+barrier|orange|volume|viscosity")
_HEM_EXCLUDED = (r"atolog|atocrit|oglobin|odynamic|odialy|ofiltrat|ochromat|atopoie|opoie|olys|olyt|angiom|atonc|ato-onc|"
                 r"oncolog|atinic|atoxyl|ocyst|ogenous|ogram|odilut|oconcentrat|ostat(?:ic)?\s+agent|ophilus|ocue")
# 「血」「衄」前面常見的一個字（止血、瘀血、輸血、鼻衄、吐血…）併進命中範圍，讓「無止血」「否認鼻衄」的否定接得上。
_ZH_BLOOD_PREFIX = r"[止瘀輸输鼻齒齿牙吐嘔呕咳咯喀便尿痰糞粪出流滲渗見见帶带鮮鲜溢失潛潜下渗]"
BLEEDING_REVIEW_STEMS = (
    ("blood", _EN + r"[b8]lood(?:y|ied|ier|iest|iness)?(?![a-z])(?!\s*-?\s*(?:" + _BLOOD_MEASURES + r")(?![a-z]))"),
    ("bleed/bled", r"b[\s.\-_]?l[\s.\-_]?e[\s.\-_]?e+[\s.\-_]?d[a-z]*|" + _EN + r"bled(?![a-z])"),
    ("hem-/haem-", _EN + r"(?:non|re|sub|intra|post|peri|pre|retro)?ha?em(?!" + _HEM_EXCLUDED + r")[ao][a-z]*"),
    ("heme", _EN + r"heme(?![a-z])(?![\s/-]*onc)"),
    ("-rrhagia", _EN + r"[a-z]*(?:rrh?agi|rragi)[a-z]*"),
    ("epistaxis", r"epistax[a-z]*"),
    ("melena", _EN + r"(?:melen|melaen|melanotic)[a-z]*"),
    ("occult blood", _EN + r"occult\s+(?:[a-z]+\s+){0,2}(?:loss|bleed[a-z]*|blood|ha?em[a-z]*)"),
    ("guaiac/FOBT", _EN + r"(?:guaiac[a-z]*|[ig]?fobt|hemoccult|haemoccult)(?![a-z])"),
    ("OB", r"(?<![a-z0-9])o\.?b\.?(?![a-z0-9])(?!\s*[/&-]\s*g)"),
    ("oozing", _EN + r"ooz(?:e|es|ed|ing|y)?(?![a-z])"),
    ("transfusion", r"transfus[a-z]*"),
    ("PRBC", _EN + r"(?:prbcs?|packed\s+(?:red\s+)?(?:blood\s+)?cells?)(?![a-z])"),
    ("spotting", _EN + r"spotting(?![a-z])"),
    ("bruising", _EN + r"(?:bruis[a-z]*|ecchymo[a-z]*|petechia[a-z]*|purpura[a-z]*)"),
    ("bleeding abbreviation", r"(?<![a-z0-9])(?:ich|gib|ugib|lgib|sah|sdh|edh|ivh|iph|dah|brbpr|asah)(?![a-z0-9])"),
    # 外語（重音在 normalize_text 已去掉）
    ("sangr-", _EN + r"(?:sangr|sangu|saign|emorr)[a-z]*|(?<![a-z])sang(?![a-z])"),
    ("blut", _EN + r"blut(?!druck|zucker|bild|wert|test|abnahme|gruppe|gas|kultur|fett|spiegel|probe|gef|verd|untersuch|"
             r"hochdruck|bahn)[a-z]*"),
    ("출혈", r"출혈|코피|혈(?!압|당|액\s*검사|관|청|소판|색소|중|전|액형|구|장)|피(?:가|를|도|\s*섞)"),
    # 中文、日文漢字：「血」（排除量測、檢驗、凝血、缺血、充血、貧血、敗血、白血…）、「衄」、黑便類、咖啡色嘔吐物。
    # v1.5（審查 r3f H-1）：「血液」只在後面接檢查／科別字時排除，「血中」只在「血中濃度／含量／值」排除。
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-02。
    ("血", r"(?:" + _ZH_BLOOD_PREFIX + r")?(?<![凝缺充鬱郁採采抽驗验造補补貧贫熱热冷活敗败捐獻献白])血(?![壓压圧糖脂管清球型氧庫库漿浆栓統统緣缘鉀钾鈉钠鈣钙氨"
          r"檢检流]|小板|[紅红]素|[紅红]蛋白|色素)(?!液" + _ZH_BLOOD_TEST + r")(?!中[^，。；,.;]{0,6}?(?:[濃浓]度|含量|值|水平))"),
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-02（輸血走第三層）。
    ("輸血", r"[輸输](?:注|入|了|過|过|完|用)?[^，。；,.;:\s]{0,6}?(?:[紅红]血球|血小板|血[漿浆]|血品|全血|prbcs?|血(?![壓压糖脂管清型氧]))"),
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-04（瘀青、紅色尿液／嘔吐物／痰）。
    ("瘀青", r"[瘀淤](?:青|斑|點|点|傷|伤|痕|紫)|紫斑|紫癜"),
    ("紅色尿液", r"(?:尿液|尿|小便|嘔吐物|呕吐物|吐出物|痰液|痰|引流液|引流)(?:的)?(?:顏色|颜色)?(?:呈現|呈现|呈|為|为|是|偏|有點|有点|"
                r"變成|变成|變|变|帶|带)*\s*(?:[鮮鲜暗粉淡][紅红]|[紅红])(?:色)?(?![血])|(?:[鮮鲜暗粉淡][紅红]|[紅红])色?的?"
                r"(?:尿液|尿|小便|嘔吐物|呕吐物|痰液|痰|引流液)"),
    ("red urine", _EN + r"(?:(?:bright|dark|light)\s+)?(?:red|reddish|pink|pinkish)(?:[\s-]*(?:tinged|colou?red|stained))?\s+"
                  r"(?:urine|vomit[a-z]*|emesis|sputum|drainage|output|discharge|secretions?)(?![a-z])|(?:urine|vomit[a-z]*|emesis|"
                  r"sputum|drainage|output)\s*(?:(?:was|is|were|are|looked|looks|appeared|appears|became|turned|very|:|-)\s*)*"
                  r"(?:(?:bright|dark|light)\s+)?(?:red|reddish|pink|pinkish)(?![a-z])"),
    ("衄", r"(?:" + _ZH_BLOOD_PREFIX + r")?衄"),
    ("黑便", r"[黑黒]色?的?(?:大便|稀便|水便|軟便|软便|便|糞|粪)(?![祕秘利當当宜])|(?:大便|糞便|粪便|解便|排便)(?:的)?"
            r"(?:顏色|颜色)?[^\s,.;:，。；：、]{0,3}?[黑黒]"),
    ("咖啡色嘔吐物", r"[吐嘔呕][^，。；,.;]{0,4}咖啡|咖啡色(?:的)?(?:液|嘔吐|呕吐|物|胃液|引流|便)"),
)
_REVIEW_PATTERNS = tuple((label, re.compile(pattern)) for label, pattern in BLEEDING_REVIEW_STEMS)
# 命中詞後面緊接「陰性」類（檢驗陰性：OB (-)、FOBT negative、潛血陰性、blood: none）＝明確否定。
_TRAILING_NEGATIVE = re.compile(
    r"\s*(?:test|exam|screen|檢查|检查|反應|反应|試驗|试验)?\s*[:=]?\s*(?:negative|neg(?![a-z])|-\s*ve(?![a-z])|\(\s*-\s*\)|"
    r"-(?![a-z0-9>-])|陰性|阴性|none(?![a-z])|nil(?![a-z])|absent(?![a-z])|not\s+(?:seen|detected|found|present|noted|observed))")


def _review_spans(text: str) -> list[tuple[int, int, str]]:
    raw = []
    for label, pattern in _REVIEW_PATTERNS:
        for match in pattern.finditer(text):
            if match.end() > match.start():
                raw.append((match.start(), match.end(), label))
    raw.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    merged: list[tuple[int, int, str]] = []
    for start, end, label in raw:
        if merged and start < merged[-1][1]:
            prev_start, prev_end, prev_label = merged[-1]
            if end > prev_end:
                merged[-1] = (prev_start, end, prev_label)
            continue
        merged.append((start, end, label))
    return merged


def _negated_hard_regions(text: str) -> list[tuple[int, int]]:
    """硬閘門在這段文字裡判為「已否定」的命中範圍（同一套否定規則、出血詞清單）。"""
    regions = []
    for spans in (_extra_spans(text, HARD_KEYWORDS), _fuzzy_spans(text)):
        for (start, end, _keyword), negated in zip(spans, _negation_flags(text, spans)):
            if negated:
                regions.append((start, end))
    return regions


def find_bleeding_word(text) -> str:
    """OD-19 第三層：第一個沒被明確否定的出血相關字根類別；沒有就回空字串。text 會先 normalize_text。

    否定：同一套前置否定規則（含 v1.4 的雙重否定、限時否定、出血詞清單）；命中詞後面緊接「陰性」類；
    或落在硬閘門判為已否定的片段裡（「denies passing blood」「否認吐血」）。呼叫端只能用它把綠燈降成黃燈。
    """
    normalized = normalize_text(text)
    if not normalized:
        return ""
    views = [normalized] + _tolerant_views(normalized)
    views += [view for view in _wider_views(normalized) if view not in views]
    line = _line_view(text)
    if line and line not in views:
        views.append(line)
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-F10-03。
    # v1.5（審查 r3f H-2、SAI r6 L-4）：每個視角是同一段文字的另一種讀法（OCR 空白、符號、斷字接回、換行當欄位界線）。
    # 只有「每一個讀法裡所有出血字都被明確否定」才算否定；任何一個讀法有未否定的出血字就算有（先回報原文讀法的）。
    # 以前是「有一個讀法全被否定就算否定」：OCR 讀法拿掉「、」「/」後，前一欄的「無」會接到下一欄的出血字
    # （「藥物過敏：無、潛血 3+」「胸痛：無/血絲痰」），往綠燈倒。
    for view in views:
        label = _first_unreviewed(view)
        if label:
            return label
    return ""


def _first_unreviewed(view: str) -> str:
    spans = _review_spans(view)
    if not spans:
        return ""
    regions = _negated_hard_regions(view)
    for (start, end, label), negated in zip(spans, _negation_flags(view, spans)):
        if negated or _TRAILING_NEGATIVE.match(view, end):
            continue
        if any(region_start <= start and end <= region_end for region_start, region_end in regions):
            continue
        return label
    return ""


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
