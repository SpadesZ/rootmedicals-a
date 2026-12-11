# 模組定位: Core4「燈號只看被引用的證據」與 production claim 驗證閘門（Phase 4 M4-2 / M4-3）。
# 主要責任:
#   1. 從 rag_comments[].sources 取出真正被引用、且存在於本次 retrieval 的 chunk（cited evidence）。
#   2. 證據等級只用被引用 chunk 在 retrieval 端的 metadata（six_s_level / ocebm_level）計算，
#      不採信模型在 sources 或 rag_comments 裡自報的等級。
#   3. 偵測模型自己說「缺乏直接證據」的回答，這類回答不得是綠燈。
#   4. 把 claim_verify 的逐條結果重新彙整成可判定的 verdict；不採信模型自報的彙總分數。
# 呼叫來源: core4_ragging/traffic_light.apply_traffic_light 與 core4_ragging/pipeline.run_query。
# 輸入契約: chunks 是本次 retrieval hits；ebm_hits 已經過 schema/source validation 與 C-ref 對回。
# 輸出契約: 純函式，回傳 dict/list/bool；不呼叫模型、不寫資料庫。
# 安全邊界: 只能讓燈號「降級」；任何判斷不明確（沒有引用、metadata 缺漏、驗證器錯誤）一律視為不足。
# 維護提醒: 綠燈門檻（GREEN_SIX_S / GREEN_OCEBM）與 prompts.py 規則 7 的文字必須一致。
# ----------------------------------------------------------------------------------------------------

import re
from typing import Any

GREEN_SIX_S = frozenset({"System", "Summaries", "Syntheses"})
GREEN_OCEBM = frozenset({"Level_1", "Level_2"})

EVIDENCE_HIGH = "cited_high_grade"
EVIDENCE_LOW = "cited_low_grade"
EVIDENCE_NONE = "no_cited_evidence"

CLAIM_PASS = "pass"
CLAIM_FAIL = "fail"
CLAIM_ERROR = "error"
CLAIM_NOT_APPLICABLE = "not_applicable"
CLAIM_SUPPORT_PASS_THRESHOLD = 0.85


def _chunk_value(chunk: dict, key: str) -> Any:
    value = chunk.get(key)
    if value not in (None, "", "unknown"):
        return value
    payload = chunk.get("payload")
    if isinstance(payload, dict):
        return payload.get(key)
    return None


def is_high_grade_chunk(chunk: dict) -> bool:
    if not isinstance(chunk, dict):
        return False
    return _chunk_value(chunk, "six_s_level") in GREEN_SIX_S or _chunk_value(chunk, "ocebm_level") in GREEN_OCEBM


def cited_chunk_ids(ebm_hits: dict) -> list[str]:
    """Ordered, de-duplicated chunk ids cited by any rag_comment."""
    comments = ebm_hits.get("rag_comments") if isinstance(ebm_hits, dict) else None
    if not isinstance(comments, list):
        return []
    seen: list[str] = []
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        sources = comment.get("sources")
        if not isinstance(sources, list):
            continue
        for source in sources:
            if not isinstance(source, dict):
                continue
            chunk_id = str(source.get("chunk_id") or "").strip()
            if chunk_id and chunk_id not in seen:
                seen.append(chunk_id)
    return seen


def cited_chunks(chunks: list, ebm_hits: dict) -> list[dict]:
    """Retrieved chunks that the answer actually cites. Unknown ids are dropped, never guessed."""
    index = {
        str(chunk.get("chunk_id")): chunk
        for chunk in (chunks if isinstance(chunks, list) else [])
        if isinstance(chunk, dict) and chunk.get("chunk_id")
    }
    return [index[chunk_id] for chunk_id in cited_chunk_ids(ebm_hits) if chunk_id in index]


def evidence_basis(chunks: list, ebm_hits: dict) -> dict:
    """Describe the evidence that may decide the light: only cited, retrieved chunks count."""
    safe_chunks = [chunk for chunk in chunks if isinstance(chunk, dict)] if isinstance(chunks, list) else []
    cited = cited_chunks(safe_chunks, ebm_hits)
    strong = [str(chunk.get("chunk_id")) for chunk in cited if is_high_grade_chunk(chunk)]
    if not cited:
        status = EVIDENCE_NONE
    elif strong:
        status = EVIDENCE_HIGH
    else:
        status = EVIDENCE_LOW
    return {
        "status": status,
        "cited_chunk_ids": [str(chunk.get("chunk_id")) for chunk in cited],
        "high_grade_cited_chunk_ids": strong,
        "uncited_retrieved_count": max(0, len(safe_chunks) - len(cited)),
    }


# 與 llmebm/app/medpilot.py 的守衛同一套語意（各服務獨立部署，不跨服務 import）。
# 判斷刻意偏嚴：誤判只是少一個綠燈，漏判則會把模型自己說沒證據的回答顯示成綠燈。
_ABSENCE = r"lack(?:s|ing|ed)?|insufficient|absence|absent|unavailable|missing"
_LINK = r"is|are|was|were|remains?|appears?|seems?"
_NO_DIRECT_EVIDENCE_RE = re.compile(
    rf"(?:{_ABSENCE})(?:\s+[A-Za-z]+){{0,2}}\s+direct\s+evidence"
    rf"|\bno(?:\s+[A-Za-z]+){{0,1}}\s+direct\s+evidence"
    rf"|direct\s+evidence(?:\s+[A-Za-z]+){{0,3}}\s+(?:{_LINK})\s+(?:[A-Za-z]+\s+){{0,1}}(?:{_ABSENCE})"
    r"|(?:缺乏|缺少|沒有|没有|無|无)[^。；;\n]{0,8}直接(?:證據|证据)"
    r"|直接(?:證據|证据)[^。；;\n]{0,8}(?:不足|缺乏|缺少|闕如|阙如|不存在)",
    re.IGNORECASE,
)


def reports_no_direct_evidence(ebm_hits: dict) -> bool:
    if not isinstance(ebm_hits, dict):
        return False
    texts = [str(ebm_hits.get("short_comment") or "")]
    comments = ebm_hits.get("rag_comments")
    if isinstance(comments, list):
        for comment in comments:
            if isinstance(comment, dict):
                texts.append(str(comment.get("comment") or ""))
    normalized = " ".join(" ".join(texts).split())
    return bool(_NO_DIRECT_EVIDENCE_RE.search(normalized))


def claim_count(ebm_hits: dict) -> int:
    comments = ebm_hits.get("rag_comments") if isinstance(ebm_hits, dict) else None
    if not isinstance(comments, list):
        return 0
    return sum(1 for comment in comments[:12] if isinstance(comment, dict))


def summarize_claim_verification(raw: Any, expected_claims: int) -> dict:
    """Turn a claim_verify task result into a verdict, recomputed from per-claim labels.

    The verifier's own aggregate fields (overall_claim_support, unsupported_claim_count) are
    model output and are ignored: pass needs every claim labelled "supported" and no contradiction.
    Anything else that is not a clean "ok" result is an error, which never yields green.
    """
    if expected_claims <= 0:
        return {"verdict": CLAIM_NOT_APPLICABLE, "claim_count": 0, "supported_claim_count": 0,
                "unsupported_claim_count": 0, "contradiction_count": 0, "overall_claim_support": 0.0}
    if not isinstance(raw, dict) or raw.get("status") != "ok" or not isinstance(raw.get("claims"), list):
        error = raw.get("error") if isinstance(raw, dict) else None
        return {"verdict": CLAIM_ERROR, "status": (raw or {}).get("status") if isinstance(raw, dict) else "failed",
                "error": str(error or "claim verifier returned no usable result")[:200],
                "claim_count": expected_claims, "supported_claim_count": 0,
                "unsupported_claim_count": expected_claims, "contradiction_count": 0, "overall_claim_support": 0.0}
    labels = []
    for index in range(expected_claims):
        item = raw["claims"][index] if index < len(raw["claims"]) and isinstance(raw["claims"][index], dict) else {}
        labels.append(str(item.get("support") or "not_enough_evidence").strip().lower())
    supported = sum(1 for label in labels if label == "supported")
    contradicted = sum(1 for label in labels if label == "contradicted")
    overall = supported / expected_claims
    passed = supported == expected_claims and contradicted == 0 and overall >= CLAIM_SUPPORT_PASS_THRESHOLD
    return {
        "verdict": CLAIM_PASS if passed else CLAIM_FAIL,
        "status": "ok",
        "claim_count": expected_claims,
        "supported_claim_count": supported,
        "unsupported_claim_count": expected_claims - supported,
        "contradiction_count": contradicted,
        "overall_claim_support": round(overall, 4),
        "claim_labels": labels,
    }
