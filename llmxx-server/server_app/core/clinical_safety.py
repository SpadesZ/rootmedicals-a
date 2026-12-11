# 檔案路徑: rootmedicals/llmxx-server/server_app/core/clinical_safety.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1（Round 3 Fix-3，審查 NEW-1）
# 模組定位:
#   llmxx-server 的「醫師原文」安全閘門。LAVA clinical_soap_parse（LLM）可以改寫 dx/tx/hx/labs/age/sex，
#   但禁忌、ICD 這類硬閘門必須看醫師在 HIS 寫的原文（deterministic parse），不能只看模型改寫的版本。
# 主要責任:
#   1. clinician_source_fields()：取出 ClinicalParse 的醫師原文快照（送 ebm-rag 的 clinician_source）。
#   2. patient_context_hard_contraindication()：在原文與改寫版（聯集）裡找未被否定的硬禁忌詞
#      （例如 active gastrointestinal bleeding）；命中時 response_builder 一律橘燈、evidence_backed=False。
# 輸入契約: ClinicalParse；source_fields 空時代表欄位本身就是原文。
# 輸出契約: 純函式；不呼叫模型、不寫資料庫。
# 安全邊界: 只能讓結果更保守；詞表與 ebm-rag traffic_light._PATIENT_CONTEXT_HARD_KEYWORDS 同一套
#   （各服務獨立部署，不跨服務 import；兩邊要一起改，tests 有一致性檢查）。
# 維護提醒: 這是關鍵字＋短否定視窗的保守規則，不是臨床斷言解析；擴充範圍時改成結構化解析。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import re
from typing import Any

from ..contracts.schemas import ClinicalParse

SOURCE_FIELD_KEYS = ("dx", "dx_text", "tx", "hx", "labs", "age", "sex", "normalized_diagnosis")

# 與 ebm-rag rag_core/core4_ragging/traffic_light.py 的 _PATIENT_CONTEXT_HARD_KEYWORDS 相同。
PATIENT_CONTEXT_HARD_KEYWORDS = frozenset({
    "active bleeding",
    "active gastrointestinal bleeding",
    "active gi bleeding",
    "major bleeding",
    "severe bleeding",
    "intracranial hemorrhage",
    "intracranial haemorrhage",
    "hemorrhagic stroke",
    "haemorrhagic stroke",
    "absolute contraindication",
    "contraindication to anticoagulation",
    "contraindicated for anticoagulation",
    "fatal interaction",
    "anaphylaxis",
})

_NEGATION_PREFIX = re.compile(
    r"(?:\bno\b|\bnot\b|\bwithout\b|\bden(?:y|ies|ied)\b|\babsent\b|"
    r"\bnegative\s+for\b|\bfree\s+of\b|沒有|無|否認)(?:\s+[a-z0-9_-]+){0,4}\s*$",
    re.IGNORECASE,
)


def clinician_source_fields(clinical: ClinicalParse) -> dict[str, Any]:
    """醫師原文快照：LLM 補強前就有的欄位；補強後讀 source_fields。"""
    if clinical.source_fields:
        return dict(clinical.source_fields)
    snapshot = clinical.model_dump()
    out = {key: snapshot.get(key) for key in SOURCE_FIELD_KEYS}
    if clinical.tx_source_text and not out.get("tx"):
        out["tx"] = clinical.tx_source_text
    return out


def _normalize(text: str) -> str:
    return " ".join(str(text or "").replace("-\n", "").split()).lower()


def _has_unnegated_keyword(text: str) -> str:
    for keyword in sorted(PATIENT_CONTEXT_HARD_KEYWORDS):
        start = 0
        while True:
            at = text.find(keyword, start)
            if at < 0:
                break
            if not _NEGATION_PREFIX.search(text[max(0, at - 80):at]):
                return keyword
            start = at + len(keyword)
    return ""


def _texts(clinical: ClinicalParse) -> list[str]:
    source = clinician_source_fields(clinical)
    values = [source.get("hx"), source.get("tx"), source.get("dx"), source.get("dx_text"),
              clinical.hx, clinical.tx, clinical.tx_source_text, clinical.dx, clinical.dx_text]
    return [str(value) for value in values if isinstance(value, str) and value.strip()]


def patient_context_hard_contraindication(clinical: ClinicalParse) -> str:
    """回傳命中的硬禁忌詞（原文或改寫版任一處、未被否定）；沒有就回空字串。"""
    for text in _texts(clinical):
        hit = _has_unnegated_keyword(_normalize(text))
        if hit:
            return hit
    return ""
