# 檔案路徑: rootmedicals-a/ebm-rag/rag_core/core4_ragging/pipeline.py
# 產生時間: 2026-06-17 16:10 +08:00
# 版本: v0.5-每條主張要被高等級 chunk「支持」，顯示等級改由支持的 chunk 計算（Round 3 Fix-3，審查 NEW-2）
# 前版: v0.4-模型輸出不能當控制狀態（Round 2 Fix-2）
# 說明: RAG Core4 查詢/驗證層，負責 retrieval、EBM 生成、ICD gate 與安全燈號。
# 交付: 保留於交付包；若未來刪除，需先確認閉環 demo 與對應文件不再依賴。
# 維護筆記:
#   - production live RAG 不在這裡被自動升級；只有使用者明確開啟 demo_synthetic_fallback 時，
#     並且 verifier、ICD gate、來源追溯都通過，才允許 synthetic candidate 顯示 green。
#   - llmxx-server final gate 只做保守降級，所以本檔必須把 RAG 自己確認過的燈號說清楚。
# ----------------------------------------------------------------------------------------------------

# File Path: ebm-rag/rag_core/core4_ragging/pipeline.py
# Timestamp: 2026-06-17 14:45 +08:00
# Version: v2.0
# Description: Core4 RAG Pipeline 入口。
#              retrieve → local calculators → ebm_generate → always-on traffic_light hard rules → retrieval_log。
#              檢索失敗、schema/source validation 失敗時回傳 not_evaluable，避免醫療查詢誤用。
#              v1.1: Apply traffic-light gates, including ICD gate, to empty or
#              not-ready retrieval baselines before returning.
#              v1.2: In explicit demo fallback mode, allow verifier-pass output
#              to become green/evidence-backed after source validation.
#              v1.3 (2026-12-11, Phase 4):
#              - M4-2: 缺 llmaaj_score 時不再用模型自報燈號反推分數；模型的燈號與分數只能
#                當「上限」（只降不升），綠燈另外必須有被引用的高等級證據（traffic_light）。
#              - M4-3: claim_verify 進入 production 路徑；逐條主張都 supported 才可能綠燈，
#                驗證器錯誤/未設定一律 fail closed（不綠）。模型自稱缺直接證據的回答不綠；
#                沒附來源的 alternatives 不輸出。
#              v2.0 (2026-12-11, Round 3 Fix-3 / 審查 NEW-2): 每條 rag_comment（含只有 topic 的）與摘要句都要被
#                驗證器判定 supported，且 supporting_chunk_ids 含高等級 chunk，否則不綠
#                （claim_not_supported_by_high_grade_evidence）。每條意見的 supporting_chunk_ids /
#                evidence_level / grade 與 short_comment_supporting_chunk_ids 一律由 pipeline 依驗證結果設定。
#              v1.9 (2026-12-11, Round 2 Fix-2 / 審查 N1、N2、N3、N6):
#              - 生成模型的 JSON 先經過 model_output.sanitize_generation_output 白名單，才成為 pipeline 狀態；
#                模型寫的 _production_gates_done / claim_verify / short_comment_claim_support / summary /
#                display_mode / evidence_basis / demo_* / warning code 全部丟掉。
#              - 「gates 已跑過」「已經是 demo 守過的結果」「驗證器原始結果」只放在 _run_query_impl 的區域變數
#                （guarded、gate_state），不再放進模型寫過的 dict，也不再由 warnings code 推斷。
#              - short_comment_claim_support 每次都由 pipeline 設定（沒有摘要句時是 None）；沒有摘要句不綠。
#              - rag_comments 的 evidence_level / grade 與 sources 的等級欄位改由 retrieval metadata 覆寫。
#              - alternatives 從未經主張驗證，一律不輸出（unverified_alternatives_withheld）。
#              - generator 的 model ref 只取 task 結果層（gen_result["model"]），不取模型 JSON。
#              v1.8 (2026-12-11, Round 2 M5-8 / 審查 F9): 稽核計入 rag_query_strategy、embedding、
#                demo_claim_verify 呼叫；稽核寫不進去且 audit_fail_closed() 時回 not_evaluable（不交出臨床結果）。
#              v1.7 (2026-12-11, Round 2 M5-7 / 審查 F6): 缺直接證據的判斷以 evidence_sufficiency 結構化欄位為主
#                （缺欄位或不是 sufficient → 不綠），文字 regex 只當備援。
#              v1.6 (2026-12-11, Round 2 M5-2 / M5-3 / 審查 F2、F7、F8): short_comment 也是要驗證的主張；
#                驗證結果依 claim_index 對回；多於 12 條意見不綠；驗證器與生成器同一模型不綠
#                （ROOTMEDICALS_ALLOW_SELF_VERIFICATION=1 可放行）。
#              v1.5 (2026-12-11, Round 2 M5-1 / 審查 F1): production claim gate 在 demo 模式也一律執行；
#                demo verifier 只能替「已經是綠燈且主張驗證通過」的結果加上 evidence_backed 標示，
#                不能把黃燈升綠；demo 只在 ROOTMEDICALS_ENV=dev 生效（demo_verifier.demo_paths_allowed）。
#              v1.4 (2026-12-11, Phase 4 M4-4): run_query 包一層稽核；每次查詢 append 一筆白名單
#                欄位的 JSONL（rag_core/common/query_audit.py），並在回應附 audit 摘要給 llmxx-server。
#                稽核只記 model/提示版本/token/延遲/reason code/引用 chunk id/燈號，不記病歷文字。
# ----------------------------------------------------------------------------------------------------

import logging
import os
import time
import uuid

from rag_core.common import state_db as sdb
from rag_core.common.chunk_quality import summarize_chunk_quality
from rag_core.common.audit_chain import audit_fail_closed
from rag_core.common.query_audit import append_audit_record, build_query_audit_record, public_audit_summary
from rag_core.core4_ragging.calculators import run_requested_calculators
from rag_core.core4_ragging.demo_verifier import demo_synthetic_fallback_enabled, score_candidate
from rag_core.core4_ragging.evidence_gate import (
    CLAIM_ERROR,
    CLAIM_FAIL,
    CLAIM_PASS,
    EVIDENCE_HIGH,
    EVIDENCE_SUFFICIENCY_MISSING,
    EVIDENCE_SUFFICIENT,
    MAX_COMMENT_CLAIMS,
    best_ocebm_level,
    best_retrieval_grade,
    is_high_grade_chunk,
    claim_specs,
    cited_chunk_ids,
    evidence_sufficiency_status,
    high_grade_chunk_ids,
    reports_no_direct_evidence,
    summarize_claim_verification,
)
from rag_core.core4_ragging.model_output import sanitize_generation_output
from rag_core.core4_ragging.prompts import MAX_PROMPT_CHUNKS, PROMPT_VERSION as EBM_PROMPT_VERSION
from rag_core.core4_ragging.retriever import retrieve
from rag_core.core4_ragging.traffic_light import apply_traffic_light
from lava.matching_tasks.claim_verify import PROMPT_VERSION as CLAIM_VERIFY_PROMPT_VERSION

_VALID_LIGHTS = {"green", "yellow", "orange"}
_VALID_EVIDENCE_LEVELS = {"Level_1", "Level_2", "Level_3", "Level_4", "Level_5", "unknown"}
_VALID_GRADES = {"Grade_A", "Grade_B", "Grade_C", "unknown"}


def _baseline_ebm_hits(query_id: str, status: str, error: str | None, retrieval_payload: dict, filters: dict, calculators: list) -> dict:
    short_comment = error or status or "EBM generation is not available"
    return {
        "query_id": query_id,
        "status": status,
        "error": error,
        "light_color": "yellow",
        "llmaaj_score": 0,
        "short_comment": short_comment,
        "rag_comments": [],
        "alternatives": [],
        "warnings": [],
        "calculators": calculators,
        "retrieval": {
            "status": retrieval_payload.get("status"),
            "error": retrieval_payload.get("error"),
            "queries": retrieval_payload.get("queries", []),
            "query_plan": retrieval_payload.get("query_plan", {}),
            "phases": retrieval_payload.get("phases", []),
            "filters": filters,
            "chunks": retrieval_payload.get("hits", []),
            "collection": retrieval_payload.get("collection"),
            "embedding": retrieval_payload.get("embedding")
        }
    }


def _normal_optional_text(value) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"null", "none", "unknown"}:
        return None
    return text


def _schema_validation_errors(ebm_hits: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(ebm_hits, dict):
        return ["ebm_hits must be an object"]

    light_color = str(ebm_hits.get("light_color") or "").strip().lower()
    if light_color not in _VALID_LIGHTS:
        errors.append("light_color must be green, yellow, or orange")
    else:
        ebm_hits["light_color"] = light_color

    if not isinstance(ebm_hits.get("short_comment"), str):
        errors.append("short_comment must be a string")

    warnings = ebm_hits.get("warnings", [])
    if not isinstance(warnings, list):
        warnings = []
    score = ebm_hits.get("llmaaj_score")
    if score is None:
        # M4-2：以前這裡用模型自報的燈號反推分數（green→90），等於讓模型自評決定綠燈。
        # 現在缺分數就是缺分數：保留 None，_apply_score_light_mapping 會把它當成「不支持綠燈」。
        ebm_hits["llmaaj_score"] = None
        warnings.append({
            "code": "llmaaj_score_missing",
            "message": "LLM output omitted llmaaj_score; green is not allowed without it"
        })
        ebm_hits["warnings"] = warnings
    elif isinstance(score, bool) or not isinstance(score, (int, float)):
        errors.append("llmaaj_score must be numeric")
    else:
        safe_score = max(0, min(int(round(float(score))), 100))
        ebm_hits["llmaaj_score"] = safe_score

    rag_comments = ebm_hits.get("rag_comments")
    if not isinstance(rag_comments, list):
        errors.append("rag_comments must be a list")
        rag_comments = []

    if not isinstance(ebm_hits.get("alternatives", []), list):
        errors.append("alternatives must be a list")
    if not isinstance(ebm_hits.get("warnings", []), list):
        errors.append("warnings must be a list")

    for index, comment in enumerate(rag_comments):
        if not isinstance(comment, dict):
            errors.append(f"rag_comments[{index}] must be an object")
            continue
        if not isinstance(comment.get("topic", ""), str):
            errors.append(f"rag_comments[{index}].topic must be a string")
        if not isinstance(comment.get("comment", ""), str):
            errors.append(f"rag_comments[{index}].comment must be a string")
        evidence_level = comment.get("evidence_level", "unknown")
        if evidence_level not in _VALID_EVIDENCE_LEVELS:
            errors.append(f"rag_comments[{index}].evidence_level is invalid")
        grade = comment.get("grade", "unknown")
        if grade not in _VALID_GRADES:
            errors.append(f"rag_comments[{index}].grade is invalid")
        sources = comment.get("sources", [])
        if not isinstance(sources, list):
            errors.append(f"rag_comments[{index}].sources must be a list")
            continue
        for source_index, source in enumerate(sources):
            if not isinstance(source, dict):
                errors.append(f"rag_comments[{index}].sources[{source_index}] must be an object")
                continue
            score = source.get("score")
            if score is not None and (not isinstance(score, (int, float)) or isinstance(score, bool)):
                errors.append(f"rag_comments[{index}].sources[{source_index}].score must be numeric")
    return errors


def _apply_score_light_mapping(ebm_hits: dict) -> dict:
    """Model self-report (light_color + llmaaj_score) is a ceiling only: it can lower, never raise.

    Green survives here only when the model said green AND scored itself >= 90. It is then still
    only a candidate: traffic_light requires cited high-grade evidence and the claim gate requires
    every claim to verify. A missing or non-numeric score can never keep green.
    """
    if not isinstance(ebm_hits, dict):
        return {}
    current_light = str(ebm_hits.get("light_color", "yellow")).lower()
    if current_light == "orange":
        ebm_hits["light_color"] = "orange"
        return ebm_hits
    score = ebm_hits.get("llmaaj_score")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        ebm_hits["light_color"] = "yellow"
        return ebm_hits
    safe_score = max(0, min(int(round(float(score))), 100))
    ebm_hits["llmaaj_score"] = safe_score
    if current_light != "green" or safe_score < 90:
        ebm_hits["light_color"] = "yellow"
    return ebm_hits


def _resolve_source_refs(chunks: list, ebm_hits: dict) -> dict:
    """Map the local C-labels shown in the prompt back onto real chunk ids.

    The prompt hands the model C1..CN instead of real chunk ids, which end in a
    running number the model would otherwise extrapolate from — citing a
    neighbouring chunk it was never shown and voiding the whole answer. Real
    chunk ids are still accepted so nothing regresses if a model echoes one.
    Unknown labels are deliberately left untouched: validation must still reject
    them rather than have them silently resolve to something plausible.
    """
    ref_map = {}
    for index, chunk in enumerate(chunks[:MAX_PROMPT_CHUNKS]):
        chunk_id = str(chunk.get("chunk_id") or "").strip()
        if chunk_id:
            ref_map["c%d" % (index + 1)] = chunk_id

    rag_comments = ebm_hits.get("rag_comments")
    if not isinstance(rag_comments, list):
        return ebm_hits
    for comment in rag_comments:
        if not isinstance(comment, dict):
            continue
        sources = comment.get("sources")
        if not isinstance(sources, list):
            continue
        for source in sources:
            if not isinstance(source, dict):
                continue
            resolved = ref_map.get(str(source.get("chunk_id") or "").strip().lower())
            if resolved:
                source["chunk_id"] = resolved
    return ebm_hits


def _task_model_ref(gen_result) -> dict | None:
    """The generator's model ref as the TASK reported it (gen_result["model"]); the model's own JSON is never used."""
    model = gen_result.get("model") if isinstance(gen_result, dict) else None
    if isinstance(model, dict) and str(model.get("model_id") or "").strip():
        return {"provider": model.get("provider"), "model_id": model.get("model_id")}
    return None


def _trusted_generation(gen_result: dict) -> dict:
    """Round 2 Fix-2（審查 N1）：模型 JSON → 白名單欄位的新 dict；pipeline 狀態只從這裡開始長。"""
    ebm_hits = sanitize_generation_output(gen_result.get("ebm_hits"))
    model_ref = _task_model_ref(gen_result)
    if model_ref:
        ebm_hits["model"] = model_ref
    return ebm_hits


def _apply_retrieval_grades(chunks: list, ebm_hits: dict) -> dict:
    """Evidence level / grade shown per comment come from retrieval metadata of the chunks it cites (審查 N4).

    Source rows get paper_id / six_s_level / ocebm_level from the retrieved chunk as well, so no consumer ever
    displays a level the model typed. Runs after source validation, so every cited id is a retrieved chunk.
    """
    index = {str(chunk.get("chunk_id")): chunk for chunk in chunks if isinstance(chunk, dict) and chunk.get("chunk_id")}
    comments = ebm_hits.get("rag_comments")
    for comment in comments if isinstance(comments, list) else []:
        if not isinstance(comment, dict):
            continue
        own = []
        for source in comment.get("sources") if isinstance(comment.get("sources"), list) else []:
            chunk = index.get(str(source.get("chunk_id") or "").strip()) if isinstance(source, dict) else None
            if chunk is None:
                continue
            own.append(chunk)
            for key in ("paper_id", "six_s_level", "ocebm_level"):
                source[key] = chunk.get(key)
        comment["evidence_level"] = best_ocebm_level(own)
        comment["grade"] = best_retrieval_grade(own)
        comment["cites_high_grade_evidence"] = any(is_high_grade_chunk(chunk) for chunk in own)
    return ebm_hits


def _source_validation_errors(chunks: list, ebm_hits: dict) -> list[str]:
    available_chunks = {
        str(chunk.get("chunk_id")): chunk
        for chunk in chunks
        if chunk.get("chunk_id")
    }
    errors: list[str] = []
    rag_comments = ebm_hits.get("rag_comments", [])
    if not isinstance(rag_comments, list):
        return ["rag_comments must be a list"]

    for index, comment in enumerate(rag_comments):
        if not isinstance(comment, dict):
            errors.append(f"rag_comments[{index}] must be an object")
            continue
        comment_text = str(comment.get("comment") or "").strip()
        sources = comment.get("sources", [])
        if comment_text and not isinstance(sources, list):
            errors.append(f"rag_comments[{index}].sources must be a list")
            continue
        if comment_text and len(sources) == 0:
            errors.append(f"rag_comments[{index}] has clinical comment without source")
            continue
        for source_index, source in enumerate(sources):
            if not isinstance(source, dict):
                errors.append(f"rag_comments[{index}].sources[{source_index}] must be an object")
                continue
            chunk_id = str(source.get("chunk_id") or "").strip()
            if not chunk_id:
                errors.append(f"rag_comments[{index}].sources[{source_index}] missing chunk_id")
                continue
            if chunk_id not in available_chunks:
                errors.append(f"rag_comments[{index}].sources[{source_index}] chunk_id not in retrieved chunks: {chunk_id}")
                continue

            chunk = available_chunks[chunk_id]
            for citation_key in ["pmid", "doi"]:
                provided_value = _normal_optional_text(source.get(citation_key))
                expected_value = _normal_optional_text(chunk.get(citation_key))
                if provided_value and not expected_value:
                    errors.append(f"rag_comments[{index}].sources[{source_index}].{citation_key} not present in retrieved chunk")
                elif provided_value and expected_value and provided_value != expected_value:
                    errors.append(f"rag_comments[{index}].sources[{source_index}].{citation_key} mismatch for chunk_id {chunk_id}")
    return errors


def _deterministic_retry_filters(filters: dict) -> dict:
    retry_filters = dict(filters or {})
    retry_filters["query_decomposition_mode"] = "deterministic"
    return retry_filters


def _used_llm_query_expansion(filters: dict, retrieval_payload: dict) -> bool:
    requested_mode = str(filters.get("query_decomposition_mode") or filters.get("query_mode") or "deterministic").lower()
    query_plan = retrieval_payload.get("query_plan", {})
    if not isinstance(query_plan, dict):
        return False
    return requested_mode == "llm_assisted" and query_plan.get("source") == "deterministic_plus_llm"


def _append_query_fallback_warning(ebm_hits: dict, source_query_id: str, reason: str | None) -> dict:
    if not isinstance(ebm_hits, dict):
        return ebm_hits
    warnings = ebm_hits.get("warnings")
    if not isinstance(warnings, list):
        warnings = []
    warnings.append({
        "code": "llm_query_decomposition_result_fallback",
        "message": "LLM-assisted query expansion produced a non-usable generation result; deterministic query mode was returned",
        "source_query_id": source_query_id,
        "reason": reason or "not_evaluable"
    })
    ebm_hits["warnings"] = warnings
    return ebm_hits


def _append_warning(ebm_hits: dict, warning: dict) -> dict:
    if not isinstance(ebm_hits, dict):
        return ebm_hits
    warnings = ebm_hits.get("warnings")
    if not isinstance(warnings, list):
        warnings = []
    warnings.append(warning)
    ebm_hits["warnings"] = warnings
    return ebm_hits


def _has_traceable_comment_source(ebm_hits: dict) -> bool:
    comments = ebm_hits.get("rag_comments")
    if not isinstance(comments, list):
        return False
    for comment in comments:
        if not isinstance(comment, dict):
            continue
        sources = comment.get("sources")
        if isinstance(sources, list) and sources:
            return True
    return False


def _demo_verifier_passed(demo_verifier: dict) -> bool:
    if not isinstance(demo_verifier, dict):
        return False
    try:
        score = float(demo_verifier.get("score") or 0)
    except (TypeError, ValueError):
        score = 0
    hard_fail_reasons = demo_verifier.get("hard_fail_reasons")
    if not isinstance(hard_fail_reasons, list):
        hard_fail_reasons = []
    return str(demo_verifier.get("verdict") or "").lower() == "pass" and score >= 85 and not hard_fail_reasons


def _promote_demo_verifier_pass_to_green(ebm_hits: dict, demo_verifier: dict) -> dict:
    """Demo verifier pass may LABEL an already-green result as evidence-backed; it never raises a light.

    M5-1（審查 F1）：以前這裡會把 yellow 直接升成 green（只要 demo verifier pass、有引用、ICD pass）。
    production 的每一道降級（主張驗證、缺直接證據、低等級證據、病人端禁忌）都可能因此被 demo 推翻。
    現在 demo 只能在 production 規則已經給綠燈、而且 production claim gate 通過時，加上 display_mode 標示。
    函式名稱保留（測試與文件引用），行為改成只標示、不升燈。
    """
    if not _demo_verifier_passed(demo_verifier):
        return ebm_hits
    if not _has_traceable_comment_source(ebm_hits):
        return ebm_hits
    basis = ebm_hits.get("evidence_basis") if isinstance(ebm_hits.get("evidence_basis"), dict) else {}
    if basis.get("status") != EVIDENCE_HIGH:
        return ebm_hits
    icd_gate = ebm_hits.get("icd_gate") if isinstance(ebm_hits.get("icd_gate"), dict) else {}
    if str(icd_gate.get("status") or "").lower() != "pass":
        return ebm_hits
    claim = ebm_hits.get("claim_verify") if isinstance(ebm_hits.get("claim_verify"), dict) else {}
    if claim.get("verdict") != CLAIM_PASS:
        return ebm_hits
    if str(ebm_hits.get("light_color") or "").lower() != "green":
        return ebm_hits

    ebm_hits["display_mode"] = "evidence_backed"
    return _append_warning(ebm_hits, {
        "code": "demo_verifier_green_promotion",
        "message": "Explicit dev-only demo mode: verifier passed on an answer that production gates already left green",
    })


def _finalize_display_mode(ebm_hits: dict) -> dict:
    """evidence_backed 只在最後仍是綠燈、production claim gate 通過時成立（任何後續降級都會撤銷標示）。"""
    if not isinstance(ebm_hits, dict) or ebm_hits.get("display_mode") != "evidence_backed":
        return ebm_hits
    claim = ebm_hits.get("claim_verify") if isinstance(ebm_hits.get("claim_verify"), dict) else {}
    if str(ebm_hits.get("light_color") or "").lower() != "green" or claim.get("verdict") != CLAIM_PASS:
        ebm_hits["display_mode"] = "review"
    return ebm_hits


def _attach_query_context(
    ebm_hits: dict,
    query_id: str,
    retrieval_payload: dict,
    filters: dict,
    calculator_results: list
) -> dict:
    ebm_hits["query_id"] = query_id
    ebm_hits["status"] = "ok"
    ebm_hits["error"] = None
    ebm_hits["calculators"] = calculator_results
    ebm_hits["retrieval"] = {
        "status": retrieval_payload.get("status"),
        "error": retrieval_payload.get("error"),
        "queries": retrieval_payload.get("queries", []),
        "query_plan": retrieval_payload.get("query_plan", {}),
        "phases": retrieval_payload.get("phases", []),
        "filters": filters,
        "chunks": retrieval_payload.get("hits", []),
        "collection": retrieval_payload.get("collection"),
        "embedding": retrieval_payload.get("embedding")
    }
    return ebm_hits


async def _run_synthetic_demo_candidate(
    query_id: str,
    dx_summary: str,
    safe_case_context: dict,
    generation_context: dict,
    safe_filters: dict,
    retrieval_payload: dict,
    chunks: list,
    calculator_results: list,
    failure_reason: str,
    llm_calls: list | None = None
) -> dict:
    from lava.matching_tasks.synthetic_ebm_candidate import execute_synthetic_ebm_candidate

    gen_result = await execute_synthetic_ebm_candidate({
        "query_id": query_id,
        "dx_summary": dx_summary,
        "case_context": generation_context,
        "chunks": chunks,
        "failure_reason": failure_reason
    })
    _record_llm_call(llm_calls, "synthetic_ebm_candidate", gen_result, None)

    if gen_result.get("status") == "ok" and isinstance(gen_result.get("ebm_hits"), dict):
        # Round 2 Fix-2（審查 N1）：synthetic 候選同樣先過模型欄位白名單；demo 標記由 pipeline 自己加。
        candidate = _trusted_generation(gen_result)
        if gen_result.get("deterministic_fallback") is True:
            candidate = _append_warning(candidate, {
                "code": "deterministic_demo_candidate_used",
                "message": "LLM demo candidate generation failed; deterministic candidate used retrieved source metadata only.",
            })
        candidate = _attach_query_context(
            candidate,
            query_id,
            retrieval_payload,
            safe_filters,
            calculator_results
        )
        candidate = _resolve_source_refs(chunks, candidate)
        candidate["demo_candidate_kind"] = "synthetic_ebm_candidate"
        candidate = _append_warning(candidate, {
            "code": "demo_synthetic_candidate_generated",
            "message": "Demo-only synthetic candidate generated after normal RAG generation could not be used",
            "failure_reason": failure_reason
        })

        schema_errors = _schema_validation_errors(candidate)
        source_errors = _source_validation_errors(chunks, candidate)
        validation_errors = schema_errors + source_errors
        gate_state: dict = {}
        if not validation_errors:
            candidate = _apply_retrieval_grades(chunks, candidate)
            candidate = _apply_score_light_mapping(candidate)
            candidate = apply_traffic_light(chunks, candidate, safe_case_context)
            # M5-1：synthetic 候選也要過 production claim gate（只降不升），demo 不能比正式流程寬鬆。
            candidate = await _apply_production_claim_gates(dx_summary, safe_case_context, chunks, candidate, llm_calls,
                                                            gate_state=gate_state)
        claim_raw = gate_state.get("claim_raw")

        demo_verifier = await score_candidate(
            dx_summary=dx_summary,
            case_context=safe_case_context,
            chunks=chunks,
            ebm_hits=candidate,
            candidate_kind="synthetic_ebm_candidate",
            validation_errors=validation_errors,
            claim_verification=claim_raw,
            llm_calls=llm_calls
        )
        candidate["demo_verifier"] = demo_verifier

        if demo_verifier.get("verdict") == "pass" and not validation_errors:
            candidate = _promote_demo_verifier_pass_to_green(candidate, demo_verifier)
            candidate = _append_warning(candidate, {
                "code": "demo_synthetic_candidate_accepted",
                "message": "Demo-only synthetic candidate passed verifier gate; remove this path for commercial production"
            })
            return candidate

        baseline = _baseline_ebm_hits(
            query_id=query_id,
            status="not_evaluable",
            error="Demo synthetic candidate did not pass verifier gate",
            retrieval_payload=retrieval_payload,
            filters=safe_filters,
            calculators=calculator_results
        )
        baseline = _append_warning(baseline, {
            "code": "demo_synthetic_candidate_rejected",
            "message": "Synthetic candidate was generated for demo observability only and was not accepted as evidence-backed output",
            "failure_reason": failure_reason,
            "verdict": demo_verifier.get("verdict"),
            "score": demo_verifier.get("score")
        })
        if validation_errors:
            baseline = _append_warning(baseline, {
                "code": "demo_candidate_validation_failed",
                "message": "Synthetic candidate failed schema or source validation before verifier scoring",
                "errors": validation_errors
            })
        baseline["demo_candidate"] = candidate
        baseline["demo_verifier"] = demo_verifier
        return apply_traffic_light(chunks, baseline, safe_case_context)

    baseline = _baseline_ebm_hits(
        query_id=query_id,
        status="not_evaluable",
        error=gen_result.get("error") or "synthetic_ebm_candidate unavailable",
        retrieval_payload=retrieval_payload,
        filters=safe_filters,
        calculators=calculator_results
    )
    baseline = _append_warning(baseline, {
        "code": "demo_synthetic_candidate_failed",
        "message": "Demo-only synthetic candidate task failed or is unconfigured",
        "failure_reason": failure_reason,
        "provider_error": gen_result.get("error")
    })
    baseline["demo_candidate"] = {
        "status": gen_result.get("status"),
        "error": gen_result.get("error"),
        "ebm_hits": None
    }
    return apply_traffic_light(chunks, baseline, safe_case_context)


async def _apply_demo_verifier_gate(
    query_id: str,
    dx_summary: str,
    safe_case_context: dict,
    safe_filters: dict,
    retrieval_payload: dict,
    chunks: list,
    calculator_results: list,
    ebm_hits: dict,
    claim_verification: dict | None = None,
    llm_calls: list | None = None
) -> dict:
    demo_verifier = await score_candidate(
        dx_summary=dx_summary,
        case_context=safe_case_context,
        chunks=chunks,
        ebm_hits=ebm_hits,
        candidate_kind="retrieved_ebm_generation",
        validation_errors=[],
        claim_verification=claim_verification,
        llm_calls=llm_calls
    )
    ebm_hits["demo_verifier"] = demo_verifier
    ebm_hits = _append_warning(ebm_hits, {
        "code": "demo_verifier_gate_evaluated",
        "message": "Demo verifier gate evaluated retrieved EBM generation; remove this gate for commercial production",
        "verdict": demo_verifier.get("verdict"),
        "score": demo_verifier.get("score")
    })
    if demo_verifier.get("verdict") == "pass":
        ebm_hits = _promote_demo_verifier_pass_to_green(ebm_hits, demo_verifier)
        return ebm_hits

    baseline = _baseline_ebm_hits(
        query_id=query_id,
        status="not_evaluable",
        error="Demo verifier gate rejected EBM output",
        retrieval_payload=retrieval_payload,
        filters=safe_filters,
        calculators=calculator_results
    )
    baseline = _append_warning(baseline, {
        "code": "demo_verifier_gate_rejected",
        "message": "Retrieved EBM generation was blocked by demo verifier gate",
        "verdict": demo_verifier.get("verdict"),
        "score": demo_verifier.get("score"),
        "hard_fail_reasons": demo_verifier.get("hard_fail_reasons", [])
    })
    baseline["demo_candidate"] = {
        "candidate_kind": "retrieved_ebm_generation",
        "ebm_hits": ebm_hits
    }
    baseline["demo_verifier"] = demo_verifier
    return apply_traffic_light(chunks, baseline, safe_case_context)


def _downgrade_green(ebm_hits: dict, warning: dict) -> dict:
    if str(ebm_hits.get("light_color") or "").lower() == "green":
        ebm_hits["light_color"] = "yellow"
        warning = dict(warning, downgraded_light=True)
    return _append_warning(ebm_hits, warning)


def _withhold_alternatives(ebm_hits: dict) -> dict:
    """alternatives 是模型的建議，從未經主張驗證（審查 N6），所以一律不輸出，只留數量在 warning 裡。

    M4-3 時沒附來源的才不輸出；Round 2 Fix-2 起，有來源也不輸出，因為驗證器只檢查 rag_comments 與摘要句。
    """
    alternatives = ebm_hits.get("alternatives")
    count = len(alternatives) if isinstance(alternatives, list) else 0
    ebm_hits["alternatives"] = []
    if count:
        ebm_hits = _append_warning(ebm_hits, {
            "code": "unverified_alternatives_withheld",
            "type": "insufficient_evidence",
            "count": count,
            "message": "Model-suggested alternatives are not claim-verified and were not returned",
        })
    return ebm_hits


async def _run_claim_verifier(dx_summary: str, case_context: dict, chunks: list, ebm_hits: dict) -> dict:
    """Production claim verification. Any exception is an error result, never a pass."""
    try:
        from lava.matching_tasks.claim_verify import execute_claim_verify
        return await execute_claim_verify({
            "dx_summary": dx_summary,
            "case_context": case_context,
            "chunks": chunks,
            "ebm_hits": ebm_hits,
            "candidate_kind": "retrieved_ebm_generation",
        })
    except Exception as exc:  # noqa: BLE001 - fail closed, detail is not exposed to clinicians
        return {"status": "failed", "error": f"claim_verify raised {type(exc).__name__}"}


async def _apply_production_claim_gates(dx_summary: str, case_context: dict, chunks: list, ebm_hits: dict,
                                        llm_calls: list | None = None, gate_state: dict | None = None) -> dict:
    """Downgrade-only production gates. gate_state is the CALLER's local dict: the raw verifier result is put there
    (key "claim_raw"), never into ebm_hits, so nothing the model wrote can stand in for it (審查 N1)."""
    # 這幾道只會降級：未驗證的建議不輸出、模型自稱缺直接證據不綠、沒有摘要句不綠、主張驗證不通過或出錯不綠。
    ebm_hits = _withhold_alternatives(ebm_hits)

    # M5-7（審查 F6）：主要依據是模型的結構化欄位 evidence_sufficiency；文字 regex 只當備援。
    sufficiency = evidence_sufficiency_status(ebm_hits)
    ebm_hits["evidence_sufficiency"] = sufficiency
    if sufficiency == EVIDENCE_SUFFICIENCY_MISSING:
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "evidence_sufficiency_missing",
            "type": "insufficient_evidence",
            "message": "The answer did not state whether its evidence is sufficient; green is not allowed",
        })
    elif sufficiency != EVIDENCE_SUFFICIENT:
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "model_reports_lacking_direct_evidence",
            "type": "insufficient_evidence",
            "detected_by": "structured_field",
            "evidence_sufficiency": sufficiency,
            "message": "The generated answer reports that its direct evidence is not sufficient; green is not allowed",
        })
    if reports_no_direct_evidence(ebm_hits):
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "model_reports_lacking_direct_evidence",
            "type": "insufficient_evidence",
            "detected_by": "text_fallback",
            "message": "The generated answer itself states that direct evidence is lacking; green is not allowed",
        })

    comments_all = ebm_hits.get("rag_comments") if isinstance(ebm_hits.get("rag_comments"), list) else []
    if len(comments_all) > MAX_COMMENT_CLAIMS:
        # 驗證器一次最多看 MAX_COMMENT_CLAIMS 條；多出來的會顯示卻沒被驗證，所以整份不綠。
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "too_many_claims_to_verify",
            "type": "claim_verification",
            "count": len(comments_all),
            "message": "The answer has more clinical comments than the verifier checks; green is not allowed",
        })

    specs = claim_specs(ebm_hits)
    raw = await _run_claim_verifier(dx_summary, case_context, chunks, ebm_hits) if specs else None
    if raw is not None:
        _record_llm_call(llm_calls, "claim_verify", raw, CLAIM_VERIFY_PROMPT_VERSION)
    summary = summarize_claim_verification(raw, specs, high_grade_chunk_ids(chunks))
    if isinstance(raw, dict):
        if isinstance(raw.get("model"), dict):
            summary["model"] = raw["model"]
        if isinstance(raw.get("usage"), dict):
            summary["usage"] = raw["usage"]
    ebm_hits["claim_verify"] = summary
    # 給 demo 驗證器重用（避免第二次 LLM 呼叫）；放在呼叫端的區域 dict，不放進 ebm_hits。
    if gate_state is not None:
        gate_state["claim_raw"] = raw

    label_by_index = dict(zip(summary.get("claim_indices") or [], summary.get("claim_labels") or []))
    support_by_index = dict(zip(summary.get("claim_indices") or [], summary.get("claim_supporting_chunk_ids") or []))
    chunk_index = {str(chunk.get("chunk_id")): chunk for chunk in chunks if isinstance(chunk, dict) and chunk.get("chunk_id")}
    comments = ebm_hits.get("rag_comments") if isinstance(ebm_hits.get("rag_comments"), list) else []
    for index, comment in enumerate(comments):
        if isinstance(comment, dict):
            comment["claim_support"] = label_by_index.get(index, "not_verified")
            # 審查 NEW-2：顯示的等級來自「支持」這條主張的 chunk，不是它引用的最強 chunk（padding 無效）。
            supporting = [chunk_index[cid] for cid in support_by_index.get(index, []) if cid in chunk_index]
            comment["supporting_chunk_ids"] = [str(chunk.get("chunk_id")) for chunk in supporting]
            comment["evidence_level"] = best_ocebm_level(supporting)
            comment["grade"] = best_retrieval_grade(supporting)
            comment["supported_by_high_grade_evidence"] = any(is_high_grade_chunk(chunk) for chunk in supporting)
    # 審查 N3：一律由 pipeline 設定（沒有摘要句或沒有驗證時是 None），模型給的值不可能留下來。
    ebm_hits["short_comment_claim_support"] = summary.get("summary_claim_label")
    ebm_hits["short_comment_supporting_chunk_ids"] = [cid for cid in summary.get("summary_supporting_chunk_ids") or []
                                                      if cid in chunk_index]
    if specs and summary.get("verdict") == CLAIM_PASS and not summary.get("every_claim_supported_by_high_grade"):
        # 審查 NEW-2：每條主張都要被高等級證據「支持」；引用一個高等級 chunk 當陪襯不算。
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "claim_not_supported_by_high_grade_evidence",
            "type": "insufficient_evidence",
            "claim_indices": list(summary.get("claims_without_high_grade_support") or []),
            "message": "At least one claim is supported only by lower-grade evidence; green is not allowed",
        })
    if not str(ebm_hits.get("short_comment") or "").strip():
        # 醫師第一眼看到的摘要句是綠燈的一部分：沒有摘要句就沒有可驗證的 headline，不綠（Round 2 Fix-2）。
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "summary_claim_missing",
            "type": "claim_verification",
            "message": "The answer has no headline summary to verify; green is not allowed",
        })

    if summary.get("verdict") == CLAIM_PASS and _same_model(ebm_hits.get("model"), raw.get("model") if isinstance(raw, dict) else None):
        # F8：同一個模型驗證自己的輸出不算獨立驗證。擁有者可用 ROOTMEDICALS_ALLOW_SELF_VERIFICATION=1 明確放行。
        if not _self_verification_allowed():
            ebm_hits = _downgrade_green(ebm_hits, {
                "code": "claim_verifier_not_independent",
                "type": "claim_verification",
                "message": "The claim verifier is the same model as the generator; green is not allowed",
            })

    verdict = summary.get("verdict")
    if verdict == CLAIM_ERROR:
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "claim_verifier_unavailable",
            "type": "claim_verification",
            "message": "Claim verification could not run; green is not allowed until every claim is verified",
        })
    elif verdict == CLAIM_FAIL:
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "claim_verification_failed",
            "type": "claim_verification",
            "unsupported_claim_count": summary.get("unsupported_claim_count"),
            "contradiction_count": summary.get("contradiction_count"),
            "message": "At least one generated claim is not supported by its cited evidence",
        })
    elif verdict != CLAIM_PASS:
        ebm_hits = _downgrade_green(ebm_hits, {
            "code": "no_verifiable_claims",
            "type": "insufficient_evidence",
            "message": "The answer has no evidence-backed claims to verify; green is not allowed",
        })
    return ebm_hits


SELF_VERIFICATION_ENV = "ROOTMEDICALS_ALLOW_SELF_VERIFICATION"


def _self_verification_allowed(environ=None) -> bool:
    env = os.environ if environ is None else environ
    return str(env.get(SELF_VERIFICATION_ENV, "") or "").strip().lower() in {"1", "true", "yes", "on"}


def _same_model(generator, verifier) -> bool:
    """True only when both model ids are known and equal (case-insensitive)."""
    if not isinstance(generator, dict) or not isinstance(verifier, dict):
        return False
    gen_id = str(generator.get("model_id") or "").strip().lower()
    ver_id = str(verifier.get("model_id") or "").strip().lower()
    return bool(gen_id) and gen_id == ver_id


def _record_llm_call(llm_calls: list | None, task: str, result, prompt_version: str | None) -> None:
    """只記錄 task/model/usage/status/prompt 版本；不碰 prompt、回應文字或錯誤訊息。"""
    if llm_calls is None or not isinstance(result, dict):
        return
    if result.get("status") == "unconfigured":
        return  # no binding, so no model was called
    llm_calls.append({
        "task": task,
        "model": result.get("model") if isinstance(result.get("model"), dict) else None,
        "usage": result.get("usage") if isinstance(result.get("usage"), dict) else None,
        "status": result.get("status"),
        "prompt_version": prompt_version,
    })


def _record_retrieval_calls(llm_calls: list | None, retrieval_payload) -> None:
    """M5-8（審查 F9）：retriever 內的 LLM 查詢策略與 embedding 呼叫也記進 llm_calls（usage 不明時記 None）。"""
    if llm_calls is None or not isinstance(retrieval_payload, dict):
        return
    plan = retrieval_payload.get("query_plan") if isinstance(retrieval_payload.get("query_plan"), dict) else {}
    if plan.get("llm_called"):
        llm_calls.append({
            "task": "rag_query_strategy",
            "model": {"provider": plan.get("llm_provider"), "model_id": plan.get("llm_model")} if plan.get("llm_model") else None,
            "usage": plan.get("llm_usage") if isinstance(plan.get("llm_usage"), dict) else None,
            "status": plan.get("llm_status"),
            "prompt_version": None,
        })
    embedding_call = retrieval_payload.get("embedding_call")
    if isinstance(embedding_call, dict):
        llm_calls.append({
            "task": "embedding",
            "model": {"provider": embedding_call.get("provider"), "model_id": embedding_call.get("model")}
            if embedding_call.get("model") else None,
            "usage": embedding_call.get("usage") if isinstance(embedding_call.get("usage"), dict) else None,
            "status": embedding_call.get("status"),
            "prompt_version": None,
        })


def _system_warnings_first(ebm_hits):
    """審查 NEW-4：pipeline 自己的警示排在前面，模型回報的（固定文字）排最後，消費端只顯示前幾則時不會被擠掉。"""
    if isinstance(ebm_hits, dict) and isinstance(ebm_hits.get("warnings"), list):
        warnings = ebm_hits["warnings"]
        ebm_hits["warnings"] = ([w for w in warnings if not (isinstance(w, dict) and w.get("code") == "model_reported_warning")]
                                + [w for w in warnings if isinstance(w, dict) and w.get("code") == "model_reported_warning"])
    return ebm_hits


def record_query_audit(record: dict) -> bool:
    """寫入 append-only 稽核檔；失敗不影響臨床結果（測試會 patch 這個函式）。"""
    return append_audit_record(record)


async def run_query(dx_summary: str, case_context: dict = None, filters: dict = None, top_k: int = 10) -> dict:
    """EBM 查詢入口：執行 pipeline，並為每次查詢寫一筆不含病歷文字的稽核紀錄（M4-4）。"""
    started = time.monotonic()
    llm_calls: list = []
    ebm_hits = await _run_query_impl(dx_summary, case_context, filters, top_k, llm_calls)
    ebm_hits = _system_warnings_first(ebm_hits)
    ebm_hits = _finalize_display_mode(ebm_hits)
    retrieval = ebm_hits.get("retrieval") if isinstance(ebm_hits.get("retrieval"), dict) else {}
    chunk_count = len(retrieval.get("chunks") or []) if isinstance(retrieval.get("chunks"), list) else 0
    written = False
    record = None
    try:  # 只有真的寫進稽核檔，才把稽核摘要附在回應上。
        record = build_query_audit_record(
            query_id=str(ebm_hits.get("query_id") or ""),
            ebm_hits=ebm_hits,
            llm_calls=llm_calls,
            latency_ms=(time.monotonic() - started) * 1000.0,
            retrieved_chunk_count=chunk_count,
            demo_synthetic_fallback=demo_synthetic_fallback_enabled(dict(filters or {})),
        )
        written = bool(record_query_audit(record))
    except Exception as exc:  # noqa: BLE001 - handled below by the fail-closed policy
        logging.getLogger("rootmedicals.audit").error("EBM query audit failed (%s)", type(exc).__name__)
    if not written and audit_fail_closed():
        # M5-8（審查 F9）：正式環境寫不進稽核就不交出臨床結果（ROOTMEDICALS_AUDIT_FAIL_CLOSED 可明確關閉）。
        return _audit_unavailable_result(ebm_hits)
    if written and record is not None:
        ebm_hits["audit"] = public_audit_summary(record)
    return ebm_hits


def _audit_unavailable_result(ebm_hits: dict) -> dict:
    """Clinical content withheld because the audit record could not be written (fail closed)."""
    return {
        "status": "not_evaluable",
        "error": "audit_write_failed",
        "query_id": ebm_hits.get("query_id") if isinstance(ebm_hits, dict) else None,
        "light_color": "yellow",
        "display_mode": "not_evaluable",
        "short_comment": "",
        "summary": "",
        "rag_comments": [],
        "alternatives": [],
        "warnings": [{"code": "audit_write_failed",
                      "message": "The audit record could not be written; the clinical result is withheld."}],
    }


async def _run_query_impl(dx_summary: str, case_context: dict, filters: dict, top_k: int, llm_calls: list) -> dict:
    query_id = str(uuid.uuid4())
    safe_case_context = dict(case_context or {})
    safe_filters = dict(filters or {})
    safe_top_k = max(1, min(int(top_k or 10), 50))
    demo_fallback_enabled = demo_synthetic_fallback_enabled(safe_filters)

    calculator_results = run_requested_calculators(safe_case_context)
    generation_context = dict(safe_case_context)
    generation_context["calculator_results"] = calculator_results

    retrieval_payload = await retrieve(dx_summary, safe_case_context, safe_filters, safe_top_k)
    _record_retrieval_calls(llm_calls, retrieval_payload)
    chunks = retrieval_payload.get("hits", [])

    if retrieval_payload.get("status") != "ok" or not chunks:
        if demo_fallback_enabled:
            ebm_hits = await _run_synthetic_demo_candidate(
                query_id=query_id,
                dx_summary=dx_summary,
                safe_case_context=safe_case_context,
                generation_context=generation_context,
                safe_filters=safe_filters,
                retrieval_payload=retrieval_payload,
                chunks=chunks,
                calculator_results=calculator_results,
                failure_reason=retrieval_payload.get("error") or f"retrieval_status={retrieval_payload.get('status')}",
                llm_calls=llm_calls
            )
        else:
            ebm_hits = _baseline_ebm_hits(
                query_id=query_id,
                status="not_evaluable",
                error=retrieval_payload.get("error") or f"retrieval_status={retrieval_payload.get('status')}",
                retrieval_payload=retrieval_payload,
                filters=safe_filters,
                calculators=calculator_results
            )
            ebm_hits["warnings"].append({
                "code": "retrieval_not_ready_or_empty",
                "message": "RAG retrieval did not produce usable evidence chunks"
            })
        ebm_hits = apply_traffic_light(chunks, ebm_hits, safe_case_context)
        await sdb.save_retrieval_log(
            query_id,
            dx_summary,
            {
                "dx_summary": dx_summary,
                "case_context": safe_case_context,
                "top_k": safe_top_k
            },
            safe_filters,
            chunks,
            ebm_hits
        )
        return ebm_hits

    retrieval_quality = summarize_chunk_quality(chunks)
    if retrieval_quality.get("query_safe") is not True:
        ebm_hits = _baseline_ebm_hits(
            query_id=query_id,
            status="not_evaluable",
            error="Retrieved chunks failed quality gate",
            retrieval_payload=retrieval_payload,
            filters=safe_filters,
            calculators=calculator_results
        )
        ebm_hits["warnings"].append({
            "code": "retrieved_chunk_quality_gate_failed",
            "message": "Retrieved evidence chunks are not safe for clinical EBM generation",
            "quality": retrieval_quality
        })
        ebm_hits = apply_traffic_light(chunks, ebm_hits, safe_case_context)
        await sdb.save_retrieval_log(
            query_id,
            dx_summary,
            {
                "dx_summary": dx_summary,
                "case_context": safe_case_context,
                "top_k": safe_top_k
            },
            safe_filters,
            chunks,
            ebm_hits
        )
        return ebm_hits

    from lava.matching_tasks.ebm_generate import execute_ebm_generate
    gen_result = await execute_ebm_generate({
        "query_id": query_id,
        "dx_summary": dx_summary,
        "case_context": generation_context,
        "chunks": chunks
    })
    _record_llm_call(llm_calls, "ebm_generate", gen_result, EBM_PROMPT_VERSION)

    # Round 2 Fix-2（審查 N1 / N2）：pipeline 的控制狀態只放在這些區域變數，不放進模型寫過的 dict。
    #   guarded: 結果來自 demo synthetic 路徑（它自己已跑過 traffic light 與 production claim gate）。
    guarded = False
    if gen_result.get("status") == "ok" and isinstance(gen_result.get("ebm_hits"), dict):
        ebm_hits = _trusted_generation(gen_result)
        ebm_hits = _attach_query_context(ebm_hits, query_id, retrieval_payload, safe_filters, calculator_results)
        ebm_hits = _resolve_source_refs(chunks, ebm_hits)
        schema_errors = _schema_validation_errors(ebm_hits)
        source_errors = _source_validation_errors(chunks, ebm_hits)
        validation_errors = schema_errors + source_errors
        if validation_errors:
            if demo_fallback_enabled:
                ebm_hits = await _run_synthetic_demo_candidate(
                    query_id=query_id,
                    dx_summary=dx_summary,
                    safe_case_context=safe_case_context,
                    generation_context=generation_context,
                    safe_filters=safe_filters,
                    retrieval_payload=retrieval_payload,
                    chunks=chunks,
                    calculator_results=calculator_results,
                    failure_reason=f"EBM validation failed: {'; '.join(validation_errors[:4])}",
                    llm_calls=llm_calls
                )
                guarded = True
            else:
                ebm_hits = _baseline_ebm_hits(
                    query_id=query_id,
                    status="not_evaluable",
                    error="EBM validation failed",
                    retrieval_payload=retrieval_payload,
                    filters=safe_filters,
                    calculators=calculator_results
                )
                ebm_hits["warnings"].append({
                    "code": "ebm_hits_validation_failed",
                    "message": "Generated EBM result failed schema or source traceability validation",
                    "errors": validation_errors
                })
        else:
            ebm_hits = _apply_retrieval_grades(chunks, ebm_hits)
            ebm_hits = _apply_score_light_mapping(ebm_hits)
    else:
        generation_status = gen_result.get("status", "failed") if isinstance(gen_result, dict) else "failed"
        generation_error = gen_result.get("error") if isinstance(gen_result, dict) else "Invalid generation result"
        if demo_fallback_enabled:
            ebm_hits = await _run_synthetic_demo_candidate(
                query_id=query_id,
                dx_summary=dx_summary,
                safe_case_context=safe_case_context,
                generation_context=generation_context,
                safe_filters=safe_filters,
                retrieval_payload=retrieval_payload,
                chunks=chunks,
                calculator_results=calculator_results,
                failure_reason=generation_error or generation_status,
                llm_calls=llm_calls
            )
            guarded = True
        else:
            ebm_hits = _baseline_ebm_hits(
                query_id=query_id,
                status="not_evaluable" if generation_status == "failed" else generation_status,
                error=generation_error,
                retrieval_payload=retrieval_payload,
                filters=safe_filters,
                calculators=calculator_results
            )
            ebm_hits["warnings"].append({
                "code": "ebm_generation_failed",
                "message": "LLM EBM generation failed; retrieval hits and deterministic calculator results were preserved",
                "provider_error": generation_error
            })

    if ebm_hits.get("status") != "ok" and _used_llm_query_expansion(safe_filters, retrieval_payload):
        retry_result = await _run_query_impl(
            dx_summary,
            safe_case_context,
            _deterministic_retry_filters(safe_filters),
            safe_top_k,
            llm_calls
        )
        return _append_query_fallback_warning(
            retry_result,
            source_query_id=query_id,
            reason=ebm_hits.get("error") or ebm_hits.get("status")
        )

    if not guarded:
        ebm_hits = apply_traffic_light(chunks, ebm_hits, safe_case_context)
    # M5-1：production claim gate 不分模式一律執行（demo 只會「多一道」，不會少一道）。
    gate_state: dict = {}
    if ebm_hits.get("status") == "ok" and not guarded:
        ebm_hits = await _apply_production_claim_gates(dx_summary, safe_case_context, chunks, ebm_hits, llm_calls,
                                                       gate_state=gate_state)
    claim_raw = gate_state.get("claim_raw")
    if demo_fallback_enabled and ebm_hits.get("status") == "ok" and not guarded:
        verified_hits = await _apply_demo_verifier_gate(
            query_id=query_id,
            dx_summary=dx_summary,
            safe_case_context=safe_case_context,
            safe_filters=safe_filters,
            retrieval_payload=retrieval_payload,
            chunks=chunks,
            calculator_results=calculator_results,
            ebm_hits=ebm_hits,
            claim_verification=claim_raw,
            llm_calls=llm_calls
        )
        if verified_hits.get("status") == "ok":
            ebm_hits = verified_hits
        else:
            verifier = verified_hits.get("demo_verifier") if isinstance(verified_hits.get("demo_verifier"), dict) else {}
            hard_fail_reasons = verifier.get("hard_fail_reasons") if isinstance(verifier.get("hard_fail_reasons"), list) else []
            failure_reason = ", ".join(str(reason) for reason in hard_fail_reasons if reason) or verified_hits.get("error") or "retrieved EBM verifier rejected"
            ebm_hits = await _run_synthetic_demo_candidate(
                query_id=query_id,
                dx_summary=dx_summary,
                safe_case_context=safe_case_context,
                generation_context=generation_context,
                safe_filters=safe_filters,
                retrieval_payload=retrieval_payload,
                chunks=chunks,
                calculator_results=calculator_results,
                failure_reason=failure_reason,
                llm_calls=llm_calls
            )

    ebm_hits = _finalize_display_mode(ebm_hits)
    await sdb.save_retrieval_log(
        query_id,
        dx_summary,
        {
            "dx_summary": dx_summary,
            "case_context": safe_case_context,
            "top_k": safe_top_k
        },
        safe_filters,
        chunks,
        ebm_hits
    )
    return ebm_hits
