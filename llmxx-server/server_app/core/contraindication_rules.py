# 檔案路徑: contraindication_rules.py（ebm-rag rag_core/core4_ragging 與 llmxx-server server_app/core 兩份，內容逐位元組相同）
# 產生時間: 2026-12-12 +08:00
# 版本: v1.1（Fix 5，審查 r3b H-2／L-1、SAI 稽核 r2 H-1）；v1.0（Round 3 Fix-4，審查 r3a C1）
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
# 否定規則（保守，只會讓燈號更嚴格）:
#   - 否定詞只往後涵蓋同一個子句裡、緊接在後的詞：否定詞與命中詞之間只能出現「修飾語白名單」
#     （history of、any、active、gi、明顯、活動性、腸胃道…），出現任何其他字、任何標點（, ; . ， 。 ； 、 …）
#     或連接詞（and、but、with、但、並、且…）就代表範圍結束 → 視為「沒被否定」。
#   - 「無法」「不能排除」「cannot rule out」「r/o」「疑似」「suspected」都不是否定，命中就算數。
#   - 不認得的寫法一律當成沒被否定（fail toward orange / needs review），絕不因此給綠燈。
# 已知限制（寫在 SAI INV-M1 與 PROJECT_STATE）:
#   - 這仍是關鍵字規則，不是臨床斷言解析（NegEx/ConText 的保守子集：只有前置否定、白名單範圍）。
#   - 不讀數值（Hb 驟降、血小板 12k、INR 6.5 不會命中）；錯字只認 bleed 的重複 e 與逐字拆開，其他錯字不認。
# 維護提醒:
#   - 改詞表或規則時兩份一起改（直接複製整個檔案），並在 tests/fixtures/hard_gate_bleeding_phrases.tsv 加列。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import re
import unicodedata

RULES_VERSION = "contraindication-rules/1.1"



class Vocabulary(frozenset):
    """詞表（frozenset，保留 `"bleeding" in HARD_KEYWORDS` 這類用法）＋字根 regex（stems）。"""

    stems: tuple

    def __new__(cls, words, stems=()):
        vocabulary = super().__new__(cls, words)
        vocabulary.stems = tuple((label, re.compile(pattern)) for label, pattern in stems)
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
}, HARD_STEMS)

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
    "obvious", "significant", "clinically", "clinical", "overt", "further", "new", "active", "actively", "acute",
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


def _is_negated(text: str, span_start: int) -> bool:
    prefix = text[max(0, span_start - 120):span_start]
    for trigger in _NEGATION_TRIGGER.finditer(prefix):
        if _gap_is_scope_filler(prefix[trigger.end():]):
            return True
    return False


def find_unnegated(text: str, keywords) -> str:
    """回傳第一個沒有被否定的命中詞（依出現位置）；沒有就回空字串。text 會先 normalize_text。"""
    normalized = normalize_text(text)
    if not normalized:
        return ""
    for start, _end, keyword in _keyword_spans(normalized, keywords):
        if not _is_negated(normalized, start):
            return keyword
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
