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
# 版本: v1.3（2026-12-11, Round 3 Fix-3，審查 NEW-2）
#   - 「引用」高等級不夠：每一條主張（含摘要句與只有 topic 的意見）要被驗證器判定為 supported，而且
#     supporting_chunk_ids 裡至少一個是高等級 chunk（summarize_claim_verification 的 high_grade_ids）。
#   - 只有 topic、comment 為空的意見也算一條主張（evidence_basis 與 claim_specs 一致）。
#   - supported_chunk_ids_for()：顯示的證據等級改由「支持」該主張的 chunk 計算。
# 版本: v1.2（2026-12-11, Round 2 Fix-2）
#   - 審查 N4 / N1：best_ocebm_level / best_retrieval_grade 讓 pipeline 用 retrieval metadata 覆寫模型自報的
#     evidence_level / grade。
#   - 審查 N6：regex 備援再涵蓋「extrapolated from …」「head-to-head comparisons have not been performed」
#     「based on expert opinion (only)」「does not specifically address …」。
# 版本: v1.1（2026-12-11, Round 2）
#   - M5-3 / F7：綠燈要求「每一條」主張都引用到至少一個高等級 chunk（不再是整份回答有一個就夠）。
#   - M5-2 / F2：short_comment（摘要句）也是一條主張（kind=summary），引用範圍是所有被引用的 chunk。
#   - M5-3 / F8：驗證結果依 claim_index 對回（不再依位置）；supported 必須附 supporting_chunk_ids，
#     而且全部落在該主張自己引用的 chunk 裡，否則改判 unsupported。
#   - M5-7 / F6：拒答以結構化欄位 evidence_sufficiency 為主；regex 只當備援，並涵蓋常見改寫。
# ----------------------------------------------------------------------------------------------------

import re
from typing import Any

GREEN_SIX_S = frozenset({"System", "Summaries", "Syntheses"})
GREEN_OCEBM = frozenset({"Level_1", "Level_2"})

EVIDENCE_HIGH = "cited_high_grade"
EVIDENCE_PARTIAL = "cited_partially_high_grade"
EVIDENCE_LOW = "cited_low_grade"
EVIDENCE_NONE = "no_cited_evidence"

CLAIM_PASS = "pass"
CLAIM_FAIL = "fail"
CLAIM_ERROR = "error"
CLAIM_NOT_APPLICABLE = "not_applicable"
CLAIM_SUPPORT_PASS_THRESHOLD = 0.85
MAX_COMMENT_CLAIMS = 12
SUMMARY_CLAIM_KIND = "summary"
COMMENT_CLAIM_KIND = "comment"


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


_OCEBM_ORDER = ("Level_1", "Level_2", "Level_3", "Level_4", "Level_5")
_GRADE_ORDER = ("Grade_A", "Grade_B", "Grade_C")


def best_ocebm_level(chunks: list) -> str:
    """Strongest OCEBM level among the given retrieved chunks, read from retrieval metadata ("unknown" if none)."""
    levels = {_chunk_value(chunk, "ocebm_level") for chunk in chunks if isinstance(chunk, dict)}
    return next((level for level in _OCEBM_ORDER if level in levels), "unknown")


def best_retrieval_grade(chunks: list) -> str:
    """Strongest recommendation grade from retrieval metadata (grade_baseline A/B/C or Grade_X); else "unknown"."""
    grades = set()
    for chunk in chunks:
        if not isinstance(chunk, dict):
            continue
        raw = str(_chunk_value(chunk, "grade_baseline") or "").strip()
        grades.add(raw if raw in _GRADE_ORDER else f"Grade_{raw}" if raw in {"A", "B", "C"} else "unknown")
    return next((grade for grade in _GRADE_ORDER if grade in grades), "unknown")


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


def _comment_cited_ids(comment: dict) -> list[str]:
    sources = comment.get("sources") if isinstance(comment, dict) else None
    ids: list[str] = []
    for source in sources if isinstance(sources, list) else []:
        chunk_id = str(source.get("chunk_id") or "").strip() if isinstance(source, dict) else ""
        if chunk_id and chunk_id not in ids:
            ids.append(chunk_id)
    return ids


def comment_has_claim_text(comment: dict) -> bool:
    """A comment shows clinical text when either its comment or its topic heading is non-empty."""
    return isinstance(comment, dict) and bool(str(comment.get("comment") or "").strip()
                                              or str(comment.get("topic") or "").strip())


def evidence_basis(chunks: list, ebm_hits: dict) -> dict:
    """Describe the evidence that may decide the light: only cited, retrieved chunks count.

    M5-3: the answer is "cited_high_grade" only when EVERY clinical comment cites at least one retrieved
    high-grade chunk of its own. One strong chunk can no longer carry claims that cite only weak evidence.
    """
    safe_chunks = [chunk for chunk in chunks if isinstance(chunk, dict)] if isinstance(chunks, list) else []
    index = {str(chunk.get("chunk_id")): chunk for chunk in safe_chunks if chunk.get("chunk_id")}
    cited = cited_chunks(safe_chunks, ebm_hits)
    strong = [str(chunk.get("chunk_id")) for chunk in cited if is_high_grade_chunk(chunk)]
    comments = ebm_hits.get("rag_comments") if isinstance(ebm_hits, dict) else None
    weak_claims: list[int] = []
    for position, comment in enumerate(comments[:MAX_COMMENT_CLAIMS] if isinstance(comments, list) else []):
        # 審查 NEW-2：只有 topic 的意見也顯示給醫師，也是一條主張。
        if not isinstance(comment, dict) or not comment_has_claim_text(comment):
            continue
        own = [index[cid] for cid in _comment_cited_ids(comment) if cid in index]
        if not any(is_high_grade_chunk(chunk) for chunk in own):
            weak_claims.append(position)
    if not cited:
        status = EVIDENCE_NONE
    elif strong and not weak_claims:
        status = EVIDENCE_HIGH
    elif strong:
        status = EVIDENCE_PARTIAL
    else:
        status = EVIDENCE_LOW
    return {
        "status": status,
        "cited_chunk_ids": [str(chunk.get("chunk_id")) for chunk in cited],
        "high_grade_cited_chunk_ids": strong,
        "claims_without_high_grade_evidence": weak_claims,
        "uncited_retrieved_count": max(0, len(safe_chunks) - len(cited)),
    }


def claim_specs(ebm_hits: dict) -> list[dict]:
    """Every statement shown to the clinician that must be verified, with the chunk ids it may rely on.

    - one "comment" claim per rag_comment (claim_index = its position), limited to its own citations; the
      displayed topic heading is part of the claim text ("topic: comment");
    - one "summary" claim for a non-empty short_comment (M5-2), limited to all chunks the answer cites.
    The same list drives the claim_verify prompt and the verdict, so indices cannot drift apart.
    """
    if not isinstance(ebm_hits, dict):
        return []
    specs: list[dict] = []
    comments = ebm_hits.get("rag_comments")
    comments = comments[:MAX_COMMENT_CLAIMS] if isinstance(comments, list) else []
    for position, comment in enumerate(comments):
        if not isinstance(comment, dict):
            continue
        topic = str(comment.get("topic") or "").strip()
        text = str(comment.get("comment") or "")
        specs.append({
            "claim_index": position,
            "kind": COMMENT_CLAIM_KIND,
            "topic": topic,
            # 審查 N6：topic 也顯示給醫師，所以跟 comment 一起當成要驗證的主張文字。
            "claim": f"{topic}: {text}" if topic else text,
            "cited_chunk_ids": _comment_cited_ids(comment),
        })
    summary = str(ebm_hits.get("short_comment") or "").strip()
    if specs and summary:
        specs.append({
            "claim_index": len(comments),
            "kind": SUMMARY_CLAIM_KIND,
            "topic": "summary",
            "claim": summary,
            "cited_chunk_ids": cited_chunk_ids(ebm_hits),
        })
    return specs


# 與 llmebm/app/medpilot.py 的守衛同一套語意（各服務獨立部署，不跨服務 import）。
# M5-7（審查 F6）：這個 regex 現在只是「備援」；主要依據是模型結構化輸出的 evidence_sufficiency
# （evidence_sufficiency_status）。備援仍然擴充到審查列出的常見改寫：little / limited / scarce /
# sparse direct evidence、直接 data/studies/trials、「evidence directly addressing … is lacking」、
# 「no randomized trials have examined …」、中文「證據不足以…」「沒有相關的隨機對照試驗」。
# 判斷刻意偏嚴：誤判只是少一個綠燈，漏判則會把模型自己說沒證據的回答顯示成綠燈。
_ABSENCE = (r"lack(?:s|ing|ed)?|insufficient|inadequate|absence|absent|unavailable|missing|scarce|sparse|"
            r"limited|little|few|weak|minimal|not\s+available|not\s+established|unclear|uncertain")
_LINK = r"is|are|was|were|remains?|remained|appears?|seems?|has\s+been|have\s+been"
_DIRECT_NOUN = r"(?:evidence|data|studies|trials|research|literature)"
_TRIAL = r"(?:randomi[sz]ed\s+(?:controlled\s+)?trials?|controlled\s+trials?|rcts?|clinical\s+trials?|trials?|studies)"
_EXAMINED = r"(?:examined|evaluated|addressed|assessed|investigated|tested|compared|studied|looked\s+at)"
_NO_DIRECT_EVIDENCE_RE = re.compile(
    rf"(?:{_ABSENCE})(?:\s+[A-Za-z]+){{0,2}}\s+direct(?:ly)?\s+{_DIRECT_NOUN}"
    rf"|\bno(?:\s+[A-Za-z]+){{0,1}}\s+direct\s+{_DIRECT_NOUN}"
    rf"|direct\s+{_DIRECT_NOUN}(?:\s+[A-Za-z]+){{0,3}}\s+(?:{_LINK})\s+(?:[A-Za-z]+\s+){{0,1}}(?:{_ABSENCE})"
    rf"|{_DIRECT_NOUN}\s+directly\s+(?:addressing|supporting|examining|answering|relevant\s+to)(?:\s+[A-Za-z]+){{0,4}}\s+(?:{_LINK})\s+(?:[A-Za-z]+\s+){{0,1}}(?:{_ABSENCE})"
    rf"|\bno\s+(?:[A-Za-z\-]+\s+){{0,2}}{_TRIAL}\s+(?:have\s+|has\s+)?(?:been\s+)?{_EXAMINED}"
    rf"|\b(?:there\s+(?:are|is)\s+)?no\s+(?:[A-Za-z\-]+\s+){{0,2}}{_TRIAL}\s+(?:on|of|for|in|about|addressing)\b"
    r"|(?:缺乏|缺少|沒有|没有|無|无|尚無|尚无|未有)[^。；;\n]{0,8}直接(?:證據|证据|研究|資料|资料)"
    r"|直接(?:證據|证据|研究|資料|资料)[^。；;\n]{0,8}(?:不足|缺乏|缺少|闕如|阙如|不存在|有限|很少|稀少)"
    r"|(?:證據|证据)[^。；;\n]{0,4}(?:不足|缺乏|有限|薄弱|不夠|不够)"
    r"|(?:沒有|没有|缺乏|尚無|尚无|未有|無|无)[^。；;\n]{0,10}(?:隨機|随机)?(?:對照|对照)?(?:試驗|试验|研究)"
    # Round 2 Fix-2（審查 N6）：間接證據與專家意見的常見說法。
    r"|\bextrapolat(?:ed|es|ing|ion)\s+(?:from|to)\b"
    r"|\bhead[-\s]to[-\s]head\s+(?:comparisons?|trials?|studies|data)(?:\s+[A-Za-z]+){0,3}\s+(?:have|has|were|was|are|is)\s+(?:not|never)\b"
    r"|\bno\s+head[-\s]to[-\s]head\b"
    r"|\b(?:based|relies|relying|rests|resting)\s+(?:only\s+|solely\s+|mainly\s+|largely\s+|primarily\s+)?on\s+expert\s+opinion"
    r"|\bexpert\s+opinion\s+(?:only|alone)\b"
    r"|\bdoes\s+not\s+(?:specifically\s+|directly\s+)?address(?:\s+[A-Za-z]+){0,2}\s+(?:population|patients?|group|setting|question)"
    r"|(?:外推|專家意見|专家意见)",
    re.IGNORECASE,
)

EVIDENCE_SUFFICIENT = "sufficient"
EVIDENCE_SUFFICIENCY_VALUES = frozenset({"sufficient", "limited", "insufficient", "none"})
EVIDENCE_SUFFICIENCY_MISSING = "missing"


def evidence_sufficiency_status(ebm_hits: dict) -> str:
    """The model's structured self-assessment (primary refusal signal, M5-7). Unknown or absent -> "missing"."""
    value = ebm_hits.get("evidence_sufficiency") if isinstance(ebm_hits, dict) else None
    text = str(value or "").strip().lower()
    return text if text in EVIDENCE_SUFFICIENCY_VALUES else EVIDENCE_SUFFICIENCY_MISSING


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
    return len(claim_specs(ebm_hits))


def _supporting_ids(item: dict) -> list[str]:
    support_ids = item.get("supporting_chunk_ids")
    ids: list[str] = []
    for value in support_ids if isinstance(support_ids, list) else []:
        text = str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
        if text and text not in ids:
            ids.append(text)
    return ids


def _label_for(item: dict, spec: dict | None) -> tuple[str, str | None]:
    """Return (label, reason). "supported" survives only with in-scope supporting_chunk_ids."""
    label = str(item.get("support") or "not_enough_evidence").strip().lower()
    if label != "supported" or spec is None:
        return label, None
    ids = set(_supporting_ids(item))
    if not ids:
        return "unsupported", "supporting_chunk_ids_missing"
    if not ids.issubset(set(spec.get("cited_chunk_ids") or [])):
        return "unsupported", "support_outside_cited_chunks"
    return label, None


def high_grade_chunk_ids(chunks: list) -> set[str]:
    """Ids of retrieved chunks whose retrieval metadata is high grade (never model-reported levels)."""
    return {str(chunk.get("chunk_id")) for chunk in (chunks if isinstance(chunks, list) else [])
            if isinstance(chunk, dict) and chunk.get("chunk_id") and is_high_grade_chunk(chunk)}


def summarize_claim_verification(raw: Any, expected: Any, high_grade_ids: set | None = None) -> dict:
    """Turn a claim_verify task result into a verdict, recomputed from per-claim labels.

    expected is the claim_specs() list (or, for legacy callers, a claim count without citation scopes).
    The verifier's own aggregate fields (overall_claim_support, unsupported_claim_count) are model output and
    are ignored: pass needs every claim labelled "supported" (matched by claim_index, with supporting chunks
    inside that claim's own citations) and no contradiction. Anything that is not a clean "ok" result is an
    error, which never yields green.
    """
    specs = expected if isinstance(expected, list) else None
    expected_claims = len(specs) if specs is not None else int(expected or 0)
    if expected_claims <= 0:
        return {"verdict": CLAIM_NOT_APPLICABLE, "claim_count": 0, "supported_claim_count": 0,
                "unsupported_claim_count": 0, "contradiction_count": 0, "overall_claim_support": 0.0}
    if not isinstance(raw, dict) or raw.get("status") != "ok" or not isinstance(raw.get("claims"), list):
        error = raw.get("error") if isinstance(raw, dict) else None
        return {"verdict": CLAIM_ERROR, "status": (raw or {}).get("status") if isinstance(raw, dict) else "failed",
                "error": str(error or "claim verifier returned no usable result")[:200],
                "claim_count": expected_claims, "supported_claim_count": 0,
                "unsupported_claim_count": expected_claims, "contradiction_count": 0, "overall_claim_support": 0.0}
    indices = [spec["claim_index"] for spec in specs] if specs is not None else list(range(expected_claims))
    by_index: dict[int, dict] = {}
    duplicated: set[int] = set()
    for item in raw["claims"]:
        if not isinstance(item, dict):
            continue
        claim_index = item.get("claim_index")
        if isinstance(claim_index, bool) or not isinstance(claim_index, int):
            continue
        if claim_index in by_index:
            duplicated.add(claim_index)
        by_index[claim_index] = item
    labels: list[str] = []
    reasons: dict[str, str] = {}
    supporting: list[list[str]] = []
    for position, claim_index in enumerate(indices):
        spec = specs[position] if specs is not None else None
        if claim_index in duplicated:
            label, reason = "not_enough_evidence", "duplicate_claim_index"
        elif claim_index not in by_index:
            label, reason = "not_enough_evidence", "claim_missing_from_verifier"
        else:
            label, reason = _label_for(by_index[claim_index], spec)
        labels.append(label)
        # 審查 NEW-2：只有「supported 且在自己引用範圍內」的 supporting ids 才留下；其他一律空。
        supporting.append(_supporting_ids(by_index[claim_index]) if label == "supported" and spec is not None else [])
        if reason:
            reasons[str(claim_index)] = reason
    supported = sum(1 for label in labels if label == "supported")
    contradicted = sum(1 for label in labels if label == "contradicted")
    overall = supported / expected_claims
    passed = supported == expected_claims and contradicted == 0 and overall >= CLAIM_SUPPORT_PASS_THRESHOLD
    summary_label = None
    summary_supporting: list[str] = []
    if specs is not None:
        for position, spec in enumerate(specs):
            if spec.get("kind") == SUMMARY_CLAIM_KIND:
                summary_label = labels[position]
                summary_supporting = supporting[position]
    strong = set(high_grade_ids or ())
    # 審查 NEW-2：每一條主張（含摘要句）都要被至少一個高等級 chunk「支持」，不是只要「引用」。
    without_high_grade = [claim_index for claim_index, ids in zip(indices, supporting) if not strong.intersection(ids)]
    return {
        "verdict": CLAIM_PASS if passed else CLAIM_FAIL,
        "status": "ok",
        "claim_count": expected_claims,
        "supported_claim_count": supported,
        "unsupported_claim_count": expected_claims - supported,
        "contradiction_count": contradicted,
        "overall_claim_support": round(overall, 4),
        "claim_labels": labels,
        "claim_indices": indices,
        "label_reasons": reasons,
        "summary_claim_label": summary_label,
        "summary_verified": (summary_label == "supported") if summary_label is not None else None,
        "claim_supporting_chunk_ids": supporting,
        "summary_supporting_chunk_ids": summary_supporting,
        "claims_without_high_grade_support": without_high_grade,
        "every_claim_supported_by_high_grade": bool(indices) and not without_high_grade,
    }
