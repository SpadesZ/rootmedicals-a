# 模組定位: ebm-rag 生成模型輸出的信任邊界（Round 2 審查 N1 / N2 / N3）。
# 主要責任:
#   1. 把 ebm_generate / synthetic_ebm_candidate 回來的 JSON 物件，依「模型欄位白名單」複製成新的 dict；
#      其餘所有 key（_production_gates_done、claim_verify、short_comment_claim_support、summary、
#      display_mode、evidence_basis、icd_gate、demo_*、status、retrieval、model ...）一律丟掉。
#   2. 模型寫的 warnings 一律改成固定的 model_reported_warning（只留訊息文字），
#      模型不能藉由 warning code 冒充 pipeline 的控制訊號（例如 demo_synthetic_candidate_rejected）。
#   3. 純量欄位若是物件/陣列就換成 None，讓既有的 schema 驗證把它當格式錯誤拒絕，而不是信任巢狀內容。
# 呼叫來源: rag_core.core4_ragging.pipeline（主要防線）與 lava.matching_tasks.ebm_generate（第二道）。
# 輸出契約: 只含 MODEL_FIELDS 的新 dict；不改動輸入物件。
# 維護提醒:
#   - 這裡是「模型可以說什麼」的唯一清單。要讓模型多回一個欄位，先確認 pipeline 與 llmxx-server / Medpilot
#     沒有任何地方把那個欄位當成控制狀態或判決，再加進白名單。
#   - pipeline 的控制狀態（gates 是否跑過、驗證器原始結果、demo 種類）只放在 pipeline 區域變數，
#     不放進模型寫過的 dict。
# 版本: v1.1（2026-12-11, Round 3 Fix-3，審查 NEW-4）：模型寫的 warning 文字不再保留；每則改成固定文字
#   （MODEL_WARNING_MESSAGE），pipeline 最後把它們排在系統警示之後。
# 前版: v1.0（2026-12-11, Round 2 Fix-2）
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

from typing import Any

MODEL_FIELDS = (
    "light_color",
    "llmaaj_score",
    "evidence_sufficiency",
    "short_comment",
    "rag_comments",
    "alternatives",
    "warnings",
)
COMMENT_FIELDS = ("topic", "comment", "evidence_level", "grade", "sources")
SOURCE_FIELDS = ("chunk_id", "pmid", "doi", "score")
ALTERNATIVE_FIELDS = ("text", "name", "option", "comment", "sources")
MODEL_WARNING_CODE = "model_reported_warning"
MAX_WARNING_MESSAGE_CHARS = 500

_SCALAR_TYPES = (str, int, float, bool, type(None))


def _scalar(value: Any) -> Any:
    """Keep plain scalars; an object or list where a scalar is expected becomes None (schema validation rejects it)."""
    return value if isinstance(value, _SCALAR_TYPES) else None


def _filtered(item: Any, fields: tuple[str, ...], nested: dict[str, tuple[str, ...]] | None = None) -> Any:
    if not isinstance(item, dict):
        # Wrong shape is kept as a bare scalar (or None) so validation reports it; nested containers are not trusted.
        return _scalar(item)
    out: dict[str, Any] = {}
    for key in fields:
        if key not in item:
            continue
        value = item[key]
        if nested and key in nested:
            out[key] = [_filtered(entry, nested[key]) for entry in value] if isinstance(value, list) else _scalar(value)
        else:
            out[key] = _scalar(value)
    return out


MODEL_WARNING_MESSAGE = "The generator model reported a caveat; model-written text is not verified and is not shown."


def _model_warning(_item: Any) -> dict:
    # 審查 NEW-4：模型寫的文字（例如「verified high-grade…」）未經驗證，不能顯示給醫師；只留固定文字與代碼。
    return {"code": MODEL_WARNING_CODE, "message": MODEL_WARNING_MESSAGE}


def sanitize_generation_output(raw: Any) -> dict:
    """Return a NEW dict holding only the fields the generator model is allowed to write.

    Anything else the model emitted (private pipeline flags, verifier verdicts, display modes, demo markers,
    evidence bases, ICD gates, ...) is dropped, so it can never be read back as pipeline control state.
    """
    if not isinstance(raw, dict):
        return {}
    out: dict[str, Any] = {}
    for key in MODEL_FIELDS:
        if key not in raw:
            continue
        value = raw[key]
        if key == "rag_comments":
            out[key] = ([_filtered(item, COMMENT_FIELDS, {"sources": SOURCE_FIELDS}) for item in value]
                        if isinstance(value, list) else _scalar(value))
        elif key == "alternatives":
            out[key] = ([_filtered(item, ALTERNATIVE_FIELDS, {"sources": SOURCE_FIELDS}) for item in value]
                        if isinstance(value, list) else _scalar(value))
        elif key == "warnings":
            out[key] = [_model_warning(item) for item in value] if isinstance(value, list) else _scalar(value)
        else:
            out[key] = _scalar(value)
    return out
