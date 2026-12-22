# 檔案路徑: rootmedicals-a/llmxx-client/apps/thin-capture-client/src/llmxx_client_thin_capture/doctor_alert_widget.py
# 產生時間: 2026-06-25 16:30 +08:00
# 版本: v0.11（2026-12-12, Fix 6，審查 r3c H-1）：綠燈說明改成禁忌檢查的實際範圍（只查出血與過敏性休克的常見寫法），
#   不再宣稱沒有偵測到禁忌（那句話比閘門的實際範圍大）；展開區第一行是和網頁相同的範圍說明（GREEN_SCOPE_NOTE）。
# 前版: v0.10（2026-12-12, Fix 5，審查 r3b C-1）：server 截短的病歷欄位在浮窗標「已截斷」（Tx/Dx 後加 …，詳情第一行說明）。
# 前版: v0.9（2026-12-12, SAI 稽核 r1 H-3：浮窗前端驗收和網頁一樣嚴格）：
#       1. 所有顯示文字的 QLabel 一律 PlainText：HIS 畫面 OCR 來的 Dx／Tx 不會被 Qt 當 HTML 畫（F7）。
#       2. 視窗大小（任何字級、收合或展開）都夾在目前螢幕可用範圍內（F4）。
#       3. 新增「詳情與來源」按鈕：只用鍵盤也能打開詳情與文獻連結；字級、說明欄等元件都有讀得出來的名稱（F5）。
#       測試：llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py（W1～W7）。
# 前版: v0.8（2026-12-12, Round 3 Fix-4，審查 r3a M2）：
#       1. 灰燈和網頁同一個意思：gray =「○ 無法判讀」；送出後等待中另用 pending「… 處理中」（不再借用 gray）。
#       2. 只有橘燈（先覆核）才 always-on-top；其他燈號是一般視窗，不擋 HIS。
#       3. 採用／不採用（含原因）直接回饋到 llmxx-server 的 POST /api/sessions/{id}/feedback（同一把工作站金鑰）。
#       4. 文獻來源是可點的連結，打開網頁版結果頁（/demo/latest，同一把工作站金鑰登入）看引用原文。
# 前版: v0.7（2026-12-11, Round 3 Fix-3）：燈號與網頁共用同一套（綠 ✓ 可參考／黃 ! 需確認／橘 ⛔ 先覆核／灰 ○ 無法判讀）；
#       系統錯誤（red）與任何不認得的燈號都顯示灰色「無法判讀」，不再用紅色或退回黃燈；
#       移除依診斷關鍵字寫死的臨床建議（過敏性鼻炎用藥、AF 抗凝處置），展開區只引用醫師原文與系統檢查結果。
# 前版: v0.6-Round 2 Fix-2 新 reason code 文字（evidence_not_cited_high_grade）
# 模組定位:
#   醫師端提醒浮窗（只有橘燈才 always-on-top）。它不是工程 dashboard，而是 HIS 旁邊的臨床提示層。
# 主要責任:
#   1. 將 server response 的 final_gate/reason_codes 轉成醫師看得懂的中英文摘要。
#   2. 顯示綠/黃/橘/灰燈（系統錯誤也是灰色「無法判讀」）、Dx、ICD、Tx、短評與可展開詳情。
#   3. 支援拖移、收合/展開、語言切換，不阻擋 HIS 繼續操作。
# 呼叫來源:
#   tray_app 在 Ctrl+Alt+G 後收到 response 或 polling 更新時呼叫本 widget。
# 輸入契約:
#   response dict 需至少包含 clinical_parse、ebm、final_gate；缺欄位時以安全預設顯示。
# 輸出契約:
#   只更新本機 UI，不寫檔、不回傳臨床決策。
# 安全邊界:
#   浮窗只呈現 server final_gate，不自行判斷是否 evidence-backed。
#   摘要的優先序必須讓 ICD/A/P 錯配高於文獻缺失，避免橘燈原因被黃燈文字稀釋。
# 維護提醒:
#   - 這個畫面預設是給醫師看的，不是工程 dashboard；Session、reason_code、score 等追蹤資訊
#     只留在 diagnostics/server log，不得放進醫師展開區。
#   - 展開區前半段要回答醫師最自然的三個問題：診斷是否對、處置是否有依據、病人需要注意什麼。
#   - 新增 reason_code 時要同步 REASON_LABELS、TEXT 與 _clinical_comment() 的摘要優先序。
#   - 主題由 doctor_alert.theme 或 ROOTMEDICALS_ALERT_THEME 控制，控制台只傳設定，不改臨床判斷。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import html
import os
from typing import Any, Dict, Iterable, List, Optional, Tuple


LIGHT_LABELS = {
    # 燈號文字維持短句，避免浮窗寬度被撐開；詳細原因放在展開區。
    "zh": {
        "green": ("GREEN", "✓ 可參考", "#166534", "有高等級證據支持"),
        "yellow": ("YELLOW", "! 需確認", "#854d0e", "證據不足或未完整驗證"),
        "orange": ("ORANGE", "⛔ 先覆核", "#c2410c", "有禁忌或高風險，請先確認"),
        "gray": ("CANNOT ASSESS", "○ 無法判讀", "#4b5563", "資料不足或系統未完成，不是臨床判讀"),
        "red": ("CANNOT ASSESS", "○ 無法判讀", "#4b5563", "系統未完成，不是臨床判讀"),
        "pending": ("PENDING", "… 處理中", "#4b5563", "等待 EBM 結果"),
    },
    "en": {
        "green": ("GREEN", "✓ Can be referenced", "#166534", "Supported by high-grade evidence"),
        "yellow": ("YELLOW", "! Check first", "#854d0e", "Evidence incomplete or not fully verified"),
        "orange": ("ORANGE", "⛔ Review first", "#c2410c", "Contraindication or high risk"),
        "gray": ("CANNOT ASSESS", "○ Cannot assess", "#4b5563", "Not enough data or system did not finish; not a clinical judgement"),
        "red": ("CANNOT ASSESS", "○ Cannot assess", "#4b5563", "System did not finish; not a clinical judgement"),
        "pending": ("PENDING", "… Working", "#4b5563", "Waiting for EBM result"),
    },
}

TEXT = {
    # 這裡放醫師會看到的語言，不放工程內部錯誤原文。
    # API 回傳的 reason_code 仍會在展開區保留，方便工程師對照 log。
    "zh": {
        "title": "RootMedicals EBM 提醒",
        "waiting": "等待 Ctrl+Alt+G",
        "dx": "診斷",
        "icd": "ICD",
        "tx": "處置",
        "click_expand": "點擊展開",
        "click_collapse": "點擊收合",
        "hide": "隱藏",
        "minimize": "最小化",
        "close": "關閉",
        "zoom_out": "縮小字",
        "zoom_in": "放大字",
        "language_button": "EN",
        "progress_default": "正在整理病歷並比對 EBM。",
        "busy": "上一筆仍在處理，請稍候。",
        "error_prefix": "流程錯誤",
        "review_details": "覆核資訊",
        "status": "狀態",
        "light": "燈號",
        "display": "顯示模式",
        "evidence_backed": "證據支持",
        "hx": "病史摘要",
        "reason_codes": "系統原因代碼",
        "hard_fails": "必要覆核原因",
        "scores": "分數",
        "evidence": "文獻來源",
        "warnings": "提醒",
        "alternatives": "可考慮方向",
        "reason": "原因",
        "clinical_summary": "判讀結論",
        "clinical_clues": "臨床分析",
        "diagnosis_review": "診斷與 ICD-10",
        "plan_fit": "建議方案",
        "patient_counseling": "用藥與衛教提醒",
        "plan_review": "處置與 EBM 支持",
        "source_trace": "文獻依據",
        "review_required": "需要醫師覆核",
        "safety_review": "安全提醒",
        "system_tracking": "系統追蹤",
        "evidence_yes": "目前可追溯到文獻/指南來源。",
        "evidence_no": "目前尚未達到可直接採用的文獻支持門檻。",
        "green_action": "可作為處置參考；仍請依個案症狀、過敏史、禁忌症與院內規範調整。",
        "yellow_action": "請補齊 ICD-10 或確認文獻依據後再採用。",
        "orange_action": "請先修正診斷分類或處置方向，再重新送審。",
        "no_evidence": "目前沒有可顯示的文獻來源。",
        "none": "-",
        "green_comment": "與證據一致；綠燈不代表沒有禁忌，請核對病史。",
        "yellow_comment": "目前資訊不足或文獻支持尚未完整，建議醫師人工確認後再採用。",
        "orange_comment": "系統偵測到可能風險，請先覆核診斷、處置與禁忌症。",
        "red_comment": "EBM 流程未完成，請檢查系統或改由人工判讀。",
        "pending_comment": "正在擷取病歷並等待 EBM 回覆。",
        "gray_comment": "這次無法判讀（資料不足或系統未完成），不是臨床判讀，請以人工判斷為準。",
        "feedback_question": "這個提醒你採用嗎？",
        "feedback_accept": "採用",
        "feedback_override": "不採用",
        "feedback_send_override": "送出不採用",
        "feedback_comment": "說明（選「其他」時必填）",
        "feedback_saved_accepted": "已記錄：採用。",
        "feedback_saved_overridden": "已記錄：不採用。",
        "feedback_failed": "回饋沒有送出，請稍後再試或到網頁版結果頁回饋。",
        "feedback_choose_reason": "不採用時請選一個原因。",
        "feedback_need_comment": "選「其他」時請寫一句說明。",
        "open_result_page": "點文獻名稱會打開網頁版結果頁，可看引用原文。",
        "details_open": "詳情與來源",
        "details_close": "收合詳情",
        "detail_box_name": "詳情與文獻來源",
        "rag_timeout": "EBM 查詢逾時，請稍後重試或人工確認。",
        "sources_missing": "目前缺少可追溯文獻來源，需人工確認。",
        "comments_missing": "目前缺少 EBM 摘要說明，需人工確認。",
        "provider_unavailable": "上游模型暫時不可用，請以人工判斷為準。",
        "server_response_timeout": "系統已送出，正在等待 EBM 回覆。",
        "invalid_payload": "未擷取到足夠病歷內容，請確認 HIS 畫面後重試。",
        "server_http_error": "伺服器回應異常，請確認流程後重試。",
        "icd_missing": "尚未讀到 ICD-10 分類，需人工確認。",
        "icd_dx_mismatch": "ICD-10 與診斷文字明顯不一致，請先覆核。",
        "icd_tx_mismatch": "ICD-10/診斷與處置方向明顯不一致，請先覆核。",
        "icd_dx_not_confirmed_by_assessment_text": "診斷文字未明確支持 ICD-10 分類，需人工確認。",
        "icd_unknown_family": "ICD-10 分類尚未在展示詞庫中確認，需人工確認。",
    },
    "en": {
        "title": "RootMedicals EBM Alert",
        "waiting": "Waiting for Ctrl+Alt+G",
        "dx": "Diagnosis",
        "icd": "ICD",
        "tx": "Plan",
        "click_expand": "Click to expand",
        "click_collapse": "Click to collapse",
        "hide": "Hide",
        "minimize": "Minimize",
        "close": "Close",
        "zoom_out": "Smaller",
        "zoom_in": "Larger",
        "language_button": "中文",
        "progress_default": "Reading the chart and checking EBM support.",
        "busy": "The previous review is still running.",
        "error_prefix": "Workflow error",
        "review_details": "Review Details",
        "status": "Status",
        "light": "Light",
        "display": "Display mode",
        "evidence_backed": "Evidence-backed",
        "hx": "History summary",
        "reason_codes": "System reason codes",
        "hard_fails": "Required review reasons",
        "scores": "Scores",
        "evidence": "Evidence sources",
        "warnings": "Warnings",
        "alternatives": "Possible alternatives",
        "reason": "Reason",
        "clinical_summary": "Conclusion",
        "clinical_clues": "Clinical Analysis",
        "diagnosis_review": "Diagnosis and ICD-10",
        "plan_fit": "Recommended Actions",
        "patient_counseling": "Medication and Counseling Notes",
        "plan_review": "Plan and EBM Support",
        "source_trace": "Literature",
        "review_required": "Physician Review Needed",
        "safety_review": "Safety Notes",
        "system_tracking": "System Tracking",
        "evidence_yes": "Traceable literature/guideline sources are available.",
        "evidence_no": "Evidence support has not reached the direct-use threshold.",
        "green_action": "May be used as a reference; still adjust for symptoms, allergy history, contraindications, and local policy.",
        "yellow_action": "Complete ICD-10 or confirm evidence support before use.",
        "orange_action": "Correct the diagnosis category or treatment direction, then review again.",
        "no_evidence": "No traceable evidence source is available yet.",
        "none": "-",
        "green_comment": "Consistent with the evidence; green does not rule out contraindications.",
        "yellow_comment": "Evidence support is incomplete or the chart is insufficient; physician review is recommended before use.",
        "orange_comment": "A possible safety risk was detected; review the diagnosis, plan, and contraindications first.",
        "red_comment": "The EBM workflow did not complete; check the system or use manual review.",
        "pending_comment": "Capturing the chart and waiting for the EBM response.",
        "gray_comment": "Cannot assess this time (not enough data or the system did not finish); this is not a clinical judgement.",
        "feedback_question": "Do you accept this alert?",
        "feedback_accept": "Accept",
        "feedback_override": "Do not accept",
        "feedback_send_override": "Send",
        "feedback_comment": "Comment (required for Other)",
        "feedback_saved_accepted": "Recorded: accepted.",
        "feedback_saved_overridden": "Recorded: not accepted.",
        "feedback_failed": "Feedback was not sent; try again later or use the web result page.",
        "feedback_choose_reason": "Choose a reason.",
        "feedback_need_comment": "Write a short comment for Other.",
        "open_result_page": "Click a source title to open the web result page with the cited text.",
        "details_open": "Details & sources",
        "details_close": "Hide details",
        "detail_box_name": "Details and sources",
        "rag_timeout": "The EBM query timed out; retry later or review manually.",
        "sources_missing": "Traceable evidence sources are missing; manual review is needed.",
        "comments_missing": "The EBM summary is missing; manual review is needed.",
        "provider_unavailable": "The upstream model is temporarily unavailable; use clinical judgment.",
        "server_response_timeout": "The request was sent; waiting for the EBM response.",
        "invalid_payload": "Not enough chart text was captured; check the HIS screen and retry.",
        "server_http_error": "The server returned an error; check the workflow and retry.",
        "icd_missing": "ICD-10 classification was not captured; manual review is needed.",
        "icd_dx_mismatch": "ICD-10 and assessment text clearly conflict; review first.",
        "icd_tx_mismatch": "ICD-10/diagnosis and treatment plan clearly conflict; review first.",
        "icd_dx_not_confirmed_by_assessment_text": "Assessment text does not clearly confirm the ICD-10 anchor; review is needed.",
        "icd_unknown_family": "ICD-10 family is not confirmed in the demo dictionary; review is needed.",
    },
}

REASON_LABELS = {
    # reason_code 是 server contract；label 是醫師可讀文字。
    # 若只改 label 不改 code，不會破壞後端或既有測試。
    "zh": {
        "claim_support_below_evidence_backed_threshold": "文獻支持度未達可直接採用門檻",
        "demo_verifier_not_pass": "展示驗證未完全通過",
        "demo_payload_not_allowed": "展示資料不可在正式環境顯示為證據支持",
        "summary_claim_not_verified": "摘要句未通過文獻驗證",
        "evidence_not_cited_high_grade": "有主張沒有引用到高等級證據",
        "evidence_sufficiency_not_confirmed": "模型未確認直接證據充分",
        "rag_comments_missing": "缺少 EBM 摘要說明",
        "sources_missing": "缺少可追溯文獻來源",
        "rag_timeout": "EBM 查詢逾時",
        "provider_unavailable": "上游模型暫時不可用",
        "server_response_timeout": "已送出，等待 EBM 回覆",
        "invalid_payload": "未擷取到足夠病歷內容",
        "server_http_error": "伺服器回應異常",
        "icd_missing": "尚未讀到 ICD-10 分類",
        "icd_dx_mismatch": "ICD-10 與診斷不一致",
        "icd_tx_mismatch": "ICD-10/診斷與處置方向不一致",
        "icd_dx_not_confirmed_by_assessment_text": "診斷文字未明確支持 ICD-10",
        "icd_unknown_family": "ICD-10 分類未確認",
        "clinical_text_truncated": "病歷有欄位太長，只用了前段（已截斷）",
        "patient_context_bleeding_word_review": "病歷有沒被明確否定的出血相關字詞，請覆核病史（不是禁忌判斷）",
    },
    "en": {
        "claim_support_below_evidence_backed_threshold": "Evidence support is below the direct-use threshold",
        "demo_verifier_not_pass": "Demo verifier did not fully pass",
        "demo_payload_not_allowed": "Demo output cannot be shown as evidence-backed outside dev",
        "summary_claim_not_verified": "The summary sentence was not verified against the evidence",
        "evidence_not_cited_high_grade": "At least one claim does not cite high-grade evidence",
        "evidence_sufficiency_not_confirmed": "The model did not confirm sufficient direct evidence",
        "rag_comments_missing": "EBM summary is missing",
        "sources_missing": "Traceable evidence sources are missing",
        "rag_timeout": "EBM query timed out",
        "provider_unavailable": "Upstream model is temporarily unavailable",
        "server_response_timeout": "Sent; waiting for EBM response",
        "invalid_payload": "Not enough chart text was captured",
        "server_http_error": "Server returned an error",
        "icd_missing": "ICD-10 classification was not captured",
        "icd_dx_mismatch": "ICD-10 conflicts with the diagnosis",
        "icd_tx_mismatch": "ICD-10/diagnosis conflicts with the plan",
        "icd_dx_not_confirmed_by_assessment_text": "Assessment does not clearly confirm ICD-10",
        "icd_unknown_family": "ICD-10 family is not confirmed",
        "clinical_text_truncated": "A chart field was too long; only its start was used (truncated)",
        "patient_context_bleeding_word_review": "The record has a bleeding-related word that is not clearly negated; "
                                                "check the history (this is not a contraindication finding)",
    },
}

SCORE_LABELS = {
    "zh": {
        "semantic_alignment_score": "病歷與診斷處置一致度",
        "evidence_support_score": "文獻支持度",
        "conflict_score": "衝突訊號",
        "risk_score": "風險訊號",
        "claim_support": "主張支持判斷",
        "demo_verifier": "展示驗證",
    },
    "en": {
        "semantic_alignment_score": "Chart-plan alignment",
        "evidence_support_score": "Evidence support",
        "conflict_score": "Conflict signal",
        "risk_score": "Risk signal",
        "claim_support": "Claim support",
        "demo_verifier": "Demo verifier",
    },
}

THEMES = {
    # 主題只處理視覺，不改燈號與臨床文字。現場 demo 可以換底色，但不能因此改變 final_gate。
    "white": {
        "window": "rgba(255,255,255,246)",
        "border": "#cbd5e1",
        "text": "#0f172a",
        "muted": "#64748b",
        "button_bg": "#f8fafc",
        "detail_bg": "#f8fafc",
        "detail_text": "#0f172a",
        "detail_border": "#e2e8f0",
    },
    "microsoft_dark": {
        "window": "rgba(32,32,32,246)",
        "border": "#3b3b3b",
        "text": "#f3f3f3",
        "muted": "#b7b7b7",
        "button_bg": "#2d2d30",
        "detail_bg": "#1e1e1e",
        "detail_text": "#f3f3f3",
        "detail_border": "#505050",
    },
    "black": {
        "window": "rgba(0,0,0,246)",
        "border": "#334155",
        "text": "#f8fafc",
        "muted": "#cbd5e1",
        "button_bg": "#111827",
        "detail_bg": "#020617",
        "detail_text": "#e5e7eb",
        "detail_border": "#475569",
    },
}

THEME_ALIASES = {
    "": "white",
    "light": "white",
    "white": "white",
    "microsoft": "microsoft_dark",
    "microsoft_dark": "microsoft_dark",
    "ms_dark": "microsoft_dark",
    "dark": "black",
    "black": "black",
}


def _safe_str(value: Any, default: str = "-") -> str:
    text = str(value or "").strip()
    return text if text else default


def _as_dict(value: Any) -> Dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _format_list(values: Iterable[Any], empty_text: str = "-") -> str:
    items = [str(item).strip() for item in values if str(item or "").strip()]
    return "\n".join(f"- {item}" for item in items) if items else empty_text


def _format_reason_list(values: Iterable[Any], lang: str, empty_text: str = "-") -> str:
    labels = REASON_LABELS[lang]
    items: List[str] = []
    for value in values:
        code = str(value or "").strip()
        if not code:
            continue
        label = labels.get(code, "")
        items.append(f"- {label} ({code})" if label else f"- {code}")
    return "\n".join(items) if items else empty_text


def _format_clinical_reason_list(values: Iterable[Any], lang: str, empty_text: str = "-") -> str:
    labels = REASON_LABELS[lang]
    items: List[str] = []
    for value in values:
        code = str(value or "").strip()
        if not code:
            continue
        items.append(f"- {labels.get(code, code)}")
    return "\n".join(items) if items else empty_text


def _first_text(*values: Any, default: str = "-") -> str:
    for value in values:
        text = str(value or "").strip()
        if text:
            return text
    return default


def _clip_text(value: Any, max_length: int = 86, default: str = "-") -> str:
    text = _safe_str(value, default)
    if len(text) <= max_length:
        return text
    return text[: max_length - 3].rstrip() + "..."


def _bool_text(value: Any, lang: str) -> str:
    if isinstance(value, bool):
        if lang == "zh":
            return "是" if value else "否"
        return "Yes" if value else "No"
    return _safe_str(value)


def _clinical_action_text(light: str, lang: str) -> str:
    text = TEXT[lang]
    if light == "green":
        return text["green_action"]
    if light == "orange":
        return text["orange_action"]
    if light == "red":
        return text["red_comment"]
    if light == "gray":
        return text["gray_comment"]
    if light == "pending":
        return text["pending_comment"]
    return text["yellow_action"]


def _resolve_theme(doctor_cfg: Dict[str, Any]) -> tuple[str, Dict[str, str]]:
    requested = _first_text(
        os.environ.get("ROOTMEDICALS_ALERT_THEME"),
        doctor_cfg.get("theme"),
        default="white",
    )
    key = THEME_ALIASES.get(str(requested or "").strip().lower(), "white")
    return key, THEMES[key]


def _theme_stylesheet(theme: Dict[str, str], scale: float = 1.0) -> str:
    # scale 讓醫師可在現場放大字級；只改字級與 padding，不動燈號顏色與臨床文字。
    base = max(9, round(12 * scale))
    btn = max(9, round(12 * scale))
    return f"""
        QWidget {{
            background: {theme["window"]};
            border: 1px solid {theme["border"]};
            border-radius: 8px;
            color: {theme["text"]};
            font-family: "Microsoft JhengHei UI", "Segoe UI", sans-serif;
            font-size: {base}px;
        }}
        QLabel {{ border: none; background: transparent; color: {theme["text"]}; }}
        QPushButton {{
            border: 1px solid {theme["border"]};
            border-radius: 4px;
            padding: 2px 6px;
            background: {theme["button_bg"]};
            color: {theme["text"]};
            font-size: {btn}px;
        }}
        QSizeGrip {{ background: transparent; border: none; width: 16px; height: 16px; }}
        QPlainTextEdit, QTextBrowser {{
            border: 1px solid {theme["detail_border"]};
            border-radius: 6px;
            background: {theme["detail_bg"]};
            color: {theme["detail_text"]};
            padding: 6px;
            font-family: "Microsoft JhengHei UI", "Segoe UI", sans-serif;
            font-size: {base}px;
        }}
        QScrollBar:vertical {{
            background: {theme["detail_bg"]};
            width: 12px;
        }}
        QScrollBar::handle:vertical {{
            background: {theme["border"]};
            border-radius: 4px;
            min-height: 24px;
        }}
    """


def _reason_set(final_gate: Dict[str, Any]) -> set[str]:
    values = []
    values.extend(_as_list(final_gate.get("reason_codes")))
    values.extend(_as_list(final_gate.get("hard_fail_reasons")))
    icd_gate = _as_dict(final_gate.get("icd_gate"))
    values.append(icd_gate.get("reason"))
    return {str(item or "").strip().lower() for item in values if str(item or "").strip()}


def _icd_anchor_text(clinical: Dict[str, Any], final_gate: Dict[str, Any]) -> str:
    icd_gate = _as_dict(final_gate.get("icd_gate"))
    code = _first_text(icd_gate.get("code"), clinical.get("icd10_code"), clinical.get("icd_code"), default="")
    label = _first_text(icd_gate.get("expected_label"), clinical.get("diagnosis_label"), clinical.get("icd_label"), default="")
    if code and label:
        return f"{code} {label}"
    return code or label or "-"


def _has_active_bleeding_anticoagulation(clinical: Dict[str, Any]) -> bool:
    clinical_text = " ".join(
        _safe_str(value, "")
        for value in (
            clinical.get("dx_text"),
            clinical.get("dx"),
            clinical.get("hx"),
            clinical.get("tx"),
        )
    ).lower()
    has_active_bleeding = any(term in clinical_text for term in ("active bleeding", "active gastrointestinal bleeding", "major bleeding"))
    has_anticoagulation = any(term in clinical_text for term in ("anticoagulation", "anticoagulant", "apixaban"))
    return has_active_bleeding and has_anticoagulation


# Fix 6（審查 r3c H-1、SAI 稽核 r3 H-1）：綠燈展開區第一行固定的範圍說明，與網頁 rm_ui.js GREEN_SCOPE_NOTE 同義。
GREEN_SCOPE_NOTE = {
    # Fix 7（審查 r3d H-1、SAI 稽核 r4 M-1）：分開「已寫出的出血事件」與「出血風險」，不再說「只認得常見寫法」。
    # Fix 9（擁有者決定 OD-19）：寫出第三層「沒被明確否定的出血相關字至少黃燈」，與 rm_ui.js 同義。
    # Fix 10（審查 r3f H-1）：說清楚第三層只認得字根表裡的字，表以外的寫法認不出來（以前的句子說得比程式多）。
    "zh": "綠燈不代表沒有禁忌。系統字根表裡、沒被明確否定的出血相關字（例如 血、bleed、hemo、melena、transfused、瘀青）至少是黃燈；"
          "字根表以外的寫法（例如沒列入的外語、只寫數值或影像描述）認不出來；"
          "橘燈只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克（另含字面寫出的抗凝禁忌）；"
          "出血風險狀態（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、"
          "懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。",
    "en": "Green does not mean there is no contraindication. A bleeding-related word from the system's stem list that is "
          "not clearly negated (for example blood, bleed, hemo-, melena, transfused, bruising) gives at least yellow; "
          "wordings outside the list (for example unlisted languages, numbers only, imaging descriptions) are not "
          "recognised; orange only recognises "
          "the bleeding wordings in its list and only looks for bleeding events already written in the record, "
          "anaphylaxis and a written anticoagulation contraindication; bleeding risk "
          "(ulcer, low platelets, coagulopathy, recent surgery, antiplatelet or anticoagulant co-use), lab values "
          "(Hb, platelets, INR), pregnancy, mechanical valves, kidney or liver failure, other drug allergies and "
          "drug interactions are not checked. Check the history yourself.",
}


def _clinical_comment(
    *,
    lang: str,
    light: str,
    final_gate: Dict[str, Any],
    ebm: Dict[str, Any],
    response: Dict[str, Any],
) -> str:
    text = TEXT[lang]
    reasons = _reason_set(final_gate)
    clinical = _as_dict(response.get("clinical_parse"))
    icd_anchor = _clip_text(_icd_anchor_text(clinical, final_gate), 72)
    dx_text = _clip_text(_first_text(clinical.get("dx_text"), clinical.get("dx"), default="-"), 72)
    tx_text = _clip_text(clinical.get("tx"), 92)
    raw_comment = _first_text(ebm.get("short_comment"), final_gate.get("reason"), response.get("error_code"), default="")
    raw_comment_lower = raw_comment.lower()

    # 程式筆記：摘要只放「醫師最需要先處理的主因」。ICD/A/P 這類硬錯配
    # 會造成橘燈，臨床風險高於文獻缺失，所以永遠排在 sources_missing 前面。
    if str(response.get("error_code") or "").strip() == "demo_fixture_disabled":
        if lang == "zh":
            return "目前連線的伺服器未啟用 Demo Fixture，已停止判讀；請由控制台啟動 Demo Fixture 後重試。"
        return "The connected server is not in Demo Fixture mode. Start Demo Fixture from the control panel and retry."
    if "icd_dx_mismatch" in reasons:
        if lang == "zh":
            return f"ICD 是 {icd_anchor}，但 A 欄是 {dx_text}，屬於 ICD-vs-A mismatch，請先覆核。"
        return f"ICD is {icd_anchor}, but the A field is {dx_text}; this is an ICD-vs-A mismatch. Review first."
    if "icd_tx_mismatch" in reasons:
        if lang == "zh":
            return f"ICD/A 是 {icd_anchor}，但處置欄是 {tx_text}，屬於 ICD-vs-P treatment mismatch，請先覆核。"
        return f"ICD/A is {icd_anchor}, but the plan is {tx_text}; this is an ICD-vs-P treatment mismatch. Review first."
    if "rag_orange_hard_gate" in reasons and _has_active_bleeding_anticoagulation(clinical):
        if lang == "zh":
            return "病歷記載活動性出血，但處置計畫要立即啟動抗凝血，兩者有安全衝突，請先覆核。"
        return "The chart records active bleeding while the plan starts anticoagulation now; these conflict. Review first."
    if "contraindication_not_respected" in reasons or "rag_orange_hard_gate" in reasons:
        return text["orange_comment"]
    if "timeout" in raw_comment_lower or "rag_timeout" in reasons:
        return text["rag_timeout"]
    if "provider_unavailable" in raw_comment_lower or "503" in raw_comment_lower:
        return text["provider_unavailable"]
    if "server_response_timeout" in reasons:
        return text["server_response_timeout"]
    if "invalid_payload" in reasons:
        return text["invalid_payload"]
    if "icd_missing" in reasons:
        return text["icd_missing"]
    if "icd_dx_not_confirmed_by_assessment_text" in reasons:
        return text["icd_dx_not_confirmed_by_assessment_text"]
    if "icd_unknown_family" in reasons:
        return text["icd_unknown_family"]
    if "claim_support_below_evidence_backed_threshold" in reasons:
        if lang == "zh":
            return "目前文獻支持度未達可直接採用門檻，需人工確認。"
        return "Evidence support is below the direct-use threshold; physician review is needed."
    if "sources_missing" in reasons:
        return text["sources_missing"]
    if "rag_comments_missing" in reasons:
        return text["comments_missing"]
    if light == "green":
        return text["green_comment"]
    if light == "orange":
        return text["orange_comment"]
    if light == "red":
        return text["red_comment"]
    if light == "gray":
        return text["gray_comment"]
    if light == "pending":
        return text["pending_comment"]
    return text["yellow_comment"]


def _extract_evidence_lines(ebm: Dict[str, Any], lang: str = "zh") -> List[str]:
    # 醫師畫面只呈現正式文獻名稱與書目資料；paper/chunk id 保留在 diagnostics，不放進 UI。
    lines: List[str] = []
    seen: set[tuple[str, str, str, str]] = set()
    comments = _as_list(ebm.get("rag_comments"))
    retrieval = _as_dict(ebm.get("retrieval"))
    chunks = {
        str(chunk.get("chunk_id")): chunk
        for chunk in _as_list(retrieval.get("chunks"))
        if isinstance(chunk, dict) and chunk.get("chunk_id")
    }

    def append_source(source: Dict[str, Any], chunk: Dict[str, Any]) -> None:
        payload = _as_dict(chunk.get("payload"))
        title = _first_text(
            source.get("title"),
            source.get("guideline_title"),
            chunk.get("title"),
            chunk.get("guideline_title"),
            payload.get("title"),
            payload.get("guideline_title"),
            source.get("citation_text"),
            chunk.get("citation_text"),
            payload.get("citation_text"),
            default="",
        )
        paper_id = _first_text(source.get("paper_id"), chunk.get("paper_id"), payload.get("paper_id"), default="")
        pmid = _first_text(source.get("pmid"), chunk.get("pmid"), payload.get("pmid"), default="")
        doi = _first_text(source.get("doi"), chunk.get("doi"), payload.get("doi"), default="")
        key = (paper_id.lower(), title.lower(), pmid.lower(), doi.lower())
        if key in seen:
            return
        seen.add(key)

        journal = _first_text(source.get("journal"), chunk.get("journal"), payload.get("journal"), default="")
        year = _first_text(source.get("publication_year"), chunk.get("publication_year"), payload.get("publication_year"), default="")
        volume = _first_text(source.get("volume"), chunk.get("volume"), payload.get("volume"), default="")
        issue = _first_text(source.get("issue"), chunk.get("issue"), payload.get("issue"), default="")
        pages = _first_text(source.get("pages"), chunk.get("pages"), payload.get("pages"), default="")
        citation = journal
        if year:
            citation = f"{citation}. {year}" if citation else year
        if volume:
            citation = f"{citation};{volume}" if citation else volume
        if issue:
            citation += f"({issue})"
        if pages:
            citation += f":{pages}"

        block = [title or ("文獻名稱未建檔" if lang == "zh" else "Literature title unavailable")]
        if citation:
            block.append(citation)
        identifiers = []
        if pmid:
            identifiers.append(f"PMID: {pmid}")
        if doi:
            identifiers.append(f"DOI: {doi}")
        if identifiers:
            block.append("｜".join(identifiers))
        lines.append("\n".join(block))

    for comment in comments:
        if not isinstance(comment, dict):
            continue
        sources = _as_list(comment.get("sources"))
        for source in sources:
            if not isinstance(source, dict):
                continue
            chunk_id = _safe_str(source.get("chunk_id"), "")
            chunk = chunks.get(chunk_id, {})
            append_source(source, chunk)

    if lines:
        return lines

    for chunk in chunks.values():
        append_source({}, chunk)
    return lines


def _clean_doctor_text(value: Any) -> str:
    text = _safe_str(value, "")
    for prefix in ["Demo Fixture：", "Demo fixture:", "Demo Fixture:", "展示 fixture："]:
        if text.startswith(prefix):
            text = text[len(prefix) :].strip()
    return text


def _extract_evidence_summary_lines(ebm: Dict[str, Any], lang: str) -> List[str]:
    out: List[str] = []
    for comment in _as_list(ebm.get("rag_comments")):
        if not isinstance(comment, dict):
            continue
        claim = _clean_doctor_text(comment.get("claim"))
        comment_text = _clean_doctor_text(comment.get("comment") or comment.get("summary"))
        if claim:
            out.append(f"- {claim}")
        if comment_text and comment_text != claim:
            out.append(f"- {comment_text}")
    if out:
        return out
    if lang == "zh":
        return ["- 目前尚無足夠的臨床摘要可顯示。"]
    return ["- No concise clinical evidence summary is available yet."]


def _clinical_guidance_lines(clinical: Dict[str, Any], final_gate: Dict[str, Any], light: str, lang: str) -> Dict[str, List[str]]:
    dx = _first_text(clinical.get("dx_text"), clinical.get("dx"), default="").lower()
    tx = _safe_str(clinical.get("tx"), "").lower()
    hx = _safe_str(clinical.get("hx"), "").lower()
    reasons = _reason_set(final_gate)
    zh = lang == "zh"

    if "icd_dx_mismatch" in reasons:
        return {
            "clues": [
                "- ICD-10 與 A 欄診斷指向不同疾病分類。" if zh else "- ICD-10 and the assessment point to different disease categories.",
                "- 請先確認是否選錯 ICD、或 A 欄是否尚未更新。" if zh else "- Confirm whether the ICD was selected incorrectly or the assessment was not updated.",
            ],
            "fit": [
                "- 在 ICD 與診斷未一致前，系統不會放行綠燈。" if zh else "- Green light is blocked until ICD and diagnosis align.",
            ],
            "counsel": [
                "- 先修正診斷分類，再決定處置與衛教內容。" if zh else "- Correct the diagnostic category before using the plan for patient counseling.",
            ],
        }

    if "icd_missing" in reasons:
        return {
            "clues": [
                "- SOAP 內容可判讀，但尚未取得 ICD-10 作為疾病分類錨點。" if zh else "- SOAP content is interpretable, but ICD-10 is missing as the disease anchor.",
            ],
            "fit": [
                "- 即使 A/P 看起來合理，缺 ICD 時仍需人工確認後才能採用。" if zh else "- Even if A/P appears reasonable, missing ICD requires physician confirmation.",
            ],
            "counsel": [
                "- 補上 ICD-10 後再重新送出，可避免診斷分類與文獻查詢錯位。" if zh else "- Add ICD-10 and rerun to avoid mismatch between diagnosis category and evidence lookup.",
            ],
        }

    # Round 3 Fix-3（UX benchmark P0）：這裡以前依診斷關鍵字寫死用藥與處置建議（例如鼻用類固醇是一線、暫緩抗凝血），
    # 不管 server 燈號或文獻有沒有支持都會顯示。客戶端不產生臨床建議：橘燈只引用醫師自己寫的 Hx/Tx 與系統檢查結果，
    # 下一步交給醫師；有文獻支持的內容只出現在「文獻依據」。
    if light == "orange":
        hx_raw = _clip_text(clinical.get("hx"), 120, "")
        tx_raw = _clip_text(clinical.get("tx"), 120, "")
        clues = []
        if hx_raw:
            clues.append(f"- 病歷記載（Hx）：{hx_raw}" if zh else f"- Chart history (Hx): {hx_raw}")
        if tx_raw:
            clues.append(f"- 目前處置（Tx）：{tx_raw}" if zh else f"- Current plan (Tx): {tx_raw}")
        clues.append("- 系統檢查判定這個處置與病人狀況有衝突或高風險。" if zh else "- The safety check found a conflict or high risk between this plan and the patient.")
        return {
            "clues": clues,
            "fit": [
                "- 橘燈表示這個處置暫不當成有證據支持的建議；系統不提供替代處置。" if zh else "- Orange means this plan is not treated as evidence-backed for now; the system does not suggest an alternative.",
            ],
            "counsel": [
                "- 請依臨床判斷與院內規範決定下一步；引用的文獻列在下方。" if zh else "- Decide the next step by clinical judgement and local policy; the cited literature is listed below.",
            ],
        }

    return {
        "clues": ["- 請依 SOAP、ICD-10 與病人風險因子綜合判斷。" if zh else "- Interpret SOAP, ICD-10, and patient risk factors together."],
        "fit": ["- 系統僅提供 evidence-backed 參考，不取代醫師臨床判斷。" if zh else "- The system provides evidence-backed reference and does not replace clinical judgment."],
        "counsel": ["- 依個案禁忌症、過敏史與院內規範調整處置。" if zh else "- Adjust the plan for contraindications, allergies, and local policy."],
    }


# Fix 5（審查 r3b C-1）：server 截短了哪些病歷欄位（clinical_parse.truncated_fields）；浮窗和網頁一樣標「已截斷」。
CUT_MARK = {"zh": "…（已截斷）", "en": "… (truncated)"}


def truncated_fields(response: Dict[str, Any]) -> List[str]:
    clinical = _as_dict(response.get("clinical_parse"))
    final_gate = _as_dict(response.get("final_gate"))
    values = _as_list(clinical.get("truncated_fields")) or _as_list(final_gate.get("truncated_fields"))
    return [str(item) for item in values if str(item or "").strip()]


def truncation_note(fields: List[str], lang: str) -> str:
    if not fields:
        return ""
    names = {"S": "S", "O": "O", "A": "A", "P": "P", "dx_text": "A", "diagnosis_label": "ICD",
             "normalized_diagnosis": "ICD"}
    shown = "、".join(dict.fromkeys(names.get(field, field) for field in fields)) if lang == "zh" else \
        ", ".join(dict.fromkeys(names.get(field, field) for field in fields))
    if lang == "zh":
        return (f"- 已截斷：病歷的 {shown} 欄位太長，畫面與文獻檢索只用了前段；禁忌檢查有讀全文，"
                "但這次不給綠燈，請核對完整病歷。")
    return (f"- Truncated: the {shown} field was too long; the screen and the evidence search used only its start. "
            "The contraindication check read the full text, but green is not shown; check the full chart.")


def _format_doctor_warning_list(values: Iterable[Any], lang: str) -> str:
    hidden_demo_codes = {"demo_fixture_enabled", "demo_only_not_live_rag"}
    visible = [item for item in values if str(item or "").strip() not in hidden_demo_codes]
    if visible:
        return _format_list(visible)
    if lang == "zh":
        return "- 系統沒有其他警示；仍請依病人個別狀況判斷。"
    return "- The system has no further warnings; still individualize to the patient."



# ---------------------------------------------------------------------------------------------------
# Round 3 Fix-4（審查 r3a M2）：燈號狀態、always-on-top、回饋與可點文獻都用純函式決定，方便不開視窗也能測。
# ---------------------------------------------------------------------------------------------------
CLINICAL_LIGHTS = ("green", "yellow", "orange")

# 和網頁版醫師頁（llmxx-server/static/demo_latest.html）同一組原因與文字。
OVERRIDE_REASONS = {
    "zh": (
        ("patient_differs", "病人狀況不同"),
        ("already_handled", "已經處理過"),
        ("evidence_not_applicable", "證據不適用這位病人"),
        ("system_error", "系統判讀錯誤（例如資料抓錯）"),
        ("other", "其他"),
    ),
    "en": (
        ("patient_differs", "Patient is different"),
        ("already_handled", "Already handled"),
        ("evidence_not_applicable", "Evidence does not apply to this patient"),
        ("system_error", "System read the chart wrong"),
        ("other", "Other"),
    ),
}
FEEDBACK_COMMENT_MAX = 500


def display_state(response: Dict[str, Any]) -> str:
    """One of green/yellow/orange/gray/red/pending. gray means "cannot assess", exactly as on the web page;
    a result that is still being processed (timeout fallback, display_mode=pending) is "pending", not gray."""
    final_gate = _as_dict(response.get("final_gate"))
    ebm = _as_dict(response.get("ebm"))
    light = _first_text(final_gate.get("light_color"), ebm.get("light_color"), default="red").lower()
    if light not in {"green", "yellow", "orange", "gray", "red"}:
        return "red"
    pending = (str(final_gate.get("display_mode") or "").lower() == "pending"
               or str(response.get("status") or "").lower() == "timeout_pending")
    if light == "gray" and pending:
        return "pending"
    return light


def stays_on_top(state: str) -> bool:
    """Only an orange alert (review first) may sit on top of the HIS; everything else is a normal window."""
    return state == "orange"


def feedback_session_id(response: Dict[str, Any], state: str) -> str:
    """Server session id that feedback can be sent to, or "" when feedback must not be offered.
    Same rule as the web page: only for a clinical light, and only for a session the server created."""
    if state not in CLINICAL_LIGHTS:
        return ""
    if str(response.get("status") or "").lower() in {"timeout_pending", "failed", "skipped"}:
        return ""
    return str(response.get("session_id") or "").strip()


def build_feedback(outcome: str, reason: str = "", comment: str = "", lang: str = "zh") -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (body, errors) for POST /api/sessions/{id}/feedback, checked with the server's own rules."""
    text = TEXT[lang]
    outcome = str(outcome or "").strip()
    reason = str(reason or "").strip()
    comment = str(comment or "").strip()
    errors: Dict[str, str] = {}
    if outcome not in {"accepted", "overridden"}:
        errors["outcome"] = text["feedback_choose_reason"]
    valid = {key for key, _label in OVERRIDE_REASONS["zh"]}
    if outcome == "overridden" and reason not in valid:
        errors["override_reason"] = text["feedback_choose_reason"]
    if outcome == "overridden" and reason == "other" and not comment:
        errors["comment"] = text["feedback_need_comment"]
    comment = comment[:FEEDBACK_COMMENT_MAX]
    body = {"outcome": outcome, "comment": comment}
    if outcome == "overridden":
        body["override_reason"] = reason
    return body, errors


def result_page_url(network_config: Dict[str, Any]) -> str:
    """Web result page for this workstation (same API key) where each citation opens with its cited text."""
    from urllib.parse import urlparse

    endpoint = str(_as_dict(network_config).get("endpoint_url") or "").strip()
    parsed = urlparse(endpoint)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        return ""
    if parsed.scheme == "http" and (parsed.hostname or "") not in {"127.0.0.1", "localhost", "::1"}:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}/demo/latest"


def evidence_html(ebm: Dict[str, Any], lang: str, result_url: str) -> str:
    """Sources as escaped HTML; each title is a link to the web result page when one is configured."""
    entries = _extract_evidence_lines(ebm, lang)
    if not entries:
        return html.escape(TEXT[lang]["no_evidence"])
    blocks = []
    for entry in entries:
        lines = entry.split("\n")
        title = html.escape(lines[0])
        if result_url:
            title = f'<a href="{html.escape(result_url, quote=True)}">{title}</a>'
        rest = "".join(f"<br>{html.escape(line)}" for line in lines[1:])
        blocks.append(f"<p>{title}{rest}</p>")
    note = f"<p><i>{html.escape(TEXT[lang]['open_result_page'])}</i></p>" if result_url else ""
    return "".join(blocks) + note


def detail_html(sections: List[Tuple[str, str]], evidence_section: Tuple[str, str]) -> str:
    """Detail pane: plain-text sections (escaped, line breaks kept) plus the evidence section (already HTML)."""
    parts = []
    for heading, body in sections:
        parts.append(f"<p><b>【{html.escape(heading)}】</b><br>{html.escape(body).replace(chr(10), '<br>')}</p>")
    heading, body_html = evidence_section
    parts.append(f"<p><b>【{html.escape(heading)}】</b></p>{body_html}")
    return "".join(parts)


class DoctorAlertWidget:
    def __init__(self, config: Dict[str, Any]):
        try:
            from PySide6.QtCore import Qt
            from PySide6.QtWidgets import (
                QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizeGrip, QTextBrowser, QVBoxLayout, QWidget,
            )
        except Exception as exc:
            raise RuntimeError("PySide6 is required for DoctorAlertWidget") from exc

        self.config = config
        self.expanded = False
        doctor_cfg = _as_dict(config.get("doctor_alert"))
        self.theme_key, self.theme = _resolve_theme(doctor_cfg)
        self.language = "en" if str(doctor_cfg.get("language") or "").strip().lower().startswith("en") else "zh"
        self._last_event: Dict[str, Any] = {"type": "progress", "message": TEXT[self.language]["waiting"]}
        self._drag_start_global = None
        self._drag_start_widget = None
        self._drag_moved = False
        self._user_positioned = False
        self._user_resized = False
        # 字級縮放：現場醫師常反映字太小，這裡讓 A-/A+ 動態放大，並記住上次設定。
        try:
            self.zoom = float(doctor_cfg.get("zoom", 1.0) or 1.0)
        except (TypeError, ValueError):
            self.zoom = 1.0
        self.zoom = min(2.4, max(0.8, self.zoom))
        self._zoom_min = 0.8
        self._zoom_max = 2.4
        self._zoom_step_size = 0.15
        self.Qt = Qt
        self.widget = QWidget()
        self.widget.setWindowTitle("RootMedicals EBM Alert")
        # 用 Qt.Window（而非 Qt.Tool）讓最小化後在工作列有按鈕可以還原，
        # 不再像舊版「隱藏」後叫不回來。Fix-4 M2：預設不是 always-on-top；只有橘燈才置頂（_apply_on_top）。
        self.widget.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowMinimizeButtonHint
        )
        self._on_top = False
        self._pending_on_top = False
        self._feedback_session_id = ""
        self._server_client = None
        self.widget.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.widget.setStyleSheet(_theme_stylesheet(self.theme, self.zoom))

        layout = QVBoxLayout(self.widget)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        self.title_label = QLabel(TEXT[self.language]["title"])
        self.title_label.setStyleSheet("font-weight: 700; font-size: 12px;")
        self.status_label = QLabel(TEXT[self.language]["waiting"])
        self.status_label.setStyleSheet("font-weight: 700;")
        self.dx_label = QLabel(f"{TEXT[self.language]['dx']}: -")
        self.icd_label = QLabel(f"{TEXT[self.language]['icd']}: -")
        self.tx_label = QLabel(f"{TEXT[self.language]['tx']}: -")
        self.comment_label = QLabel("-")
        self.dx_label.setWordWrap(True)
        self.icd_label.setWordWrap(True)
        self.tx_label.setWordWrap(True)
        self.tx_label.setMaximumHeight(54)
        self.comment_label.setWordWrap(True)
        self.comment_label.setMaximumHeight(68)
        self.hint_label = QLabel(TEXT[self.language]["click_expand"])
        self.hint_label.setStyleSheet(f"color: {self.theme['muted']}; font-size: 10px;")
        # Fix-4 M2：QTextBrowser 讓文獻名稱成為可點的連結（打開網頁版結果頁）；內容一律 html.escape。
        self.detail_box = QTextBrowser()
        self.detail_box.setReadOnly(True)
        self.detail_box.setOpenExternalLinks(True)
        self.detail_box.setVisible(False)
        self.detail_box.setMinimumHeight(250)
        self.language_button = QPushButton(TEXT[self.language]["language_button"])
        self.language_button.setMinimumWidth(54)
        self.language_button.clicked.connect(self._toggle_language)
        # 字體縮放按鈕：A－ / A＋。點按鈕不會觸發拖移或展開（子元件自行吃掉事件）。
        self.zoom_out_button = QPushButton("A－")
        self.zoom_out_button.setMinimumWidth(40)
        self.zoom_out_button.setToolTip(TEXT[self.language]["zoom_out"])
        self.zoom_out_button.clicked.connect(lambda: self._zoom_step(-1))
        self.zoom_in_button = QPushButton("A＋")
        self.zoom_in_button.setMinimumWidth(40)
        self.zoom_in_button.setToolTip(TEXT[self.language]["zoom_in"])
        self.zoom_in_button.clicked.connect(lambda: self._zoom_step(1))
        # 最小化：縮到工作列，之後可還原（取代舊的「隱藏」）。
        self.minimize_button = QPushButton(TEXT[self.language]["minimize"])
        self.minimize_button.setMinimumWidth(64)
        self.minimize_button.clicked.connect(self._minimize)
        # 關閉：關掉這個提醒視窗；下一次 Ctrl+Alt+G 或 tray 還原會再叫回來。
        self.close_button = QPushButton(TEXT[self.language]["close"])
        self.close_button.setMinimumWidth(56)
        self.close_button.clicked.connect(self.widget.close)
        # Fix-4 M2：醫師回饋（採用／不採用＋原因），送到 llmxx-server 的回饋 API；只在臨床燈號時出現。
        text_now = TEXT[self.language]
        self.feedback_label = QLabel(text_now["feedback_question"])
        self.accept_button = QPushButton(text_now["feedback_accept"])
        self.accept_button.clicked.connect(lambda: self._send_feedback("accepted"))
        self.override_button = QPushButton(text_now["feedback_override"])
        self.override_button.clicked.connect(self._open_override)
        self.reason_combo = QComboBox()
        self.reason_combo.setAccessibleName(text_now["feedback_override"])
        self.comment_edit = QLineEdit()
        self.comment_edit.setAccessibleName(text_now["feedback_comment"])
        self.comment_edit.setMaxLength(FEEDBACK_COMMENT_MAX)
        self.comment_edit.setPlaceholderText(text_now["feedback_comment"])
        self.send_override_button = QPushButton(text_now["feedback_send_override"])
        self.send_override_button.clicked.connect(lambda: self._send_feedback("overridden"))
        self.feedback_status = QLabel("")
        self.feedback_status.setWordWrap(True)
        # SAI r1 H-3（F7）：Dx／Tx 來自 HIS 畫面 OCR，不能讓 Qt 的 AutoText 把它當 HTML 畫；所有文字標籤一律純文字。
        for label in (self.title_label, self.status_label, self.dx_label, self.icd_label, self.tx_label,
                      self.comment_label, self.hint_label, self.feedback_label, self.feedback_status):
            label.setTextFormat(Qt.TextFormat.PlainText)
        self._fill_reasons()
        self.feedback_row = QWidget()
        feedback_layout = QVBoxLayout(self.feedback_row)
        feedback_layout.setContentsMargins(0, 0, 0, 0)
        feedback_buttons = QHBoxLayout()
        feedback_buttons.addWidget(self.feedback_label, 1)
        feedback_buttons.addWidget(self.accept_button, 0)
        feedback_buttons.addWidget(self.override_button, 0)
        feedback_layout.addLayout(feedback_buttons)
        self.override_box = QWidget()
        override_layout = QHBoxLayout(self.override_box)
        override_layout.setContentsMargins(0, 0, 0, 0)
        override_layout.addWidget(self.reason_combo, 1)
        override_layout.addWidget(self.comment_edit, 1)
        override_layout.addWidget(self.send_override_button, 0)
        feedback_layout.addWidget(self.override_box)
        feedback_layout.addWidget(self.feedback_status)
        self.override_box.setVisible(False)
        self.feedback_row.setVisible(False)
        # 右下角 size grip：讓無邊框視窗也能被使用者自由縮放。
        self.size_grip = QSizeGrip(self.widget)
        # SAI r1 H-3（F5）：詳情與文獻來源原本只能用滑鼠點浮窗打開；這個按鈕讓鍵盤也能開關。
        self.details_button = QPushButton(TEXT[self.language]["details_open"])
        self.details_button.clicked.connect(self._toggle_expanded)
        self._name_controls()

        button_row = QHBoxLayout()
        button_row.addWidget(self.language_button, 0)
        button_row.addWidget(self.zoom_out_button, 0)
        button_row.addWidget(self.zoom_in_button, 0)
        button_row.addStretch(1)
        button_row.addWidget(self.minimize_button, 0)
        button_row.addWidget(self.close_button, 0)
        button_row.addWidget(self.size_grip, 0, self.Qt.AlignmentFlag.AlignBottom | self.Qt.AlignmentFlag.AlignRight)

        layout.addWidget(self.title_label)
        layout.addWidget(self.status_label)
        layout.addWidget(self.dx_label)
        layout.addWidget(self.icd_label)
        layout.addWidget(self.tx_label)
        layout.addWidget(self.comment_label)
        # SAI r1 H-3：「詳情與來源」按鈕放在「點擊展開」提示同一列，收合時也不會被擠掉。
        hint_row = QHBoxLayout()
        hint_row.addWidget(self.hint_label, 1)
        hint_row.addWidget(self.details_button, 0)
        layout.addLayout(hint_row)
        layout.addWidget(self.detail_box)
        layout.addWidget(self.feedback_row)
        layout.addLayout(button_row)

        self.widget.mousePressEvent = self._mouse_press_event
        self.widget.mouseMoveEvent = self._mouse_move_event
        self.widget.mouseReleaseEvent = self._mouse_release_event
        self._apply_zoom(initial=True)
        self._place_near_target_window()

    def show_event(self, event: Dict[str, Any]) -> None:
        self._last_event = dict(event)
        self.hint_label.setText(TEXT[self.language]["click_collapse"] if self.expanded else TEXT[self.language]["click_expand"])
        event_type = str(event.get("type") or "").strip().lower()
        if event_type in {"progress", "busy"}:
            self._show_progress(_safe_str(event.get("message"), TEXT[self.language]["progress_default"]), event_type)
            return
        if event_type == "hide":
            self.widget.hide()
            return
        if event_type == "error":
            self._show_error(_safe_str(event.get("message"), "Capture failed."))
            return
        if event_type in {"response", "poll"}:
            self._show_response(_as_dict(event.get("response")), event_type)
            return
        self._show_progress(TEXT[self.language]["pending_comment"], "progress")

    def _show_progress(self, message: str, event_type: str) -> None:
        text = TEXT[self.language]
        code, label, color, suffix = LIGHT_LABELS[self.language]["pending"]
        self._set_feedback_target("")
        self._pending_on_top = False
        if event_type == "busy":
            message = text["busy"]
            suffix = text["busy"]
        self._set_status(code, label, color, suffix)
        self.dx_label.setText(f"{text['dx']}: -")
        self.icd_label.setText(f"{text['icd']}: -")
        self.tx_label.setText(f"{text['tx']}: -")
        self.comment_label.setText(message or text["pending_comment"])
        self.detail_box.setPlainText(message)
        self._show_widget()

    def _show_error(self, message: str) -> None:
        text = TEXT[self.language]
        code, label, color, suffix = LIGHT_LABELS[self.language]["red"]
        self._set_feedback_target("")
        self._pending_on_top = False
        self._set_status(code, label, color, suffix)
        self.comment_label.setText(message)
        self.detail_box.setPlainText(f"{text['error_prefix']}\n{message}")
        self._show_widget()

    def _show_response(self, response: Dict[str, Any], event_type: str) -> None:
        clinical = _as_dict(response.get("clinical_parse"))
        ebm = _as_dict(response.get("ebm"))
        final_gate = _as_dict(response.get("final_gate"))

        # 不認得或缺少的燈號一律「無法判讀」（灰），不退回黃燈、也不借用臨床顏色。
        # Fix-4 M2：gray 和網頁同義（無法判讀）；還在等結果的 timeout fallback 另顯示 pending（處理中）。
        light = display_state(response)
        text = TEXT[self.language]
        code, label, color, suffix = LIGHT_LABELS[self.language][light]
        if event_type == "poll":
            suffix = f"{suffix} / update" if self.language == "en" else f"{suffix} / 更新"
        self._pending_on_top = stays_on_top(light)
        self._set_feedback_target(feedback_session_id(response, light))
        self._set_status(code, label, color, suffix)

        cut = truncated_fields(response)
        mark = CUT_MARK[self.language]
        dx = _safe_str(clinical.get("dx")) + (mark if {"A", "dx_text"} & set(cut) else "")
        icd = _safe_str(clinical.get("icd_code"))
        tx = _safe_str(clinical.get("tx")) + (mark if "P" in cut else "")
        short_comment = _clinical_comment(
            lang=self.language,
            light=light,
            final_gate=final_gate,
            ebm=ebm,
            response=response,
        )
        self.dx_label.setText(f"{text['dx']}: {dx}")
        self.icd_label.setText(f"{text['icd']}: {icd}")
        self.tx_label.setText(f"{text['tx']}: {tx}")
        self.comment_label.setText(short_comment)

        clinical_guidance = _clinical_guidance_lines(clinical, final_gate, light, self.language)
        note = truncation_note(cut, self.language)
        scope = [GREEN_SCOPE_NOTE[self.language]] if light == "green" else []
        analysis_lines = [*scope, *([note] if note else []), *clinical_guidance["clues"], *clinical_guidance["fit"]]
        recommendation_lines = clinical_guidance["counsel"]
        # 醫師展開區只回答「結論、分析、下一步、依據」；工程追蹤仍保留在 diagnostics/server log。
        summary = f"{label}：{short_comment}" if self.language == "zh" else f"{label}: {short_comment}"
        result_url = result_page_url(_as_dict(self.config.get("network")))
        self.detail_box.setHtml(detail_html(
            [
                (text["clinical_summary"], summary),
                (text["clinical_clues"], "\n".join(analysis_lines)),
                (text["plan_fit"], "\n".join(recommendation_lines)),
            ],
            (text["source_trace"], evidence_html(ebm, self.language, result_url)),
        ))
        self._show_widget()

    def _set_status(self, code: str, label: str, color: str, suffix: str) -> None:
        # 圖示＋文字＋顏色三者一起表達燈號（不只靠顏色）。
        self.status_label.setText(f"{label}  {suffix}")
        self.status_label.setStyleSheet(f"font-weight: 700; color: {color};")
        # Fix 7（審查 r3d L-3）：標題列不再接英文大寫燈號代碼（ORANGE／GREEN…），燈號只用狀態列的圖示＋白話字。
        self.title_label.setText(TEXT[self.language]["title"])

    def _toggle_language(self) -> None:
        self.language = "en" if self.language == "zh" else "zh"
        self.language_button.setText(TEXT[self.language]["language_button"])
        self.minimize_button.setText(TEXT[self.language]["minimize"])
        self.close_button.setText(TEXT[self.language]["close"])
        self.zoom_out_button.setToolTip(TEXT[self.language]["zoom_out"])
        self.zoom_in_button.setToolTip(TEXT[self.language]["zoom_in"])
        self.feedback_label.setText(TEXT[self.language]["feedback_question"])
        self.accept_button.setText(TEXT[self.language]["feedback_accept"])
        self.override_button.setText(TEXT[self.language]["feedback_override"])
        self.send_override_button.setText(TEXT[self.language]["feedback_send_override"])
        self.comment_edit.setPlaceholderText(TEXT[self.language]["feedback_comment"])
        self._name_controls()
        self._fill_reasons()
        self.show_event(self._last_event)

    def _name_controls(self) -> None:
        """Readable names for controls whose visible text is only a symbol (screen readers, keyboard users)."""
        text = TEXT[self.language]
        self.zoom_out_button.setAccessibleName(text["zoom_out"])
        self.zoom_in_button.setAccessibleName(text["zoom_in"])
        self.comment_edit.setAccessibleName(text["feedback_comment"])
        self.reason_combo.setAccessibleName(text["feedback_override"])
        self.detail_box.setAccessibleName(text["detail_box_name"])
        self.details_button.setText(text["details_close"] if self.expanded else text["details_open"])

    def _mouse_press_event(self, event: Any) -> None:
        if event.button() != self.Qt.MouseButton.LeftButton:
            event.ignore()
            return
        self._drag_start_global = self._event_global_pos(event)
        self._drag_start_widget = self.widget.pos()
        self._drag_moved = False
        event.accept()

    def _mouse_move_event(self, event: Any) -> None:
        if not (event.buttons() & self.Qt.MouseButton.LeftButton):
            event.ignore()
            return
        if self._drag_start_global is None or self._drag_start_widget is None:
            event.ignore()
            return
        delta = self._event_global_pos(event) - self._drag_start_global
        if delta.manhattanLength() >= 4:
            self._drag_moved = True
        if self._drag_moved:
            self.widget.move(self._drag_start_widget + delta)
        event.accept()

    def _mouse_release_event(self, event: Any) -> None:
        if event.button() != self.Qt.MouseButton.LeftButton:
            event.ignore()
            return
        if not self._drag_moved:
            self._toggle_expanded()
        else:
            self._user_positioned = True
        self._drag_start_global = None
        self._drag_start_widget = None
        self._drag_moved = False
        event.accept()

    def _toggle_expanded(self) -> None:
        self.expanded = not self.expanded
        self.detail_box.setVisible(self.expanded)
        self.hint_label.setText(TEXT[self.language]["click_collapse"] if self.expanded else TEXT[self.language]["click_expand"])
        self.details_button.setText(TEXT[self.language]["details_close"] if self.expanded else TEXT[self.language]["details_open"])
        self._resize()
        if not self._user_positioned:
            self._place_near_target_window()
        self.widget.repaint()

    def _event_global_pos(self, event: Any) -> Any:
        if hasattr(event, "globalPosition"):
            return event.globalPosition().toPoint()
        return event.globalPos()

    def _resize(self) -> None:
        # 不再用 setFixedSize，改成 min size + resize，這樣 QSizeGrip 才能讓使用者自由縮放。
        # SAI r1 H-3（F4）：任何字級、收合或展開都不超過目前螢幕的可用範圍（留 16 px 邊），放不下時內容捲動。
        z = self.zoom
        width = round((360 if not self.expanded else 900) * z)
        height = round((245 if not self.expanded else 760) * z)
        min_width, min_height = round(280 * z), round(170 * z)
        # 內容（例如打開「不採用」那一列）需要更寬或更高時，先放大到放得下，再夾進螢幕。
        main_layout = self.widget.layout()
        if main_layout is not None:
            main_layout.invalidate()
            main_layout.activate()
            needed = main_layout.totalMinimumSize()
            width = max(width, needed.width())
            if not self.expanded:
                height = max(height, needed.height())
        screen = self.widget.screen()
        geometry = screen.availableGeometry() if screen else None
        if geometry is not None and geometry.width() > 0 and geometry.height() > 0:
            max_width, max_height = max(200, geometry.width() - 16), max(150, geometry.height() - 16)
            width, height = min(width, max_width), min(height, max_height)
            min_width, min_height = min(min_width, max_width), min(min_height, max_height)
        if self.expanded and geometry is not None:
            # 視窗被夾小時，詳情區的最小高度跟著讓出空間（內容改成在詳情區裡捲動），其他列不會被壓到重疊。
            self.detail_box.setMinimumHeight(round(250 * z))
            main_layout = self.widget.layout()
            main_layout.invalidate()
            main_layout.activate()
            others = main_layout.totalMinimumSize().height() - self.detail_box.minimumHeight()
            self.detail_box.setMinimumHeight(max(80, min(round(250 * z), height - others - 8)))
        self.widget.setMinimumSize(min_width, min_height)
        self.widget.resize(width, height)

    def _apply_zoom(self, initial: bool = False) -> None:
        # 依 self.zoom 重算字級與關鍵高度，讓現場字太小時可放大看清楚。
        z = self.zoom
        self.widget.setStyleSheet(_theme_stylesheet(self.theme, z))
        self.title_label.setStyleSheet(f"font-weight: 700; font-size: {round(12 * z)}px;")
        self.hint_label.setStyleSheet(f"color: {self.theme['muted']}; font-size: {round(10 * z)}px;")
        self.tx_label.setMaximumHeight(round(54 * z))
        self.comment_label.setMaximumHeight(round(68 * z))
        self.detail_box.setMinimumHeight(round(250 * z))
        self._resize()
        if not initial:
            # 狀態列的顏色/字樣是動態設定的，重畫一次確保縮放後樣式正確。
            self.show_event(self._last_event)

    def _zoom_step(self, direction: int) -> None:
        new_zoom = round(self.zoom + direction * self._zoom_step_size, 2)
        new_zoom = min(self._zoom_max, max(self._zoom_min, new_zoom))
        if abs(new_zoom - self.zoom) < 1e-6:
            return
        self.zoom = new_zoom
        self._apply_zoom()

    def _minimize(self) -> None:
        # 最小化到工作列，之後可從工作列或 tray 選單還原（取代舊的「隱藏」）。
        self.widget.showMinimized()

    def restore(self) -> None:
        # 供 tray 選單「顯示/還原 EBM 視窗」呼叫：不論最小化或已關閉都能叫回來。
        if not self._user_positioned:
            self._place_near_target_window()
        self.widget.showNormal()
        self.widget.raise_()
        self.widget.activateWindow()

    def _apply_on_top(self, on_top: bool) -> None:
        # 改 window flag 會讓 Qt 重新建立原生視窗（會先隱藏），所以只在真的要切換時才改。
        if on_top == self._on_top:
            return
        self._on_top = on_top
        self.widget.setWindowFlag(self.Qt.WindowType.WindowStaysOnTopHint, on_top)

    def _set_feedback_target(self, session_id: str) -> None:
        if session_id != self._feedback_session_id:
            self.feedback_status.setText("")
            self.override_box.setVisible(False)
            self.comment_edit.clear()
        self._feedback_session_id = session_id
        self.feedback_row.setVisible(bool(session_id))

    def _fill_reasons(self) -> None:
        current = self.reason_combo.currentData() if self.reason_combo.count() else None
        self.reason_combo.clear()
        self.reason_combo.addItem("—", "")
        for key, label in OVERRIDE_REASONS[self.language]:
            self.reason_combo.addItem(label, key)
        if current:
            index = self.reason_combo.findData(current)
            if index >= 0:
                self.reason_combo.setCurrentIndex(index)

    def _open_override(self) -> None:
        self.override_box.setVisible(True)
        self._resize()
        self.reason_combo.setFocus()

    def _send_feedback(self, outcome: str) -> None:
        text = TEXT[self.language]
        session_id = self._feedback_session_id
        if not session_id:
            return
        body, errors = build_feedback(outcome, self.reason_combo.currentData() or "", self.comment_edit.text(), self.language)
        if errors:
            self.feedback_status.setText(" ".join(errors.values()))
            return
        try:
            if self._server_client is None:
                from .server_client import ServerClient

                self._server_client = ServerClient(_as_dict(self.config.get("network")))
            result = self._server_client.post_feedback(session_id, body)
        except Exception:  # noqa: BLE001 - 網路錯誤只顯示「沒送出」，不把例外內容放進醫師畫面
            result = {"ok": False}
        if result.get("ok"):
            self.feedback_status.setText(text["feedback_saved_accepted"] if outcome == "accepted" else text["feedback_saved_overridden"])
            self.override_box.setVisible(False)
        else:
            errors = _as_dict(result.get("errors"))
            self.feedback_status.setText(" ".join(str(v) for v in errors.values()) or text["feedback_failed"])

    def _show_widget(self) -> None:
        self._apply_on_top(bool(getattr(self, "_pending_on_top", False)))
        if not self._user_positioned:
            self._place_near_target_window()
        if self.widget.isMinimized():
            self.widget.showNormal()
        else:
            self.widget.show()
        self.widget.raise_()

    def _place_near_target_window(self) -> None:
        try:
            left, top, right, bottom = self._find_target_window_rect()
            if right > left and bottom > top:
                self._move_within_screen(right + 12, top + 64)
                return
        except Exception:
            pass
        self._move_to_screen_corner()

    def _find_target_window_rect(self) -> tuple[int, int, int, int]:
        if os.name != "nt":
            return (0, 0, 0, 0)
        try:
            import win32gui
        except Exception:
            return (0, 0, 0, 0)

        title_parts = [
            str(item).lower()
            for item in self.config.get("target_window", {}).get("title_contains", [])
            if str(item).strip()
        ]
        if not title_parts:
            title_parts = ["clinical guard"]
        matches: List[tuple[int, int, int, int]] = []

        def enum_handler(hwnd: int, _: Any) -> None:
            if not win32gui.IsWindowVisible(hwnd):
                return
            title = str(win32gui.GetWindowText(hwnd) or "").lower()
            if any(part in title for part in title_parts):
                rect = win32gui.GetWindowRect(hwnd)
                matches.append(tuple(int(v) for v in rect))

        win32gui.EnumWindows(enum_handler, None)
        return matches[0] if matches else (0, 0, 0, 0)

    def _move_within_screen(self, x: int, y: int) -> None:
        screen = self.widget.screen()
        geometry = screen.availableGeometry() if screen else None
        if not geometry:
            self.widget.move(max(20, x), max(20, y))
            return
        max_x = geometry.right() - self.widget.width() - 8
        max_y = geometry.bottom() - self.widget.height() - 8
        move_x = min(max(geometry.left() + 8, x), max_x)
        move_y = min(max(geometry.top() + 8, y), max_y)
        self.widget.move(move_x, move_y)

    def _move_to_screen_corner(self) -> None:
        screen = self.widget.screen()
        geometry = screen.availableGeometry() if screen else None
        if not geometry:
            self.widget.move(40, 40)
            return
        self.widget.move(geometry.right() - self.widget.width() - 16, geometry.top() + 88)


