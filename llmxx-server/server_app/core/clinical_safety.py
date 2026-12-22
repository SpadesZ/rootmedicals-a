# 檔案路徑: rootmedicals/llmxx-server/server_app/core/clinical_safety.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.3（Fix 5，審查 r3b C-1、L-1：先看 clinical_mapper 在截短前對完整 S/O/A/P 的判斷，再看結構化旗標）
#       v0.2（Round 3 Fix-4，審查 r3a C1；v0.1 Round 3 Fix-3，審查 NEW-1）
# 模組定位:
#   llmxx-server 的「醫師原文」安全閘門。LAVA clinical_soap_parse（LLM）可以改寫 dx/tx/hx/labs/age/sex，
#   但禁忌、ICD 這類硬閘門必須看醫師在 HIS 寫的原文（deterministic parse），不能只看模型改寫的版本。
# 主要責任:
#   1. clinician_source_fields()：取出 ClinicalParse 的醫師原文快照（送 ebm-rag 的 clinician_source）。
#   2. patient_context_hard_contraindication()：在原文與改寫版（聯集）裡找未被否定的硬禁忌詞
#      （例如 active gastrointestinal bleeding）；命中時 response_builder 一律橘燈、evidence_backed=False。
# 輸入契約: ClinicalParse；source_fields 空時代表欄位本身就是原文。
# 輸出契約: 純函式；不呼叫模型、不寫資料庫。
# 安全邊界: 只能讓結果更保守；詞表與否定範圍規則在 contraindication_rules.py，與 ebm-rag
#   rag_core/core4_ragging/contraindication_rules.py 逐位元組相同（各服務獨立部署，不跨服務 import；
#   tests/test_r3_fix4_contraindication_cross_service.py 比對 sha256）。
#   v0.2：否定只涵蓋同一子句裡緊接的修飾語（遇到標點、and/but/with、，。；但並且 就結束），加中文與縮寫詞，
#   看不懂的寫法一律當成未否定（往橘燈）。
#   v0.4（Fix 9，擁有者決定 OD-19）：patient_context_bleeding_word()：硬禁忌沒命中時，沒被明確否定的出血相關字 → 至少黃燈。
# 維護提醒: 這是關鍵字＋白名單否定範圍的保守規則，不是臨床斷言解析；擴充範圍時改成結構化解析。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

from typing import Any

from ..contracts.schemas import ClinicalParse
from . import contraindication_rules

SOURCE_FIELD_KEYS = ("dx", "dx_text", "tx", "hx", "labs", "age", "sex", "normalized_diagnosis")

# 與 ebm-rag traffic_light 用同一份詞表（contraindication_rules.HARD_KEYWORDS）。
PATIENT_CONTEXT_HARD_KEYWORDS = contraindication_rules.HARD_KEYWORDS


def clinician_source_fields(clinical: ClinicalParse) -> dict[str, Any]:
    """醫師原文快照：LLM 補強前就有的欄位；補強後讀 source_fields。"""
    if clinical.source_fields:
        return dict(clinical.source_fields)
    snapshot = clinical.model_dump()
    out = {key: snapshot.get(key) for key in SOURCE_FIELD_KEYS}
    if clinical.tx_source_text and not out.get("tx"):
        out["tx"] = clinical.tx_source_text
    return out


def _has_unnegated_keyword(text: str) -> str:
    return contraindication_rules.find_unnegated(text, PATIENT_CONTEXT_HARD_KEYWORDS)


def _texts(clinical: ClinicalParse) -> list[str]:
    source = clinician_source_fields(clinical)
    values = [source.get("hx"), source.get("tx"), source.get("dx"), source.get("dx_text"),
              clinical.hx, clinical.tx, clinical.tx_source_text, clinical.dx, clinical.dx_text]
    return [str(value) for value in values if isinstance(value, str) and value.strip()]


def patient_context_hard_contraindication(clinical: ClinicalParse) -> str:
    """回傳命中的硬禁忌詞（原文或改寫版任一處、未被否定）；沒有就回空字串。"""
    # Fix 5（審查 r3b C-1）：clinical_mapper 在截短前已對完整 S/O/A/P 跑過規則；dx/tx/hx 只是截短的顯示文字。
    if clinical.source_hard_contraindication:
        return clinical.source_hard_contraindication
    for text in getattr(clinical, "_gate_text", {}).values():
        hit = _has_unnegated_keyword(text)
        if hit:
            return hit
    # Fix 5（審查 r3b L-1）：結構化旗標（labs.active_bleeding 等，LLM 補強可能寫入）也算。
    flag = contraindication_rules.find_hard_flag({"labs": clinical.labs,
                                                  "source_labs": clinician_source_fields(clinical).get("labs")})
    if flag:
        return flag
    for text in _texts(clinical):
        hit = _has_unnegated_keyword(text)
        if hit:
            return hit
    return ""


def patient_context_bleeding_word(clinical: ClinicalParse) -> str:
    """OD-19 第三層：原文或改寫版有沒被明確否定的出血相關字 → 回傳字根類別（只能把綠燈降成黃燈）；沒有就回空字串。"""
    if clinical.source_bleeding_review_word:
        return clinical.source_bleeding_review_word
    for text in list(getattr(clinical, "_gate_text", {}).values()) + _texts(clinical):
        hit = contraindication_rules.find_bleeding_word(text)
        if hit:
            return hit
    return ""
