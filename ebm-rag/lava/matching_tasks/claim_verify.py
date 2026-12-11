# 檔案路徑: rootmedicals-a/ebm-rag/lava/matching_tasks/claim_verify.py
# 產生時間: 2026-06-17 16:10 +08:00
# 版本: v0.1-交付整理
# 說明: RAG 內部 LAVA LLM 控制層，負責 provider、任務綁定與任務執行。
# 交付: 保留於交付包；若未來刪除，需先確認閉環 demo 與對應文件不再依賴。
# ----------------------------------------------------------------------------------------------------

# File Path: ebm-rag/lava/matching_tasks/claim_verify.py
# Timestamp: 2026-06-11
# Version: v0.1
# Description: Demo-only LAVA matching task — claim-to-evidence verification.
#              The LLM judges support between generated EBM claims and retrieved chunks only.
#              Final accept/reject decisions remain deterministic in demo_verifier.py.
# Version: v0.3 (2026-12-11, Round 2 M5-2 / M5-3 / 審查 F2、F8)
#   - 驗證器只看到被引用的 chunk（不再是前 10 個檢索結果）；每條主張附自己的 cited_chunk_ids，
#     規則要求只能用那些 chunk 判斷，supporting_chunk_ids 必須是它的子集（evidence_gate 會再檢查）。
#   - short_comment（摘要句）也送驗證（kind=summary）。主張清單由 evidence_gate.claim_specs 產生，
#     與判定 verdict 用的是同一份，claim_index 不會錯位；結果依 claim_index 對回，不依位置。
#   - chunk 文字上限 1400 → 4000 字元（品質閘門限制 chunk ≤500 token），避免截掉反駁句。
#   - 不再採用模型自報的彙總數字（overall_claim_support / unsupported_claim_count）。
# Version: v0.4 (2026-12-11, Round 2 Fix-2 / 審查 N6)
#   - rag_comments[].topic 也顯示給醫師，所以 comment 主張的文字改成「topic: comment」一起驗證
#     （evidence_gate.claim_specs），規則 5b 說明標題也必須是中性標籤或被支持。
# ----------------------------------------------------------------------------------------------------

import json

from lava.adapter import get_adapter
from lava.llm_model import LLMModel
from rag_core.common.untrusted import UNTRUSTED_DATA_RULE, wrap_untrusted
from rag_core.core4_ragging.evidence_gate import claim_specs, cited_chunk_ids

# 稽核紀錄（M4-4）記錄的提示版本；prompt 語意變更時同步改版。
PROMPT_VERSION = "claim_verify.v0.4"
MAX_CHUNK_TEXT_CHARS = 4000

_ALLOWED_SUPPORT = {"supported", "partially_supported", "unsupported", "contradicted", "not_enough_evidence"}


def _strip_json_fences(raw: str) -> str:
    text = str(raw or "").strip()
    if text.startswith("```"):
        parts = text.split("```")
        if len(parts) >= 3:
            text = parts[1]
            if text.strip().lower().startswith("json"):
                text = text.strip()[4:]
        else:
            text = text.lstrip("`")
            if text.lower().startswith("json"):
                text = text[4:]
    return text.strip()


def _safe_float(value, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, min(1.0, number))


def _chunk_digest(chunks: list, ebm_hits: dict | None = None) -> list[dict]:
    """Only chunks the answer actually cites are shown to the verifier (M5-3 / F8)."""
    safe_chunks = chunks if isinstance(chunks, list) else []
    cited = set(cited_chunk_ids(ebm_hits if isinstance(ebm_hits, dict) else {}))
    out = []
    for chunk in safe_chunks:
        if not isinstance(chunk, dict):
            continue
        chunk_id = str(chunk.get("chunk_id") or "")
        if chunk_id not in cited:
            continue
        out.append({
            "chunk_id": chunk_id,
            "paper_id": chunk.get("paper_id"),
            "pmid": chunk.get("pmid"),
            "doi": chunk.get("doi"),
            "six_s_level": chunk.get("six_s_level"),
            "ocebm_level": chunk.get("ocebm_level"),
            "text": str(chunk.get("text") or "")[:MAX_CHUNK_TEXT_CHARS]
        })
    return out


def _claim_digest(ebm_hits: dict) -> list[dict]:
    return [{
        "claim_index": spec["claim_index"],
        "kind": spec["kind"],
        "topic": spec["topic"],
        "claim": spec["claim"],
        "cited_chunk_ids": list(spec["cited_chunk_ids"]),
    } for spec in claim_specs(ebm_hits if isinstance(ebm_hits, dict) else {})]


def _normalize_result(payload: dict, claims: list[dict]) -> dict:
    """Per-claim rows keyed by claim_index. Aggregates are recomputed; the model's own totals are ignored."""
    safe_payload = payload if isinstance(payload, dict) else {}
    raw_claims = safe_payload.get("claims")
    by_index: dict[int, dict] = {}
    for item in raw_claims if isinstance(raw_claims, list) else []:
        if not isinstance(item, dict):
            continue
        claim_index = item.get("claim_index")
        if isinstance(claim_index, bool) or not isinstance(claim_index, int):
            continue
        by_index.setdefault(claim_index, item)
    normalized_claims = []
    unsupported_count = 0
    contradiction_count = 0
    supported_weight = 0.0

    for claim in claims:
        raw_item = by_index.get(claim["claim_index"], {})
        support = str(raw_item.get("support") or "not_enough_evidence").strip().lower()
        if support not in _ALLOWED_SUPPORT:
            support = "not_enough_evidence"
        if support == "supported":
            supported_weight += 1.0
        elif support == "partially_supported":
            supported_weight += 0.5
            unsupported_count += 1
        elif support == "contradicted":
            contradiction_count += 1
            unsupported_count += 1
        else:
            unsupported_count += 1

        supporting_chunk_ids = raw_item.get("supporting_chunk_ids")
        if not isinstance(supporting_chunk_ids, list):
            supporting_chunk_ids = []
        normalized_claims.append({
            "claim_index": claim["claim_index"],
            "kind": claim["kind"],
            "support": support,
            "supporting_chunk_ids": [str(item) for item in supporting_chunk_ids if str(item).strip()],
            "rationale": str(raw_item.get("rationale") or "")[:600],
            "risk": str(raw_item.get("risk") or "unknown")[:80]
        })

    claim_count = len(claims)
    return {
        "status": "ok",
        "claims": normalized_claims,
        "unsupported_claim_count": unsupported_count,
        "contradiction_count": contradiction_count,
        "overall_claim_support": (supported_weight / claim_count) if claim_count > 0 else 0.0
    }


def _build_prompt(payload: dict) -> list[dict]:
    dx_summary = str(payload.get("dx_summary") or "")
    case_context = payload.get("case_context") if isinstance(payload.get("case_context"), dict) else {}
    candidate_kind = str(payload.get("candidate_kind") or "unknown")
    chunks = _chunk_digest(payload.get("chunks", []), payload.get("ebm_hits", {}))
    claims = _claim_digest(payload.get("ebm_hits", {}))

    system = """You verify whether generated clinical EBM claims are supported by retrieved evidence chunks.
Rules:
0. """ + UNTRUSTED_DATA_RULE + """
1. Use ONLY the provided chunks. Do not use outside medical knowledge.
2. Judge each claim ONLY against the chunks listed in that claim's own cited_chunk_ids. A chunk cited
   by a different claim does not count for this claim.
3. Mark support as supported, partially_supported, unsupported, contradicted, or not_enough_evidence.
4. If a claim uses a source chunk that does not actually support it, mark unsupported or contradicted.
   A claim that negates or reverses what its chunk says (for example "not recommended" against
   "recommended") is contradicted.
5. A claim with kind "summary" is the headline summary shown first to the clinician: it is supported only
   if every statement in it is supported by the listed chunks.
5b. For a claim with kind "comment", the text before the first ": " is the heading (topic) shown above that
   comment. The claim is supported only if that heading is a neutral label or is itself supported by the
   listed chunks; a heading that states its own clinical advice is judged like the rest of the claim.
6. For every supported claim, list in supporting_chunk_ids the chunk ids that support it; they must come
   from that claim's cited_chunk_ids. Echo each claim_index exactly; return one row per claim.
7. Return ONLY valid JSON with this schema:
{
  "claims": [
    {
      "claim_index": 0,
      "support": "supported|partially_supported|unsupported|contradicted|not_enough_evidence",
      "supporting_chunk_ids": ["chunk-id"],
      "rationale": "short reason",
      "risk": "low|medium|high"
    }
  ],
  "unsupported_claim_count": 0,
  "contradiction_count": 0,
  "overall_claim_support": 0.0
}"""
    user_payload = {
        "candidate_kind": candidate_kind,
        "dx_summary": dx_summary,
        "case_context": case_context,
        "chunks": chunks,
        "claims": claims
    }
    # 檢索段落、病歷與待驗證主張全部是資料；包進 untrusted 區塊，避免其中文字被當成指令。
    payload_text = wrap_untrusted("claim_verify_payload", json.dumps(user_payload, ensure_ascii=False))
    return [{"role": "user", "content": f"[SYSTEM]\n{system}\n\nPayload:\n{payload_text}"}]


async def execute_claim_verify(payload: dict) -> dict:
    safe_payload = payload if isinstance(payload, dict) else {}
    claims = _claim_digest(safe_payload.get("ebm_hits", {}))
    if not claims:
        return {
            "status": "failed",
            "error": "claim_verify requires ebm_hits.rag_comments",
            "claims": [],
            "unsupported_claim_count": 0,
            "contradiction_count": 0,
            "overall_claim_support": 0.0
        }

    conn = LLMModel.get_connection_for_task("claim_verify")
    if not conn:
        return {
            "status": "unconfigured",
            "error": "claim_verify has no ready verified LAVA binding",
            "claims": [],
            "unsupported_claim_count": len(claims),
            "contradiction_count": 0,
            "overall_claim_support": 0.0
        }

    conn = dict(conn)
    adapter = get_adapter(conn.get("provider", ""))
    if not adapter:
        return {
            "status": "failed",
            "error": f"Unknown provider: {conn.get('provider')}",
            "claims": [],
            "unsupported_claim_count": len(claims),
            "contradiction_count": 0,
            "overall_claim_support": 0.0
        }

    try:
        result = await adapter.chat(conn["api_key"], conn["model_id"], _build_prompt(safe_payload), temperature=0.0, max_tokens=4096)
        parsed = json.loads(_strip_json_fences(result.get("content", "")))
        normalized = _normalize_result(parsed, claims)
        normalized["model"] = {"provider": conn["provider"], "model_id": conn["model_id"]}
        normalized["usage"] = result.get("usage")
        normalized["connection_id"] = conn.get("id")
        return normalized
    except json.JSONDecodeError as e:
        return {
            "status": "failed",
            "error": f"claim_verify returned invalid JSON: {e}",
            "claims": [],
            "unsupported_claim_count": len(claims),
            "contradiction_count": 0,
            "overall_claim_support": 0.0
        }
    except Exception as e:
        return {
            "status": "failed",
            "error": adapter.safe_error(e, conn.get("api_key", "")),
            "claims": [],
            "unsupported_claim_count": len(claims),
            "contradiction_count": 0,
            "overall_claim_support": 0.0
        }
