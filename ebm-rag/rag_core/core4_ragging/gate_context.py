# 檔案路徑: rootmedicals/ebm-rag/rag_core/core4_ragging/gate_context.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.2（Fix 5，審查 r3b C-1：clinician_source 超過長度上限要回報，閘門不給綠燈）；v0.1（Round 3 Fix-3，審查 NEW-1）
# 模組定位: 安全閘門（禁忌 hard/caution、ICD gate、本機計算器）讀的病例內容。
# 主要責任:
#   llmxx-server 送來的 dx/tx/hx/labs/age/sex 可能是 LLM clinical_soap_parse 改寫過的版本；醫師原文另外放在
#   case_context["clinician_source"]。本模組把原文覆蓋回這些欄位（閘門以原文為準），並把改寫版放在
#   model_parsed 底下，讓禁忌掃描看「原文 + 改寫版」的聯集（只會更保守）。
# 呼叫來源: traffic_light（禁忌與 ICD）、calculators.run_requested_calculators、check 路由（sanitize_clinician_source）。
# 輸入契約: 任意 dict；沒有 clinician_source 時原樣回傳（直接呼叫 /rag/query 的舊用戶端不受影響）。
# 輸出契約: 新的 dict（不改動輸入）；冪等（對結果再呼叫一次不變）。
# 安全邊界: 生成與檢索仍用改寫版（模型整理過的文字比較好查），但任何會「放行」燈號的判斷都不能只靠改寫版。
# 維護提醒: 新增會影響燈號的病例欄位時，把欄位名稱加進 SOURCE_KEYS，並在 llmxx-server clinical_safety 同步。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

from typing import Any

CLINICIAN_SOURCE_KEY = "clinician_source"
TRUNCATED_KEY = "clinician_text_truncated"
MODEL_PARSED_KEY = "model_parsed"
SOURCE_KEYS = ("dx", "dx_text", "tx", "hx", "labs", "age", "sex", "normalized_diagnosis", "diagnosis_label")
_TEXT_LIMIT = 4000
_EMPTY = (None, "", [], {})


def sanitize_clinician_source(value: Any) -> dict:
    """只留已知欄位與簡單型別；其他內容（巢狀控制欄位等）一律丟掉。"""
    if not isinstance(value, dict):
        return {}
    out: dict[str, Any] = {}
    for key in SOURCE_KEYS:
        item = value.get(key)
        if item in _EMPTY:
            continue
        if key == "labs":
            if isinstance(item, dict):
                out[key] = {str(k)[:80]: (v if isinstance(v, (int, float, str, bool)) else str(v))
                            for k, v in list(item.items())[:60]}
        elif key == "age":
            if isinstance(item, int) and not isinstance(item, bool):
                out[key] = item
        elif isinstance(item, (str, int, float)):
            out[key] = str(item)[:_TEXT_LIMIT]
    return out


def clinician_source_truncated_fields(value: Any) -> list[str]:
    """sanitize_clinician_source 會把哪些文字欄位截短（超過 _TEXT_LIMIT）；截短的欄位閘門看不到全文。"""
    if not isinstance(value, dict):
        return []
    return [key for key in SOURCE_KEYS if key not in ("labs", "age")
            and isinstance(value.get(key), (str, int, float)) and len(str(value.get(key))) > _TEXT_LIMIT]


def gate_case_context(case_context: Any) -> dict:
    """Return the context safety gates must read: clinician original text wins over model-rewritten fields."""
    if not isinstance(case_context, dict):
        return {}
    source = sanitize_clinician_source(case_context.get(CLINICIAN_SOURCE_KEY))
    if not source:
        return case_context
    out = {key: value for key, value in case_context.items() if key != CLINICIAN_SOURCE_KEY}
    rewritten = {key: case_context.get(key) for key in SOURCE_KEYS if case_context.get(key) not in _EMPTY}
    previous = out.get(MODEL_PARSED_KEY) if isinstance(out.get(MODEL_PARSED_KEY), dict) else {}
    out[MODEL_PARSED_KEY] = {**previous, **rewritten}
    for key, value in source.items():
        out[key] = value
    return out
