# 模組定位: llmebm Medpilot 單輪問答的 RAG trust-boundary formatter。
# 主要責任: 處理 deterministic 招呼語，並把既有 ebm-rag ebm_hits 轉成可安全顯示的 answer/section/citation contract。
# 呼叫來源: main_ebm.py 的 POST /api/v1/medpilot/query 與無網路 contract tests。
# 輸入契約: ebm-rag /api/v1/rag/query 回傳的 dict；臨床段落的 chunk_id 必須存在於本次 retrieval chunks。
# 輸出契約: rootmedicals-medpilot-answer.v1；證據不完整時只回 insufficient_evidence，不回部分臨床答案。
#           不含 light_color：燈號需要病歷/ICD/處置 context，自由問答沒有，回了只會誤導。
# 安全邊界: 不呼叫模型、不寫資料庫、不接受模型自報但 retrieval 無法核對的 citation，也不外洩 provider 錯誤細節。
# 維護提醒: 這是單輪唯讀 MVP；對話記憶、病人 context 與疾病頁寫入不得偷偷加在此層。
# 版本: v1.5（2026-12-12, Fix 5，審查 r3b H-1）：ebm-rag 的病人端硬閘門命中（light_color=orange 或
#   contraindication_hard_gate 警示，問題裡描述的病人有出血等禁忌）→ safety_review=true，禁忌警示排第一；
#   前端看到 safety_review 一律顯示橘燈「先覆核」，證據等級再高也不顯示綠燈。
# 版本: v1.4（2026-12-12, Round 3 Fix-3）：「請注意」不再顯示 icd_missing（自由問答本來就沒有 ICD，屬於雜訊）。
# 版本: v1.3（2026-12-11, Round 3 Fix-3 / 審查 NEW-2、NEW-4）：每段的等級與 evidence_strength 改由「支持」
#   該段的 chunk（ebm-rag 設定的 supporting_chunk_ids）決定；摘要句也要被高等級 chunk 支持才算 high_grade。
#   警示只顯示 pipeline 的已知代碼，文字由本檔固定對照表提供（模型寫的 warning 文字不顯示）；安全相關的
#   警示排在最前面，最多 5 則。citation 附上被引用段落的原文摘錄（excerpt），前端可點開核對。
# 版本: v1.2（2026-12-11, Round 2 Fix-2 / 審查 N4、N6）：每段的 evidence_level / grade 改由被引用 chunk 的
#   retrieval metadata（ocebm_level / six_s_level / grade_baseline）決定，不再複製模型自報的等級；
#   每段標 evidence_strength（high_grade / low_grade），只引用低等級證據時回 evidence_grade=low_grade 並加
#   low_grade_evidence 警示，前端顯示「低等級證據」。缺直接證據 regex 備援與 ebm-rag 同步擴充（外推、
#   head-to-head 未比較、專家意見、未涵蓋此族群）。
# 版本: v1.1（2026-12-11, Round 2 M5-2 / M5-7）：只在 ebm-rag 的 evidence_sufficiency=sufficient、
#   claim_verify verdict=pass、摘要句 supported 時顯示臨床答案；缺直接證據 regex 降為備援並擴充改寫。
# ----------------------------------------------------------------------------------------------------

import re


SCHEMA = "rootmedicals-medpilot-answer.v1"
_SMALLTALK = {
    "hi", "hello", "hey", "goodmorning", "goodafternoon", "goodevening",
    "哈囉", "哈啰", "你好", "您好", "嗨", "在嗎", "早安", "午安", "晚安",
}
# 這道守衛擋的是「模型自己說沒有直接證據，系統卻照樣顯示成臨床答案」。
# 舊版是四個字面片語的子字串比對，配合 prompts.py 規則 5 要求模型寫出
# "lacking direct evidence"。但模型會改寫語序：實測 AF 抗凝那題回的是
# "Direct evidence is lacking regarding starting anticoagulation..."，
# 四個 pattern 一個都沒中，於是 Medpilot 回了 status=ok 的臨床答案，
# 而答案第一句自己說沒有直接證據 —— 正是這道守衛要擋的情況。
# 改成涵蓋兩種語序與中文說法（回答語言會跟著提問語言走）。
# 判斷刻意偏嚴：誤判只是少答一題，漏判則會顯示不該顯示的臨床內容。
# Round 2 M5-7（審查 F6）：上面的 regex 現在只是備援。主要依據是 ebm-rag 回傳的結構化欄位
# evidence_sufficiency（模型被要求必填 sufficient|limited|insufficient|none）；不是 "sufficient" 一律不答。
# 備援 regex 擴充到審查列出的改寫（little/limited/scarce direct evidence、direct data、
# 「evidence directly addressing … is lacking」、「no randomized trials have examined …」、中文證據不足/沒有隨機對照試驗）。
# 必須與 ebm-rag/rag_core/core4_ragging/evidence_gate.py 的 _NO_DIRECT_EVIDENCE_RE 保持同一套語意。
_ABSENCE = (r"lack(?:s|ing|ed)?|insufficient|inadequate|absence|absent|unavailable|missing|scarce|sparse|"
            r"limited|little|few|weak|minimal|not\s+available|not\s+established|unclear|uncertain")
_LINK = r"is|are|was|were|remains?|remained|appears?|seems?|has\s+been|have\s+been"
_DIRECT_NOUN = r"(?:evidence|data|studies|trials|research|literature)"
_TRIAL = r"(?:randomi[sz]ed\s+(?:controlled\s+)?trials?|controlled\s+trials?|rcts?|clinical\s+trials?|trials?|studies)"
_EXAMINED = r"(?:examined|evaluated|addressed|assessed|investigated|tested|compared|studied|looked\s+at)"
# 中間允許的字刻意用 [A-Za-z]+ 而非 \w+：遇到標點就斷開，
# 才不會把「no benefit; direct evidence supports ...」誤判成缺證據。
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
    # Round 2 Fix-2（審查 N6）：間接證據與專家意見的常見說法（與 ebm-rag evidence_gate 同步）。
    r"|\bextrapolat(?:ed|es|ing|ion)\s+(?:from|to)\b"
    r"|\bhead[-\s]to[-\s]head\s+(?:comparisons?|trials?|studies|data)(?:\s+[A-Za-z]+){0,3}\s+(?:have|has|were|was|are|is)\s+(?:not|never)\b"
    r"|\bno\s+head[-\s]to[-\s]head\b"
    r"|\b(?:based|relies|relying|rests|resting)\s+(?:only\s+|solely\s+|mainly\s+|largely\s+|primarily\s+)?on\s+expert\s+opinion"
    r"|\bexpert\s+opinion\s+(?:only|alone)\b"
    r"|\bdoes\s+not\s+(?:specifically\s+|directly\s+)?address(?:\s+[A-Za-z]+){0,2}\s+(?:population|patients?|group|setting|question)"
    r"|(?:外推|專家意見|专家意见)",
    re.IGNORECASE,
)

# 審查 N4：證據等級只看被引用 chunk 的 retrieval metadata（與 ebm-rag evidence_gate 同一套門檻；各服務不跨 import）。
_GREEN_SIX_S = frozenset({"System", "Summaries", "Syntheses"})
_GREEN_OCEBM = frozenset({"Level_1", "Level_2"})
_OCEBM_ORDER = ("Level_1", "Level_2", "Level_3", "Level_4", "Level_5")
_GRADE_ORDER = ("Grade_A", "Grade_B", "Grade_C")
LOW_GRADE_WARNING = {
    "code": "low_grade_evidence",
    "message": "至少一段回答只引用低等級證據（依檢索資料記錄的證據等級，不是模型自評），請謹慎解讀。",
}


def _rag_gates_passed(rag_result):
    """Round 2（M5-2 / M5-7）：ebm-rag 的結構化判斷必須全部通過才顯示臨床答案。

    - evidence_sufficiency 必須是 "sufficient"（缺欄位＝舊版或模型沒回答 → 不答）。
    - production claim gate（claim_verify.verdict）必須是 "pass"：每條意見與摘要句都被驗證支持。
    - 若 ebm-rag 回報了摘要句的驗證結果，它必須是 "supported"。
    """
    if str(rag_result.get("evidence_sufficiency") or "").strip().lower() != "sufficient":
        return False
    claim = rag_result.get("claim_verify") if isinstance(rag_result.get("claim_verify"), dict) else {}
    if str(claim.get("verdict") or "").strip().lower() != "pass":
        return False
    summary_support = rag_result.get("short_comment_claim_support")
    if summary_support is not None and str(summary_support).strip().lower() != "supported":
        return False
    if str(rag_result.get("short_comment") or "").strip() and summary_support is None:
        return False
    return True


def _normal_text(value, limit=4000):
    return str(value or "").strip()[:limit]


def _insufficient(query_id=""):
    return {
        "schema": SCHEMA,
        "status": "insufficient_evidence",
        "kind": "insufficient_evidence",
        "answer": "本地 EBM 索引目前沒有足夠且可追溯的直接證據，因此系統不使用模型既有知識補答。請改寫問題或等待新增合適文獻。",
        "sections": [],
        "citations": [],
        "warnings": [],
        "query_id": _normal_text(query_id, 120),
        "rag_called": True,
    }


def smalltalk_response(query):
    """Return a deterministic greeting only for exact short greetings; all other text goes to RAG."""
    normalized = re.sub(r"[\s\W_]+", "", str(query or "").strip().lower(), flags=re.UNICODE)
    if normalized not in _SMALLTALK:
        return None
    return {
        "schema": SCHEMA,
        "status": "ok",
        "kind": "smalltalk",
        "answer": "哈囉！我是 Medpilot。你可以詢問本地 EBM 索引涵蓋的臨床問題；醫療回答只會使用可追溯的本地證據。",
        "sections": [],
        "citations": [],
        "warnings": [],
        "query_id": "",
        "rag_called": False,
    }


def _contains_no_direct_evidence(text):
    # 不再 .lower()：regex 已帶 IGNORECASE，中文也不受大小寫影響。
    return bool(_NO_DIRECT_EVIDENCE_RE.search(_normal_text(text)))


def _chunk_meta(chunk, key):
    payload = chunk.get("payload") if isinstance(chunk.get("payload"), dict) else {}
    value = chunk.get(key)
    return value if value not in (None, "", "unknown") else payload.get(key)


def _retrieval_grade(cited_chunks):
    """(evidence_level, grade, strength) of one section, from retrieval metadata of the chunks it cites."""
    levels = {_chunk_meta(chunk, "ocebm_level") for chunk in cited_chunks}
    level = next((item for item in _OCEBM_ORDER if item in levels), "unknown")
    grades = set()
    for chunk in cited_chunks:
        raw = _normal_text(_chunk_meta(chunk, "grade_baseline"), 20)
        grades.add(raw if raw in _GRADE_ORDER else f"Grade_{raw}" if raw in {"A", "B", "C"} else "unknown")
    grade = next((item for item in _GRADE_ORDER if item in grades), "unknown")
    high = any(_chunk_meta(chunk, "six_s_level") in _GREEN_SIX_S or _chunk_meta(chunk, "ocebm_level") in _GREEN_OCEBM
               for chunk in cited_chunks)
    return level, grade, "high_grade" if high else "low_grade"


# 審查 NEW-4：醫師端只顯示 pipeline 自己的代碼，文字固定；模型寫的 warning（model_reported_warning）不顯示。
# 順序就是優先序：安全相關排最前面，避免被其他提醒擠出前 5 則。
WARNING_TEXT = {
    "contraindication_hard_gate": "偵測到明確禁忌或病人端高風險（例如活動性出血），請先覆核再做處置決定。",
    # Fix 9（擁有者決定 OD-19）：問題裡有沒被明確否定的出血相關字 → 至少黃燈。
    "patient_bleeding_word_review": "問題裡提到可能與出血有關的字詞，系統無法確定已排除出血，請先覆核病人狀況再參考。",
    "contraindication_caution_detected": "引用的文獻提到禁忌症或出血風險，請確認病人個別風險。",
    "icd_dx_mismatch": "ICD-10 診斷碼與評估內容不一致，請先確認診斷。",
    "claim_not_supported_by_high_grade_evidence": "至少一項主張只被低等級證據支持。",
    "claim_verification_failed": "至少一項主張未被其引用的證據支持。",
    "claim_verifier_unavailable": "主張驗證暫時無法執行。",
    "model_reports_lacking_direct_evidence": "回答本身指出缺乏直接證據。",
    "evidence_sufficiency_missing": "回答沒有說明證據是否足夠。",
    "no_cited_evidence": "回答沒有引用可追溯的證據。",
    "summary_claim_missing": "回答缺少可驗證的結論句。",
    "too_many_claims_to_verify": "主張數量超過驗證上限。",
    "claim_verifier_not_independent": "主張驗證器與生成模型相同，不算獨立驗證。",
    "unverified_alternatives_withheld": "模型提出的替代方案未經驗證，未顯示。",
    "retrieval_not_ready_or_empty": "證據索引尚未就緒或沒有找到相關段落。",
    # icd_missing 刻意不列：自由問答本來就沒有 ICD-10 碼，ebm-rag 每次都附這個代碼，
    # 顯示「這裡正常」只會讓醫師習慣忽略「請注意」區（UX 基準：警示疲勞）。
}
MAX_WARNINGS = 5


def _hard_gate_hit(rag_result):
    """ebm-rag 的硬閘門（病人端禁忌或文獻明寫的硬禁忌）有沒有命中。"""
    if str(rag_result.get("light_color") or "").strip().lower() == "orange":
        return True
    warnings = rag_result.get("warnings")
    return any(isinstance(item, dict) and item.get("code") == "contraindication_hard_gate"
               for item in (warnings if isinstance(warnings, list) else []))


def _has_warning(rag_result, code):
    warnings = rag_result.get("warnings")
    return any(isinstance(item, dict) and item.get("code") == code
               for item in (warnings if isinstance(warnings, list) else []))


def _display_warnings(raw_warnings):
    codes = []
    for warning in raw_warnings if isinstance(raw_warnings, list) else []:
        code = _normal_text(warning.get("code"), 100) if isinstance(warning, dict) else ""
        if code in WARNING_TEXT and code not in codes:
            codes.append(code)
    order = list(WARNING_TEXT)
    codes.sort(key=order.index)
    return [{"code": code, "message": WARNING_TEXT[code]} for code in codes]


def _citation_from_source(source, chunk):
    if not isinstance(source, dict) or not isinstance(chunk, dict):
        return None
    chunk_id = _normal_text(source.get("chunk_id"), 300)
    if not chunk_id or chunk_id != _normal_text(chunk.get("chunk_id"), 300):
        return None

    payload = chunk.get("payload") if isinstance(chunk.get("payload"), dict) else {}
    paper_id = _normal_text(source.get("paper_id") or chunk.get("paper_id") or payload.get("paper_id"), 200)
    if not paper_id:
        return None

    citation = {"paper_id": paper_id, "chunk_id": chunk_id}
    for key in ("pmid", "doi"):
        supplied = _normal_text(source.get(key), 240)
        retrieved = _normal_text(chunk.get(key) or payload.get(key), 240)
        if supplied and supplied != retrieved:
            return None
        citation[key] = supplied or retrieved or None

    citation["title"] = _normal_text(
        payload.get("guideline_title") or payload.get("citation_text") or payload.get("filename") or paper_id,
        500,
    )
    # 被引用段落的原文（retrieval 端的 chunk 文字，不是模型轉述），讓醫師一鍵核對。
    citation["excerpt"] = _normal_text(chunk.get("text") or payload.get("text"), 1200)
    level, grade, strength = _retrieval_grade([chunk])
    citation["evidence_level"] = level
    citation["evidence_strength"] = strength
    year = chunk.get("year") or payload.get("year") or payload.get("publication_year")
    citation["year"] = _normal_text(year, 10) or None
    score = source.get("score")
    citation["score"] = float(score) if isinstance(score, (int, float)) and not isinstance(score, bool) else None
    return citation


def build_medpilot_response(rag_result):
    """Convert validated RAG output; any untraceable clinical section makes the whole answer fail closed."""
    if not isinstance(rag_result, dict):
        return _insufficient()
    query_id = rag_result.get("query_id")
    comments = rag_result.get("rag_comments")
    chunks = ((rag_result.get("retrieval") or {}).get("chunks")) if isinstance(rag_result.get("retrieval"), dict) else None
    if rag_result.get("status") != "ok" or not isinstance(comments, list) or not comments or not isinstance(chunks, list):
        return _insufficient(query_id)
    if not _rag_gates_passed(rag_result):
        return _insufficient(query_id)

    chunk_map = {
        _normal_text(chunk.get("chunk_id"), 300): chunk
        for chunk in chunks
        if isinstance(chunk, dict) and _normal_text(chunk.get("chunk_id"), 300)
    }
    summary = _normal_text(rag_result.get("short_comment"), 3000)
    if not chunk_map or _contains_no_direct_evidence(summary):
        return _insufficient(query_id)

    citations = []
    citation_indexes = {}
    sections = []
    for comment in comments:
        if not isinstance(comment, dict):
            return _insufficient(query_id)
        text = _normal_text(comment.get("comment"), 8000)
        sources = comment.get("sources")
        if not text or _contains_no_direct_evidence(text) or not isinstance(sources, list) or not sources:
            return _insufficient(query_id)

        indexes = []
        cited_chunks = []
        for source in sources:
            chunk_id = _normal_text(source.get("chunk_id"), 300) if isinstance(source, dict) else ""
            citation = _citation_from_source(source, chunk_map.get(chunk_id))
            if citation is None:
                return _insufficient(query_id)
            cited_chunks.append(chunk_map[chunk_id])
            if chunk_id not in citation_indexes:
                citation_indexes[chunk_id] = len(citations) + 1
                citations.append(citation)
            indexes.append(citation_indexes[chunk_id])

        # 審查 N4：不複製模型自報的 comment.evidence_level / comment.grade。
        # 審查 NEW-2：等級來自「支持」這段的 chunk（ebm-rag 依驗證結果設定），不是引用的最強 chunk。
        cited_ids = {_normal_text(chunk.get("chunk_id"), 300) for chunk in cited_chunks}
        supporting_ids = [_normal_text(cid, 300) for cid in comment.get("supporting_chunk_ids") or []
                          if isinstance(cid, str)] if isinstance(comment.get("supporting_chunk_ids"), list) else []
        if not supporting_ids or not set(supporting_ids).issubset(cited_ids):
            return _insufficient(query_id)
        evidence_level, grade, strength = _retrieval_grade([chunk_map[cid] for cid in supporting_ids])
        sections.append({
            "topic": _normal_text(comment.get("topic") or "Evidence summary", 300),
            "text": text,
            "evidence_level": evidence_level,
            "grade": grade,
            "evidence_strength": strength,
            "citation_indexes": list(dict.fromkeys(indexes)),
            "supporting_citation_indexes": [citation_indexes[cid] for cid in dict.fromkeys(supporting_ids)],
        })

    if not summary:
        summary = sections[0]["text"]
    # 審查 NEW-2：摘要句也要被高等級 chunk 支持（ebm-rag 設定的 short_comment_supporting_chunk_ids）。
    headline_ids = rag_result.get("short_comment_supporting_chunk_ids")
    headline_ids = [cid for cid in headline_ids if isinstance(cid, str) and cid in citation_indexes] \
        if isinstance(headline_ids, list) else []
    _, _, headline_strength = _retrieval_grade([chunk_map[cid] for cid in headline_ids]) if headline_ids else (None, None, "low_grade")
    evidence_grade = "high_grade" if headline_strength == "high_grade" and all(
        section["evidence_strength"] == "high_grade" for section in sections) else "low_grade"
    warnings = _display_warnings(rag_result.get("warnings"))
    if evidence_grade == "low_grade":
        warnings.insert(0, dict(LOW_GRADE_WARNING))
    # 證據：docs/commercial-grade/EVIDENCE.md EV-RM-OD19、EV-RM-F9-01。
    # Fix 9（擁有者決定 OD-19）：ebm-rag 第三層（沒被明確否定的出血相關字）→ 前端最多黃燈；警示放第一則。
    safety_caution = _has_warning(rag_result, "patient_bleeding_word_review")
    if safety_caution:
        warnings = [item for item in warnings if item["code"] != "patient_bleeding_word_review"]
        warnings.insert(0, {"code": "patient_bleeding_word_review", "message": WARNING_TEXT["patient_bleeding_word_review"]})
    # Fix 5（審查 r3b H-1）：問題描述的病人命中病人端硬禁忌 → 先覆核；禁忌警示放第一則（不會被擠出前 5 則）。
    safety_review = _hard_gate_hit(rag_result)
    if safety_review:
        warnings = [item for item in warnings if item["code"] != "contraindication_hard_gate"]
        warnings.insert(0, {"code": "contraindication_hard_gate", "message": WARNING_TEXT["contraindication_hard_gate"]})
    warnings = warnings[:MAX_WARNINGS]

    return {
        "schema": SCHEMA,
        "status": "ok",
        "kind": "evidence_answer",
        "answer": summary,
        "sections": sections,
        "citations": citations,
        "warnings": warnings,
        "evidence_grade": evidence_grade,
        "safety_review": safety_review,
        "safety_caution": safety_caution,
        "answer_citation_indexes": [citation_indexes[cid] for cid in dict.fromkeys(headline_ids)],
        "query_id": _normal_text(query_id, 120),
        # 這裡刻意不回 light_color。燈號是「病歷 + ICD + 處置」三者齊全時的判讀結果，
        # Medpilot 是沒有病歷 context 的自由問答，ebm-rag 一律回 yellow 並附
        # icd_missing —— 那不是證據品質的判斷，只是「這裡本來就沒有 ICD」。
        # 瀏覽器端 appendEvidenceAnswer 從來沒有渲染它，留著只會誤導 API 使用者。
        "rag_called": True,
    }
