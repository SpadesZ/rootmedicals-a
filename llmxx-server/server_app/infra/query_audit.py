# 模組定位: llmxx-server 每次 intake 的稽核紀錄（Phase 4 M4-4），append-only JSONL。
# 主要責任:
#   1. build_intake_audit_record：從最終回應、ebm-rag 回傳的 audit 摘要與 session 資訊，組出白名單欄位：
#      時間、correlation/session id、病患 HMAC 參照、路徑、model/提示版本/token/成本（上游）、
#      延遲、拒答原因、引用 chunk id、最終燈號、evidence_backed。
#   2. append_intake_audit：O_APPEND 寫一行（0600），寫入失敗只記 log，不改變回應。
# 呼叫來源: server_app/api/main.py intake（demo fixture、degraded、live）與背景補完。
# 輸入契約: patient_ref 必須是 infra/security.patient_uid_ref() 的輸出；其他格式一律改寫為 [REDACTED]。
# 輸出契約: 紀錄永遠不含 Dx/Tx/Hx、SOAP、OCR 文字、rag_comments 文字、patient_uid 明文或錯誤訊息原文。
# 安全邊界: reason code 與 chunk id 只收符合固定格式的字串；上游 audit 只取已知欄位並重新檢查型別。
# Round 2 M5-6: 紀錄含 client_id（具名 client key、service-master-key 或 dev-bypass-unauthenticated）。
# 維護提醒: 想加欄位前先問「這會不會帶出病歷文字」；需要病歷內容追查請走 state DB（另有存取控管）。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timezone
from typing import Any

from .service_auth import current_client_id
from .settings import DATA_DIR

LOGGER = logging.getLogger("rootmedicals.audit")

AUDIT_SCHEMA = "rootmedicals-llmxx-intake-audit.v1"
AUDIT_LOG_ENV = "LLMXX_AUDIT_LOG_PATH"
DEFAULT_AUDIT_LOG_PATH = DATA_DIR / "audit" / "intake_audit.jsonl"

_CODE_RE = re.compile(r"^[a-z0-9_:]{1,80}$")
_CHUNK_ID_RE = re.compile(r"^[A-Za-z0-9_.:/\-]{1,160}$")
_PATIENT_REF_RE = re.compile(r"^hmac-sha256:[0-9a-f]{64}$")
_ID_RE = re.compile(r"^[A-Za-z0-9_.:\-]{1,80}$")
PATHS = {"demo_fixture", "degraded", "live", "background"}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _safe_id(value: Any) -> str | None:
    text = str(value or "").strip()
    return text if _ID_RE.fullmatch(text) else None


def _safe_patient_ref(value: Any) -> str:
    text = str(value or "").strip()
    return text if _PATIENT_REF_RE.fullmatch(text) else "[REDACTED]"


def _safe_codes(values: Any) -> list[str]:
    if not isinstance(values, list):
        return []
    return sorted({str(v) for v in values if isinstance(v, str) and _CODE_RE.fullmatch(v)})


def _cited_chunk_ids(ebm: dict) -> list[str]:
    ids: list[str] = []
    comments = ebm.get("rag_comments") if isinstance(ebm.get("rag_comments"), list) else []
    for comment in comments:
        sources = comment.get("sources") if isinstance(comment, dict) else None
        for source in sources if isinstance(sources, list) else []:
            chunk_id = str(source.get("chunk_id") or "").strip() if isinstance(source, dict) else ""
            if _CHUNK_ID_RE.fullmatch(chunk_id) and chunk_id not in ids:
                ids.append(chunk_id)
    return ids[:50]


def _short(value: Any, limit: int) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return value.strip()[:limit]


def _int_or_none(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


def _upstream(rag_payload: Any) -> dict | None:
    """Copy only typed, known fields of ebm-rag's audit summary (it is another service's output)."""
    audit = rag_payload.get("audit") if isinstance(rag_payload, dict) else None
    if not isinstance(audit, dict):
        return None
    model = audit.get("model") if isinstance(audit.get("model"), dict) else {}
    usage = audit.get("token_usage") if isinstance(audit.get("token_usage"), dict) else {}
    cost = audit.get("cost_estimate_usd")
    latency = audit.get("latency_ms")
    return {
        "rag_request_id": _safe_id(audit.get("request_id")),
        "model": {"provider": _short(model.get("provider"), 40), "model_id": _short(model.get("model_id"), 120)} if model else None,
        "prompt_version": _short(audit.get("prompt_version"), 60),
        "token_usage": {
            "input_tokens": _int_or_none(usage.get("input_tokens")),
            "output_tokens": _int_or_none(usage.get("output_tokens")),
            "complete": usage.get("complete") is True,
        } if usage else None,
        "cost_estimate_usd": float(cost) if isinstance(cost, (int, float)) and not isinstance(cost, bool) and cost >= 0 else None,
        "rag_latency_ms": float(latency) if isinstance(latency, (int, float)) and not isinstance(latency, bool) else None,
        "refusal_reason": audit.get("refusal_reason") if _CODE_RE.fullmatch(str(audit.get("refusal_reason") or "")) else None,
    }


def build_intake_audit_record(
    *,
    path: str,
    session_id: Any,
    correlation_id: Any,
    patient_ref: Any,
    response: dict,
    rag_payload: Any,
    latency_ms: float,
    client_id: Any = None,
) -> dict:
    # M5-6（審查 F5）：是哪個具名 client（或服務主金鑰）送進這筆 intake；預設取 middleware 的 contextvar。
    client = _safe_id(client_id if client_id is not None else current_client_id())
    response = response if isinstance(response, dict) else {}
    final_gate = response.get("final_gate") if isinstance(response.get("final_gate"), dict) else {}
    ebm = response.get("ebm") if isinstance(response.get("ebm"), dict) else {}
    reason_codes = _safe_codes(final_gate.get("reason_codes"))
    error_code = response.get("error_code")
    error_code = error_code if isinstance(error_code, str) and _CODE_RE.fullmatch(error_code) else None
    evidence_backed = final_gate.get("evidence_backed") is True
    if error_code:
        refusal_reason = error_code
    elif evidence_backed:
        refusal_reason = None
    else:
        refusal_reason = reason_codes[0] if reason_codes else "not_evidence_backed"
    light = str(final_gate.get("light_color") or "").lower()
    return {
        "schema": AUDIT_SCHEMA,
        "ts": _utc_now_iso(),
        "service": "llmxx-server",
        "request_id": _safe_id(correlation_id),
        "client_id": client,
        "session_id": _safe_id(session_id),
        "patient_ref": _safe_patient_ref(patient_ref),
        "path": path if path in PATHS else "unknown",
        "status": _short(response.get("status"), 40),
        "rag_query_id": _safe_id(ebm.get("rag_query_id")),
        "upstream": _upstream(rag_payload),
        "latency_ms": round(float(latency_ms), 1),
        "refusal_reason": refusal_reason,
        "reason_codes": reason_codes,
        "cited_chunk_ids": _cited_chunk_ids(ebm),
        "final_light": light if light in {"green", "yellow", "orange", "red", "gray"} else None,
        "evidence_backed": evidence_backed,
    }


def audit_log_path(environ=None) -> str:
    env = os.environ if environ is None else environ
    return str(env.get(AUDIT_LOG_ENV, "") or "").strip() or str(DEFAULT_AUDIT_LOG_PATH)


def append_intake_audit(record: dict, path: str | None = None) -> bool:
    target = path or audit_log_path()
    line = (json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    try:
        os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
        fd = os.open(target, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)
        return True
    except OSError as exc:
        LOGGER.error("llmxx intake audit write failed (%s); response is unchanged.", type(exc).__name__)
        return False
