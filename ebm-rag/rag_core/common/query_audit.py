# 模組定位: ebm-rag 每次 EBM 查詢的稽核紀錄（Phase 4 M4-4），append-only JSONL。
# 主要責任:
#   1. build_query_audit_record：從 pipeline 結果與 LLM 呼叫中繼資料組出「白名單欄位」的紀錄：
#      時間、request id、模型、提示版本、token、延遲、成本估算、拒答/降級原因、引用 chunk、最終燈號。
#   2. append_audit_record：以 O_APPEND 寫一行 JSON（檔案權限 0600），不覆寫、不刪除既有紀錄。
#   3. public_audit_summary：可附在 API 回應的精簡版本，讓 llmxx-server 寫自己的 intake 稽核。
# 呼叫來源: core4_ragging/pipeline.run_query；評估工具（M4-5）以暫存路徑呼叫。
# 輸入契約: ebm_hits 為 pipeline 輸出；llm_calls 為 {task, model, usage, prompt_version}。
# 輸出契約: 紀錄只含白名單欄位與系統產生的 reason code；永遠不含 dx_summary、case_context、
#   rag_comments 文字、模型自由文字 warnings 或任何病患識別資料（ebm-rag 本來就收不到病患 ID）。
# 安全邊界: 寫入失敗只記 log 並回 False，不改變臨床結果；路徑只從環境變數或呼叫端指定。
# Round 2 M5-8（審查 F9）: llm_calls 涵蓋 ebm_generate、claim_verify、rag_query_strategy、embedding、
#   demo_claim_verify、synthetic_ebm_candidate；任一呼叫的 token 數不明時 token_usage.complete=false
#   （embedding 只需要 input_tokens）。寫入改走 audit_chain.append_chained（雜湊鏈、檔案鎖、fsync）；
#   寫入失敗時由 pipeline.run_query 依 audit_fail_closed() 決定是否拒絕回傳臨床結果。
# Round 2 M5-6: 紀錄含 client_id（具名 client key、service-master-key 或 dev-bypass-unauthenticated）。
# 維護提醒: 新增 pipeline warning code 時，若要讓它出現在稽核裡，必須加進 SYSTEM_REASON_CODES；
#   未知 code 只計數，不寫原文（模型可能把任意文字塞進 warnings[].code）。
#   ebm-rag/tests/test_r3_audit_reason_codes.py 會掃描 core4_ragging 的 "code" 字面值，漏登記會紅。
# 版本: v0.4（2026-12-12 Round 3 Fix-3：審查 NEW-6，補 deterministic_demo_candidate_used，並加掃描測試）
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Iterable

from rag_core.common.audit_chain import append_chained
from rag_core.common.config import DATA_DIR
from rag_core.common.service_auth import current_client_id

LOGGER = logging.getLogger("rootmedicals.audit")

AUDIT_SCHEMA = "rootmedicals-ebm-query-audit.v2"
# 這些任務只有輸入 token（沒有生成文字），output_tokens 不計入「是否完整」。
INPUT_ONLY_TASKS = frozenset({"embedding"})
AUDIT_LOG_ENV = "EBM_RAG_AUDIT_LOG_PATH"
MODEL_PRICES_ENV = "EBM_RAG_MODEL_PRICES_JSON"
DEFAULT_AUDIT_LOG_PATH = os.path.join(DATA_DIR, "audit", "ebm_query_audit.jsonl")

# pipeline / traffic_light / icd_gate 自己產生的 code；只有這些會原樣寫進稽核。
SYSTEM_REASON_CODES = frozenset({
    "retrieval_not_ready_or_empty", "retrieved_chunk_quality_gate_failed", "ebm_hits_validation_failed",
    "ebm_generation_failed", "llm_query_decomposition_result_fallback", "llmaaj_score_missing",
    "icd_dx_mismatch", "icd_missing", "icd_unknown_family", "icd_dx_not_confirmed_by_assessment_text",
    "icd_review_required", "contraindication_hard_gate", "contraindication_caution_detected",
    "no_cited_evidence", "low_evidence_downgrade", "model_reports_lacking_direct_evidence",
    "unsourced_alternatives_withheld", "claim_verifier_unavailable", "claim_verification_failed",
    "no_verifiable_claims", "demo_verifier_green_promotion", "demo_synthetic_candidate_generated",
    "demo_synthetic_candidate_accepted", "demo_synthetic_candidate_rejected", "demo_synthetic_candidate_failed",
    "demo_candidate_validation_failed", "demo_verifier_gate_evaluated", "demo_verifier_gate_rejected",
    "too_many_claims_to_verify", "claim_verifier_not_independent", "evidence_sufficiency_missing",
    # Round 3 Fix-3（審查 NEW-6、NEW-2）：Round 2 Fix-2 新增的拒答／降級原因也要有名字。
    "summary_claim_missing", "unverified_alternatives_withheld", "claim_not_supported_by_high_grade_evidence",
    "deterministic_demo_candidate_used",
    # Fix 5（審查 r3b C-1）：病歷文字被截短 → 不給綠燈。
    "clinician_text_truncated",
    # Fix 9（擁有者決定 OD-19）：病人端有沒被明確否定的出血相關字 → 至少黃燈。
    "patient_bleeding_word_review",
})


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _safe_text(value: Any, limit: int = 120) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text[:limit] if text else None


def _safe_model(model: Any) -> dict | None:
    if not isinstance(model, dict):
        return None
    out = {"provider": _safe_text(model.get("provider"), 40), "model_id": _safe_text(model.get("model_id"), 120)}
    return out if any(out.values()) else None


def _safe_usage(usage: Any) -> dict | None:
    if not isinstance(usage, dict):
        return None
    out = {}
    for key in ("input_tokens", "output_tokens"):
        value = usage.get(key)
        out[key] = int(value) if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None
    return out if any(v is not None for v in out.values()) else None


def _model_prices(environ=None) -> dict:
    env = os.environ if environ is None else environ
    raw = str(env.get(MODEL_PRICES_ENV, "") or "").strip()
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        LOGGER.warning("%s is not valid JSON; cost estimates disabled.", MODEL_PRICES_ENV)
        return {}
    return parsed if isinstance(parsed, dict) else {}


def estimate_cost_usd(calls: Iterable[dict], environ=None) -> float | None:
    """USD estimate from EBM_RAG_MODEL_PRICES_JSON ({model_id: {input_per_mtok_usd, output_per_mtok_usd}}).

    Returns None (not 0) unless every call has a price and token counts: a partial number would
    understate spend.
    """
    prices = _model_prices(environ)
    total = 0.0
    counted = 0
    for call in calls:
        model = call.get("model") or {}
        usage = call.get("usage") or {}
        price = prices.get(str(model.get("model_id") or ""))
        output_tokens = usage.get("output_tokens")
        if output_tokens is None and call.get("task") in INPUT_ONLY_TASKS:
            output_tokens = 0
        if not isinstance(price, dict) or usage.get("input_tokens") is None or output_tokens is None:
            return None
        try:
            total += usage["input_tokens"] / 1e6 * float(price["input_per_mtok_usd"])
            if output_tokens:
                total += output_tokens / 1e6 * float(price["output_per_mtok_usd"])
        except (KeyError, TypeError, ValueError):
            return None
        counted += 1
    return round(total, 6) if counted else None


def _reason_codes(ebm_hits: dict) -> tuple[list[str], int]:
    codes: set[str] = set()
    other = 0
    warnings = ebm_hits.get("warnings") if isinstance(ebm_hits.get("warnings"), list) else []
    for warning in warnings:
        code = warning.get("code") if isinstance(warning, dict) else None
        if code in SYSTEM_REASON_CODES:
            codes.add(code)
        elif code is not None or isinstance(warning, str):
            other += 1
    return sorted(codes), other


def _refusal_reason(ebm_hits: dict, reason_codes: list[str]) -> str | None:
    status = str(ebm_hits.get("status") or "")
    if status != "ok":
        return f"status:{_safe_text(status, 40) or 'unknown'}"
    if str(ebm_hits.get("light_color") or "").lower() == "green":
        return None
    priority = (
        "icd_dx_mismatch", "contraindication_hard_gate", "patient_bleeding_word_review", "clinician_text_truncated",
        "claim_verifier_unavailable", "claim_verification_failed",
        "claim_verifier_not_independent", "too_many_claims_to_verify", "summary_claim_missing",
        "claim_not_supported_by_high_grade_evidence", "evidence_sufficiency_missing",
        "model_reports_lacking_direct_evidence", "no_cited_evidence", "low_evidence_downgrade", "no_verifiable_claims",
        "llmaaj_score_missing", "icd_missing", "icd_dx_not_confirmed_by_assessment_text", "icd_unknown_family",
    )
    for code in priority:
        if code in reason_codes:
            return code
    return "model_self_report_not_green"


def build_query_audit_record(
    *,
    query_id: str,
    ebm_hits: dict,
    llm_calls: list[dict],
    latency_ms: float,
    retrieved_chunk_count: int,
    demo_synthetic_fallback: bool,
    environ=None,
    client_id: str | None = None,
) -> dict:
    # M5-6（審查 F5）：記錄是哪個具名 client（或服務主金鑰）發出的請求；預設取 middleware 設定的 contextvar。
    client = _safe_text(client_id if client_id is not None else current_client_id(), 80)
    safe_hits = ebm_hits if isinstance(ebm_hits, dict) else {}
    calls = [{
        "task": _safe_text(call.get("task"), 40),
        "model": _safe_model(call.get("model")),
        "prompt_version": _safe_text(call.get("prompt_version"), 60),
        "usage": _safe_usage(call.get("usage")),
        "status": _safe_text(call.get("status"), 30),
    } for call in llm_calls if isinstance(call, dict)]
    generation = next((c for c in calls if c["task"] == "ebm_generate"), {})
    # 部分呼叫沒回報 token 時 complete=False；完全沒有回報的欄位記 None 而不是 0（避免看起來像免費）。
    totals: dict = {"input_tokens": None, "output_tokens": None}
    complete = bool(calls)
    for call in calls:
        usage = call.get("usage") or {}
        for key in totals:
            if usage.get(key) is None:
                if not (key == "output_tokens" and call.get("task") in INPUT_ONLY_TASKS):
                    complete = False
            else:
                totals[key] = (totals[key] or 0) + usage[key]
    basis = safe_hits.get("evidence_basis") if isinstance(safe_hits.get("evidence_basis"), dict) else {}
    claim = safe_hits.get("claim_verify") if isinstance(safe_hits.get("claim_verify"), dict) else {}
    reason_codes, other_count = _reason_codes(safe_hits)
    return {
        "schema": AUDIT_SCHEMA,
        "ts": utc_now_iso(),
        "service": "ebm-rag",
        "request_id": _safe_text(query_id, 64),
        "client_id": client,
        "status": _safe_text(safe_hits.get("status"), 40),
        "model": generation.get("model"),
        "prompt_version": generation.get("prompt_version"),
        "llm_calls": calls,
        "token_usage": {**totals, "complete": complete} if calls else None,
        "latency_ms": round(float(latency_ms), 1),
        "cost_estimate_usd": estimate_cost_usd(calls, environ) if calls else None,
        "refusal_reason": _refusal_reason(safe_hits, reason_codes),
        "reason_codes": reason_codes,
        "unlisted_warning_count": other_count,
        "cited_chunk_ids": [_safe_text(cid, 160) for cid in basis.get("cited_chunk_ids", []) if cid][:50],
        "evidence_basis": _safe_text(basis.get("status"), 40),
        "claim_verdict": _safe_text(claim.get("verdict"), 20),
        "retrieved_chunk_count": int(retrieved_chunk_count or 0),
        "final_light": _safe_text(safe_hits.get("light_color"), 10),
        "demo_synthetic_fallback": bool(demo_synthetic_fallback),
    }


def public_audit_summary(record: dict) -> dict:
    """The subset echoed in the API response for downstream audit (no timestamps of other services)."""
    keys = ("schema", "request_id", "model", "prompt_version", "llm_calls", "token_usage", "latency_ms",
            "cost_estimate_usd", "refusal_reason", "cited_chunk_ids", "final_light")
    return {key: record.get(key) for key in keys}


def audit_log_path(environ=None) -> str:
    env = os.environ if environ is None else environ
    return str(env.get(AUDIT_LOG_ENV, "") or "").strip() or DEFAULT_AUDIT_LOG_PATH


def append_audit_record(record: dict, path: str | None = None) -> bool:
    """Hash-chained append (M5-8). False on failure; the caller decides fail-open / fail-closed."""
    return append_chained(record, path or audit_log_path())
