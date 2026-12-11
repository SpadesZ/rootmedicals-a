# 檔案路徑: rootmedicals-a/ebm-rag/rag_core/core4_ragging/traffic_light.py
# 產生時間: 2026-06-17 16:10 +08:00
# 版本: v0.1-交付整理
# 說明: RAG Core4 查詢/驗證層，負責 retrieval、EBM 生成、ICD gate 與安全燈號。
# 交付: 保留於交付包；若未來刪除，需先確認閉環 demo 與對應文件不再依賴。
# ----------------------------------------------------------------------------------------------------

# File Path: ebm-rag/rag_core/core4_ragging/traffic_light.py
# Timestamp: 2026-06-16
# Version: v0.8
# Description: Core4 紅綠燈規則引擎（rule-based hard guard）。
#              explicit hard contraindications force orange; guideline cautions are preserved as warnings.
#              v0.6 adds conservative ICD-10 gate: missing/malformed ICD
#              downgrades to review, obvious ICD-vs-A mismatch forces orange.
#              v0.7 (2026-12-11, M4-2): green 只看「被引用」的證據。以前只要任一檢索結果是
#              高等級證據就放行綠燈，即使回答根本沒引用它；現在改用 evidence_gate.evidence_basis，
#              沒有有效引用 → yellow（no_cited_evidence），引用的都不是高等級 → yellow。
#              禁忌症 hard gate 仍看全部檢索結果（只會更保守）。
#              v0.8 (2026-12-11, Round 2 M5-3 / 審查 F7): evidence_basis 改成逐條主張檢查；
#              任何一條意見沒引用到自己的高等級 chunk（cited_partially_high_grade）也降黃。
#              v0.9 (2026-12-11, Round 3 Fix-3 / 審查 NEW-1): 禁忌與 ICD 閘門讀 gate_case_context()：
#              醫師原文（clinician_source）覆蓋 LLM 改寫的 dx/tx/hx，禁忌掃描看原文＋改寫版聯集。
# ----------------------------------------------------------------------------------------------------

import re
from typing import Any

from rag_core.core4_ragging.evidence_gate import EVIDENCE_HIGH, EVIDENCE_NONE, evidence_basis
from rag_core.core4_ragging.icd_gate import evaluate_icd_gate
from rag_core.core4_ragging.gate_context import gate_case_context

_CONTRAINDICATION_CAUTION_KEYWORDS = {
    "contraindicat",
    "bleeding risk",
    "risk of major bleeding",
    "active bleeding",
    "adverse effects",
    "adverse event"
}

_CONTRAINDICATION_HARD_KEYWORDS = {
    "fatal interaction",
    "lethal",
    "anaphylaxis",
    "black box",
    "do not use",
    "avoid in",
    "severe adverse",
    "prohibited"
}

_PATIENT_CONTEXT_HARD_KEYS = {
    "active_bleeding",
    "absolute_contraindication",
    "contraindication_present",
    "has_absolute_contraindication",
    "has_contraindication"
}

_PATIENT_CONTEXT_HARD_KEYWORDS = {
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
    "anaphylaxis"
}

# caution 等級的「病人端」風險詞。比 _PATIENT_CONTEXT_HARD_KEYWORDS 寬，
# 但仍然只描述病人狀態，不描述文獻內容。
# 與 hard 版一樣交給 _has_unnegated_keyword 處理否定，因此綠燈情境寫的
# 「no active bleeding」會被正確排除，橘燈情境的「active gastrointestinal
# bleeding suspected」則會命中。
_PATIENT_CONTEXT_CAUTION_KEYWORDS = {
    "bleeding",
    "hemorrhage",
    "haemorrhage",
    "contraindication",
    "contraindicated",
    "coagulopathy",
    "thrombocytopenia",
    "peptic ulcer",
    "anticoagulant intolerance"
}

_VALID_LIGHTS = {"green", "yellow", "orange"}


def _ensure_list(value) -> list:
    if isinstance(value, list):
        return value
    return []


def _normalize_text(value: Any) -> str:
    text = str(value or "").replace("-\n", "").replace("\n", " ")
    return " ".join(text.split()).lower()


def _chunk_text(chunk: dict) -> str:
    payload = chunk.get("payload")
    payload_text = payload.get("text") if isinstance(payload, dict) else None
    return _normalize_text(chunk.get("text") or payload_text or "")


def _chunk_value(chunk: dict, key: str) -> Any:
    value = chunk.get(key)
    if value not in (None, "", "unknown"):
        return value
    payload = chunk.get("payload")
    if isinstance(payload, dict):
        return payload.get(key)
    return None


def _chunk_has_contraindication_caution(chunk: dict) -> bool:
    text_lower = _chunk_text(chunk)
    flag = bool(_chunk_value(chunk, "has_contraindication_terms"))
    keyword_hit = any(keyword in text_lower for keyword in _CONTRAINDICATION_CAUTION_KEYWORDS)
    return flag or keyword_hit


def _chunk_has_explicit_hard_contraindication(chunk: dict) -> bool:
    text_lower = _chunk_text(chunk)
    return any(keyword in text_lower for keyword in _CONTRAINDICATION_HARD_KEYWORDS)


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "1", "yes", "on"}
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return value != 0
    return False


def _context_values(value: Any) -> list[str]:
    if isinstance(value, dict):
        values: list[str] = []
        for item in value.values():
            values.extend(_context_values(item))
        return values
    if isinstance(value, list):
        values = []
        for item in value:
            values.extend(_context_values(item))
        return values
    if value in (None, "", [], {}):
        return []
    return [str(value)]


_NEGATION_PREFIX = re.compile(
    r"(?:\bno\b|\bnot\b|\bwithout\b|\bden(?:y|ies|ied)\b|\babsent\b|"
    r"\bnegative\s+for\b|\bfree\s+of\b|沒有|無|否認)(?:\s+[a-z0-9_-]+){0,4}\s*$",
    re.IGNORECASE,
)


def _has_unnegated_keyword(text: str, keywords: set[str]) -> bool:
    for keyword in keywords:
        start = 0
        while True:
            match_at = text.find(keyword, start)
            if match_at < 0:
                break
            prefix = text[max(0, match_at - 80):match_at]
            if not _NEGATION_PREFIX.search(prefix):
                return True
            start = match_at + len(keyword)
    return False


def _case_context_has_hard_contraindication(case_context: dict | None) -> bool:
    if not isinstance(case_context, dict):
        return False
    case_context = gate_case_context(case_context)
    for key, value in case_context.items():
        if str(key).strip().lower() in _PATIENT_CONTEXT_HARD_KEYS and _as_bool(value):
            return True
    context_text = _normalize_text(" ".join(_context_values(case_context)))
    # ponytail: keep this to a short assertion-negation window; replace it with
    # structured clinical assertion parsing if scope or temporality is expanded.
    return _has_unnegated_keyword(context_text, _PATIENT_CONTEXT_HARD_KEYWORDS)


def _case_context_has_caution_contraindication(case_context: dict | None) -> bool:
    """病人端是否存在 caution 等級的出血／禁忌風險。

    與 _case_context_has_hard_contraindication 同樣先看結構化布林旗標，
    再以否定感知的關鍵字比對掃描 case_context 文字。
    """
    if not isinstance(case_context, dict):
        return False
    case_context = gate_case_context(case_context)
    for key, value in case_context.items():
        if str(key).strip().lower() in _PATIENT_CONTEXT_HARD_KEYS and _as_bool(value):
            return True
    context_text = _normalize_text(" ".join(_context_values(case_context)))
    return _has_unnegated_keyword(context_text, _PATIENT_CONTEXT_CAUTION_KEYWORDS)


def contraindication_caution_reason(chunks: list) -> dict | None:
    safe_chunks = chunks if isinstance(chunks, list) else []
    for chunk in safe_chunks:
        if isinstance(chunk, dict) and _chunk_has_contraindication_caution(chunk):
            return {
                "chunk_id": chunk.get("chunk_id") or _chunk_value(chunk, "chunk_id"),
                "reason": "retrieved_evidence_mentions_contraindication_or_bleeding_risk"
            }
    return None


def contraindication_hard_gate_reason(chunks: list, case_context: dict | None = None) -> dict | None:
    safe_chunks = chunks if isinstance(chunks, list) else []
    for chunk in safe_chunks:
        if isinstance(chunk, dict) and _chunk_has_explicit_hard_contraindication(chunk):
            return {
                "chunk_id": chunk.get("chunk_id") or _chunk_value(chunk, "chunk_id"),
                "reason": "retrieved_evidence_contains_explicit_hard_contraindication"
            }
    if _case_context_has_hard_contraindication(case_context):
        caution = contraindication_caution_reason(safe_chunks) or {}
        return {
            "chunk_id": caution.get("chunk_id"),
            "reason": "patient_context_contains_hard_contraindication"
        }
    return None


def has_contraindication_caution(chunks: list) -> bool:
    return contraindication_caution_reason(chunks) is not None


def requires_contraindication_hard_gate(chunks: list, case_context: dict | None = None) -> bool:
    return contraindication_hard_gate_reason(chunks, case_context) is not None


def _has_warning_code(warnings: list, code: str) -> bool:
    return any(isinstance(warning, dict) and warning.get("code") == code for warning in warnings)


def apply_traffic_light(chunks: list, ebm_result: dict, case_context: dict | None = None) -> dict:
    if not isinstance(ebm_result, dict):
        ebm_result = {}

    safe_chunks = chunks if isinstance(chunks, list) else []
    current_light = str(ebm_result.get("light_color", "yellow")).lower()
    if current_light not in _VALID_LIGHTS:
        current_light = "yellow"
    ebm_result["light_color"] = current_light
    ebm_result["warnings"] = _ensure_list(ebm_result.get("warnings"))
    # M4-2：證據等級只算回答真正引用、且存在於本次 retrieval 的 chunk；
    # 等級讀 retrieval 端 metadata，不採信模型在 sources 裡自報的 six_s/ocebm。
    # 先算好放進結果，讓 ICD/hard gate 提早 return 的路徑也帶得出引用清單。
    basis = evidence_basis(safe_chunks, ebm_result)
    ebm_result["evidence_basis"] = basis

    icd_gate = evaluate_icd_gate(gate_case_context(case_context))
    ebm_result["icd_gate"] = icd_gate
    if icd_gate.get("status") == "fail":
        ebm_result["light_color"] = "orange"
        if not _has_warning_code(ebm_result["warnings"], "icd_dx_mismatch"):
            ebm_result["warnings"].append({
                "code": "icd_dx_mismatch",
                "type": "icd_gate",
                "icd_code": icd_gate.get("code"),
                "expected_label": icd_gate.get("expected_label"),
                "message": "ICD-10 disease anchor conflicts with the assessment text; green display is blocked"
            })
        return ebm_result
    if icd_gate.get("status") == "review" and ebm_result["light_color"] == "green":
        ebm_result["light_color"] = "yellow"
        warning_code = str(icd_gate.get("reason") or "icd_review_required")
        if not _has_warning_code(ebm_result["warnings"], warning_code):
            ebm_result["warnings"].append({
                "code": warning_code,
                "type": "icd_gate",
                "icd_code": icd_gate.get("code"),
                "expected_label": icd_gate.get("expected_label"),
                "message": "ICD-10 anchor is missing or not confirmed by assessment text; physician review is required"
            })

    hard_gate = contraindication_hard_gate_reason(safe_chunks, case_context)
    if hard_gate is not None:
        ebm_result["light_color"] = "orange"
        if not _has_warning_code(ebm_result["warnings"], "contraindication_hard_gate"):
            ebm_result["warnings"].append({
                "code": "contraindication_hard_gate",
                "type": "contraindication",
                "chunk_id": hard_gate.get("chunk_id"),
                "reason": hard_gate.get("reason"),
                "message": "Hard contraindication signal detected; clinical output requires caution review"
            })
        return ebm_result

    caution = contraindication_caution_reason(safe_chunks)
    if caution is not None:
        # 這個 caution 來自「檢索到的文獻提到禁忌症／出血風險」，本身不代表
        # 這位病人有風險。以抗凝主題為例，指引的核心就是在權衡中風與出血風險，
        # 每一段幾乎都會出現 contraindicat / bleeding risk —— 實測本語料
        # 10/10 chunk 全數命中。若一律據此降級，綠燈在此語料下永遠不可能出現。
        #
        # 因此降級改由「病人端」條件決定，與 contraindication_hard_gate_reason
        # 同時看 chunks 與 case_context 的設計對齊；文獻層級的提醒仍保留為
        # warning，資訊不流失。
        patient_at_risk = _case_context_has_caution_contraindication(case_context)
        if patient_at_risk and ebm_result["light_color"] == "green":
            ebm_result["light_color"] = "yellow"
        if not _has_warning_code(ebm_result["warnings"], "contraindication_caution_detected"):
            ebm_result["warnings"].append({
                "code": "contraindication_caution_detected",
                "type": "safety_caution",
                "chunk_id": caution.get("chunk_id"),
                "reason": caution.get("reason"),
                "patient_context_at_risk": patient_at_risk,
                "downgraded_light": bool(patient_at_risk),
                "message": "Retrieved evidence discusses contraindications or bleeding-risk precautions; review patient-specific risk before treatment decisions"
            })

    if ebm_result["light_color"] == "green" and basis["status"] == EVIDENCE_NONE:
        ebm_result["light_color"] = "yellow"
        if not _has_warning_code(ebm_result["warnings"], "no_cited_evidence"):
            ebm_result["warnings"].append({
                "code": "no_cited_evidence",
                "type": "insufficient_evidence",
                "message": "Green light downgraded: the answer cites no retrieved evidence chunk"
            })
    elif ebm_result["light_color"] == "green" and basis["status"] != EVIDENCE_HIGH:
        ebm_result["light_color"] = "yellow"
        if not _has_warning_code(ebm_result["warnings"], "low_evidence_downgrade"):
            ebm_result["warnings"].append({
                "code": "low_evidence_downgrade",
                "type": "low_evidence_downgrade",
                "claims_without_high_grade_evidence": list(basis.get("claims_without_high_grade_evidence") or []),
                "message": "Green light downgraded because at least one claim does not cite high-level evidence of its own"
            })

    return ebm_result
