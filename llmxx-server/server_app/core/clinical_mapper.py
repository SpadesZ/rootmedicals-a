# 檔案路徑: rootmedicals-a/llmxx-server/server_app/core/clinical_mapper.py
# 產生時間: 2026-06-18 11:22 +08:00
# 版本: v0.4（Fix 10，審查 r3f H-2、M-3：閘門文字保留換行、另讀 OCR 替換前的原文）；v0.3（Fix 5，審查 r3b C-1：硬禁忌閘門先看完整 S/O/A/P，再截短顯示用文字；截短的欄位記在 truncated_fields）
# 模組定位:
#   llmxx-server 的 clinical parse mapper。它把正式 client payload 轉成 RAG、LAVA 與 final gate
#   共用的 ClinicalParse，屬於 deterministic normalization，不是 LLM 推論。
# 主要責任:
#   1. 清理 SOAP A/P/S/O 與 vital signs 的長度與空白。
#   2. 將 ICD-10 code、diagnosis label、normalized diagnosis 整理成同一個臨床 anchor。
#   3. 產生 missing_fields、uncertainty_flags 與去識別 trace hash，供後續判斷與除錯。
# 維護提醒:
#   - 這裡不可把 S/O 內容拿來「猜」ICD；ICD 只能來自 client 結構化欄位或 master table 正規化。
#   - 若 LAVA clinical_soap_parse 有結果，api/main.py 會以 additive 方式合併，不應破壞這裡的 fallback。
# 驗證方式:
#   - py_compile。
#   - 用含/不含 ICD 的 formal payload 跑 /api/intake，確認黃/橘/綠原因碼能區分。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import hashlib
import re
from typing import Any

from ..domain.icd10_master import label_for_icd10, normalize_icd10_code, normalized_diagnosis_for_icd10
from ..contracts.schemas import ClinicalParse, FormalClientPayload
from . import contraindication_rules

# 顯示／檢索用文字的長度上限；超過就截短，並記在 ClinicalParse.truncated_fields（不能綠燈）。
FIELD_LIMITS = {"S": 360, "O": 360, "A": 260, "P": 360, "dx_text": 260,
                "diagnosis_label": 260, "normalized_diagnosis": 260}


def _clean_text(value: str, max_length: int = 700) -> str:
    # 上游可能來自 OCR、JSON 或人工輸入；先壓成單行，避免 RAG query 被多餘換行干擾。
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text[:max_length]


def _full_text(value: str) -> str:
    # 不截短：安全閘門要看醫師寫的每一個字。Fix 10（審查 r3f H-2）：保留換行（欄位界線，結束否定範圍；
    # 「過敏史：無\n吐血」的「無」不能接到下一行），其他空白壓成一個；送 ebm-rag 的 clinician_source 也是這份。
    text = re.sub(r"\r\n?", "\n", str(value or ""))
    text = re.sub(r"[^\S\n]+", " ", text)
    return re.sub(r"\s*\n\s*", "\n", text).strip()


def _field_hash(value: str) -> str:
    if not value:
        return ""
    # trace 只存 hash，不存原文，讓工程除錯可確認欄位是否變動，又不在 server 狀態表保存病歷文字。
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


_GATE_SOURCE_FIELDS = ("S", "O", "A", "P")


def _raw_gate_values(payload: FormalClientPayload) -> list[str]:
    """閘門另外要讀的原文：OCR 替換前的原始文字（normalizations 的 from）。

    Fix 10（審查 r3f M-3）：server OCR 的固定文字替換表只是為了查詢品質；閘門同時讀替換前（normalizations 的 from）
    與替換後的文字，取最嚴的結果，替換表不能讓燈號變寬。normalizations 是 client 也能送的欄位，多讀它只會更嚴。
    """
    values = []
    normalizations = payload.normalizations if isinstance(payload.normalizations, dict) else {}
    for field in _GATE_SOURCE_FIELDS:
        items = normalizations.get(field)
        if not isinstance(items, list):
            continue
        for item in items[:20]:
            if isinstance(item, dict) and isinstance(item.get("from"), str) and item["from"].strip():
                values.append(item["from"][:20000])
    return values


def map_payload_to_clinical(payload: FormalClientPayload) -> ClinicalParse:
    soap = payload.soap
    vitals = payload.vital_signs
    # Fix 5（審查 r3b C-1）：先對完整原文跑硬禁忌規則（每個欄位分開，欄位之間是子句邊界），再截短。
    full = {
        "S": _full_text(soap.S),
        "O": _full_text(soap.O),
        "A": _full_text(soap.A),
        "P": _full_text(soap.P),
        "dx_text": _full_text(payload.dx_text),
        "diagnosis_label": _full_text(payload.diagnosis_label),
        "normalized_diagnosis": _full_text(payload.normalized_diagnosis),
        "clinical_text": _full_text(payload.clinical_text),
    }
    # Fix 10（審查 r3f M-3）：閘門也讀 OCR 替換前的原始文字（normalizations 的 from）；任何一份命中就算（最嚴的結果）。
    # 只會讓燈號更嚴。full 保留換行（_full_text），換行是欄位界線。
    gate_values = list(full.values()) + _raw_gate_values(payload)
    source_hit = ""
    for value in gate_values:
        source_hit = contraindication_rules.find_unnegated(value, contraindication_rules.HARD_KEYWORDS)
        if source_hit:
            break
    # Fix 9（擁有者決定 OD-19）：同樣在截短前看完整原文的出血相關字（第三層，只會升燈）。
    review_hit = ""
    if not source_hit:
        for value in gate_values:
            review_hit = contraindication_rules.find_bleeding_word(value)
            if review_hit:
                break
    truncated = [field for field, limit in FIELD_LIMITS.items() if len(full.get(field, "")) > limit]
    dx_text = _clean_text(payload.dx_text or soap.A, 260)
    tx = _clean_text(soap.P, 360)
    hx_parts = []
    if soap.S:
        hx_parts.append(f"S: {_clean_text(soap.S, 360)}")
    if soap.O:
        hx_parts.append(f"O: {_clean_text(soap.O, 360)}")
    hx = "; ".join(hx_parts)
    labs: dict[str, Any] = {
        "bp": _clean_text(vitals.bp, 40),
        "hr": _clean_text(vitals.hr, 40),
        "temp": _clean_text(vitals.temp, 40),
        "rr": _clean_text(vitals.rr, 40),
        "spo2": _clean_text(vitals.spo2, 40),
    }
    labs = {key: value for key, value in labs.items() if value}
    icd_code = normalize_icd10_code(payload.icd10_code or payload.icd_code)
    diagnosis_label = _clean_text(payload.diagnosis_label or label_for_icd10(icd_code), 260)
    normalized_diagnosis = _clean_text(payload.normalized_diagnosis or normalized_diagnosis_for_icd10(icd_code, diagnosis_label), 260)
    # RAG 查詢優先使用 normalized diagnosis / ICD label；A 欄 dx_text 保留為醫師實際 assessment，
    # 後續 final gate 會檢查 ICD 與 A 是否明顯不一致。
    dx = normalized_diagnosis or diagnosis_label or dx_text
    missing = []
    if not dx_text and not dx:
        missing.append("soap.A")
    if not tx:
        missing.append("soap.P")
    if not hx:
        missing.append("soap.S_or_O")
    if not icd_code:
        missing.append("icd10_code")
    uncertainty = []
    if len(dx) < 3:
        uncertainty.append("dx_too_short")
    if len(tx) < 3:
        uncertainty.append("tx_too_short")
    filled = 4 - min(len(missing), 4)
    parse_confidence = max(0.1, min(0.92, 0.25 + filled * 0.17 + (0.08 if labs else 0.0)))
    clinical = ClinicalParse(
        dx=dx,
        tx=tx,
        hx=hx,
        icd_code=icd_code,
        icd10_code=icd_code,
        icd_label=diagnosis_label or icd_code,
        diagnosis_label=diagnosis_label,
        normalized_diagnosis=normalized_diagnosis,
        dx_text=dx_text,
        labs=labs,
        parse_confidence=round(parse_confidence, 2),
        missing_fields=missing,
        uncertainty_flags=uncertainty,
        llm_status="deterministic_fallback",
        trace={
            "S": f"hash:{_field_hash(soap.S)}" if soap.S else "",
            "O": f"hash:{_field_hash(soap.O)}" if soap.O else "",
            "A": f"hash:{_field_hash(soap.A)}" if soap.A else "",
            "P": f"hash:{_field_hash(soap.P)}" if soap.P else "",
        },
        source_hard_contraindication=source_hit,
        source_bleeding_review_word=review_hit,
        truncated_fields=truncated,
    )
    clinical._gate_text = {key: value for key, value in full.items() if value}
    return clinical

