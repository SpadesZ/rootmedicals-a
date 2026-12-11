# 檔案路徑: rootmedicals/ebm-rag/rag_core/common/log_privacy.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.2（Round 3 Fix-3：clinician_source / model_parsed / dx_text 也遮蔽）
# 模組定位: retrieval_logs 的病歷文字遮蔽與保存期限（M5-9，審查 F10）。
# 主要責任:
#   1. 把 dx_summary、case_context、由病歷組出的檢索 query 換成 HMAC 參照（hmac-sha256:<hex>），
#      讓同一段文字可以比對，但資料庫裡沒有原文。
#   2. 提供保存期限設定（RAG_RETRIEVAL_LOG_RETENTION_DAYS，預設 30 天，1–365）。
# 輸入契約: 任意 JSON 結構；只依「欄位名稱」遮蔽，不猜內容。
# 輸出契約: 新的結構（不改動呼叫端物件）；病歷欄位變成 {"redacted": true, "ref": ...}。
# 安全邊界:
#   - HMAC 金鑰優先用 ROOTMEDICALS_LOG_HMAC_KEY；沒有時由 EBM_RAG_API_KEY 衍生；兩者都沒有就用
#     每個 process 隨機的金鑰（參照只在同一次啟動內可比對，寧可失去比對也不退回明文或無鹽雜湊）。
#   - 參照不可逆，但短文字（例如單一診斷碼）仍可被持有金鑰者字典比對；金鑰要當秘密保管。
# 維護提醒: 新增會帶病歷文字的欄位時，要把欄位名稱加進 PATIENT_TEXT_KEYS，並補測試。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from typing import Any, Mapping

REF_PREFIX = "hmac-sha256:"
HMAC_KEY_ENV = "ROOTMEDICALS_LOG_HMAC_KEY"
SERVICE_KEY_ENV = "EBM_RAG_API_KEY"
RETENTION_ENV = "RAG_RETRIEVAL_LOG_RETENTION_DAYS"
DEFAULT_RETENTION_DAYS = 30
MIN_RETENTION_DAYS = 1
MAX_RETENTION_DAYS = 365

# 這些欄位的值來自病歷（或由病歷文字組成），一律不落地。
PATIENT_TEXT_KEYS = frozenset({
    "dx_summary",
    "case_context",
    "dx",
    "tx",
    "hx",
    "labs",
    "dx_text",
    "clinician_source",
    "model_parsed",
    "query",
    "queries",
    "base_queries",
    "llm_queries",
})

_PROCESS_KEY = secrets.token_bytes(32)


def _usable(value: str | None) -> bool:
    text = (value or "").strip()
    return len(text) >= 16 and not text.lower().startswith("replace-with")


def _hmac_key(environ: Mapping[str, str] | None = None) -> bytes:
    env = os.environ if environ is None else environ
    explicit = env.get(HMAC_KEY_ENV)
    if _usable(explicit):
        return explicit.strip().encode("utf-8")
    service = env.get(SERVICE_KEY_ENV)
    if _usable(service):
        return hmac.new(service.strip().encode("utf-8"), b"rootmedicals-log-ref-v1", hashlib.sha256).digest()
    return _PROCESS_KEY


def text_ref(value: Any, environ: Mapping[str, str] | None = None) -> str:
    if isinstance(value, str):
        canonical = value.strip()
    else:
        canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    digest = hmac.new(_hmac_key(environ), canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return REF_PREFIX + digest


def is_ref(value: Any) -> bool:
    return isinstance(value, str) and value.startswith(REF_PREFIX)


def _redacted(value: Any, environ: Mapping[str, str] | None) -> Any:
    if value is None or value == "" or value == [] or value == {}:
        return value
    if isinstance(value, dict) and value.get("redacted") is True:
        return value  # 已遮蔽（重跑 migration 時保持冪等）
    if is_ref(value):
        return value
    marker: dict[str, Any] = {"redacted": True, "ref": text_ref(value, environ)}
    if isinstance(value, list):
        marker["count"] = len(value)
    elif isinstance(value, dict):
        marker["fields"] = sorted(str(key) for key in value.keys())
    return marker


def redact_patient_text(value: Any, environ: Mapping[str, str] | None = None) -> Any:
    """回傳遮蔽後的副本：PATIENT_TEXT_KEYS 欄位（任何深度）換成 HMAC 參照。"""
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if str(key) in PATIENT_TEXT_KEYS:
                out[key] = _redacted(item, environ)
            else:
                out[key] = redact_patient_text(item, environ)
        return out
    if isinstance(value, list):
        return [redact_patient_text(item, environ) for item in value]
    return value


def retention_days(environ: Mapping[str, str] | None = None) -> int:
    env = os.environ if environ is None else environ
    raw = (env.get(RETENTION_ENV) or "").strip()
    try:
        days = int(raw) if raw else DEFAULT_RETENTION_DAYS
    except ValueError:
        days = DEFAULT_RETENTION_DAYS
    return max(MIN_RETENTION_DAYS, min(MAX_RETENTION_DAYS, days))
