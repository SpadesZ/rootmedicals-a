# 檔案路徑: contraindication_rules.py（ebm-rag rag_core/core4_ragging 與 llmxx-server server_app/core 兩份，內容逐位元組相同）
# 產生時間: 2026-12-12 +08:00
# 版本: v1.0（Round 3 Fix-4，審查 r3a C1）
# 模組定位:
#   病人端「禁忌／出血」硬閘門與 caution 閘門共用的唯一一套規則：詞表（英文、常見縮寫、中文）與否定範圍判斷。
#   ebm-rag 的 traffic_light 與 llmxx-server 的 clinical_safety 都 import 這個檔；兩個服務各自部署、不跨服務
#   import，所以兩份檔案必須逐位元組相同（tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file 會比對 sha256）。
# 主要責任:
#   1. HARD_KEYWORDS / CAUTION_KEYWORDS：病人端詞表。
#   2. find_unnegated(text, keywords)：回傳第一個「沒有被否定」的命中詞；全部都被否定（或沒命中）才回空字串。
# 否定規則（保守，只會讓燈號更嚴格）:
#   - 否定詞只往後涵蓋同一個子句裡、緊接在後的詞：否定詞與命中詞之間只能出現「修飾語白名單」
#     （history of、any、active、gi、明顯、活動性、腸胃道…），出現任何其他字、任何標點（, ; . ， 。 ； 、 …）
#     或連接詞（and、but、with、但、並、且…）就代表範圍結束 → 視為「沒被否定」。
#   - 「無法」「不能排除」「cannot rule out」「r/o」「疑似」「suspected」都不是否定，命中就算數。
#   - 不認得的寫法一律當成沒被否定（fail toward orange / needs review），絕不因此給綠燈。
# 維護提醒:
#   - 這仍是關鍵字規則，不是臨床斷言解析（NegEx/ConText 的保守子集：只有前置否定、白名單範圍）。
#   - 改詞表或規則時兩份一起改（直接複製整個檔案），並在兩個服務的測試表加案例。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import re
import unicodedata

RULES_VERSION = "contraindication-rules/1.0"

# 病人端硬禁忌（命中且未被否定 → 橘燈、evidence_backed=False）。
# 出血類一律算硬禁忌：抗凝／抗血小板情境下「任何未被否定的出血」都需要醫師再看。
HARD_KEYWORDS = frozenset({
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


def normalize_text(value) -> str:
    """NFKC（全形→半形）、去斷字、合併空白、轉小寫。"""
    text = unicodedata.normalize("NFKC", str(value or ""))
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
