/*
 * 模組定位: RootMedicals 共用前端元件（Round 3 Fix-3 建立，v0.1）。
 * 主要責任:
 *   1. RMUI.light(value)：全系統唯一的燈號對照。只認 green / yellow / orange；其他任何值（red、unknown、錯誤、空白）
 *      一律是灰色「無法判讀」，不借用臨床顏色。每個燈號都有圖示＋文字＋顏色。
 *   2. RMUI.reasonText(code)：把系統原因代碼轉成固定的白話文字（不顯示模型寫的文字）。
 *   3. RMUI.strengthText(level)：把 OCEBM 等級轉成「證據確定性 高／中／低」的白話，不顯示 Level_x 原始代碼。
 *   4. RMUI.openCitation(citation, trigger)：引用卡（標題、年份、期刊、DOI/PMID 連結、被引用的原文段落、為什麼引用）。
 *   5. RMUI.confirm(options) / RMUI.promptText(options) / RMUI.notify(message, tone)：頁內確認框、輸入框與提示，
 *      取代 window.confirm / prompt / alert（Promise 版本；取消時 confirm 回 false、promptText 回 null）。
 * 安全邊界: 所有文字一律用 textContent / createTextNode；外部連結只組 https://doi.org/ 與 https://pubmed.ncbi.nlm.nih.gov/。
 * 維護提醒: 本檔在 ebm-rag/app/static/js、llmebm/app/static/js、llmxx-server/static/js 各一份，內容必須相同
 *   （tests/test_r3_shared_ui_kit.py 檢查）。新增原因代碼時同步 REASONS。
 * 版本: v0.5（2026-12-22，Fix 9）：REASONS 加 patient_context_bleeding_word_review；GREEN_SCOPE_NOTE 寫出 OD-19 第三層。
 * 前版: v0.4（2026-12-12，Fix 6）：GREEN_SCOPE_NOTE／greenScopeNote()：綠燈固定附上禁忌檢查的範圍說明（審查 r3c H-1、
 *   SAI 稽核 r3 H-1）；拿掉沒有程式產生的 medpilot_question_hard_contraindication（SAI 稽核 r3 L-5）。
 * 版本: v0.3（2026-12-12，Fix 5）：REASONS 加上 clinical_text_truncated、clinician_text_truncated（審查 r3b C-1）
 *   與 medpilot_question_hard_contraindication（審查 r3b H-1）。
 * 版本: v0.2（2026-12-12）：REASONS 補上系統狀態代碼（rag_unavailable 等），灰燈不再顯示「其他系統檢查未通過」。
 */
(function () {
  "use strict";

  var LIGHTS = {
    green: { key: "green", icon: "✓", label: "可參考", hint: "有高等級證據支持" },
    yellow: { key: "yellow", icon: "!", label: "需確認", hint: "證據不足或未完整驗證" },
    orange: { key: "orange", icon: "⛔", label: "先覆核", hint: "有禁忌或高風險，請先確認" },
    gray: { key: "gray", icon: "○", label: "無法判讀", hint: "資料不足或系統錯誤，不是臨床判讀" }
  };

  // Fixed wording per system reason code; model-written text is never shown.
  var REASONS = {
    patient_context_hard_contraindication: "病人病史有明確禁忌或高風險（例如活動性出血）。",
    patient_context_bleeding_word_review: "病歷有沒被明確否定的出血相關字詞（例如 血、bleeding、transfused），系統無法確定已排除出血，請覆核病史。這不是禁忌判斷。",
    clinical_text_truncated: "病歷有欄位太長，畫面與文獻檢索只用了前段（標「已截斷」）。禁忌檢查有讀全文，但這次不給綠燈，請核對完整病歷。",
    clinician_text_truncated: "病歷有欄位太長，文獻檢索只用了前段，所以不給綠燈。",
    rag_orange_hard_gate: "證據檢查判定為先覆核。",
    local_hard_gate: "處置與病人狀況有衝突，需先覆核。",
    contraindication_hard_gate: "偵測到明確禁忌或病人端高風險。",
    contraindication_caution_detected: "引用的文獻提到禁忌症或出血風險，請確認病人個別風險。",
    icd_missing: "沒有 ICD-10 診斷碼，請補上後重送。",
    icd_dx_mismatch: "ICD-10 診斷碼與評估（A）內容不一致，請先確認診斷。",
    icd_tx_mismatch: "處置與 ICD-10 診斷不相符，請確認。",
    icd_review_required: "ICD-10 診斷碼需要人工確認。",
    evidence_not_cited_high_grade: "至少一項主張沒有被高等級證據支持。",
    claim_not_supported_by_high_grade_evidence: "至少一項主張只被低等級證據支持。",
    claim_support_below_evidence_backed_threshold: "主張與引用證據的支持度不足。",
    claim_verification_failed: "至少一項主張未被其引用的證據支持。",
    claim_verifier_unavailable: "主張驗證暫時無法執行。",
    summary_claim_not_verified: "結論句未經證據驗證。",
    summary_claim_missing: "回答缺少可驗證的結論句。",
    evidence_sufficiency_not_confirmed: "未確認證據是否足夠。",
    model_reports_lacking_direct_evidence: "本地文獻沒有足夠的直接證據。",
    no_verifiable_claims: "沒有可驗證的主張。",
    no_cited_evidence: "回答沒有引用可追溯的證據。",
    rag_comments_missing: "沒有可顯示的證據主張。",
    sources_missing: "沒有可追溯的文獻來源。",
    comment_sources_missing: "至少一項主張沒有來源。",
    source_invalid: "引用來源無效。",
    source_chunk_missing: "引用的文獻段落不存在。",
    source_metadata_missing: "引用來源缺少必要資料。",
    source_metadata_mismatch: "引用來源資料與文獻不符。",
    chunk_metadata_missing: "文獻段落缺少必要資料。",
    rag_comment_invalid: "證據主張格式無效。",
    retrieval_not_ready_or_empty: "證據索引尚未就緒或沒有找到相關段落。",
    unverified_alternatives_withheld: "模型提出的替代方案未經驗證，未顯示。",
    demo_payload_not_allowed: "展示用資料不能在正式環境顯示。",
    demo_payload_outside_dev: "展示用資料不能在正式環境顯示。",
    demo_verifier_missing: "展示驗證結果不完整。",
    demo_verifier_not_pass: "展示驗證未通過。",
    model_reported_warning: "生成模型回報了限制；模型寫的文字未經驗證，不顯示。",
    // System states (llmxx-server errors.py): the check could not run; these are never clinical findings.
    rag_not_ready: "證據索引尚未就緒（需要管理員先建立索引）。",
    rag_timeout: "證據服務沒有及時回應。",
    rag_unavailable: "證據服務暫時無法連線。",
    rag_malformed_json: "證據服務回傳的資料無法讀取。",
    lava_unbound: "選用的模型工作尚未設定。",
    llm_malformed_json: "模型回傳的資料無法讀取。",
    audit_unavailable: "稽核紀錄暫時無法寫入，所以先不顯示結果。"
  };
  var UNKNOWN_REASON = "其他系統檢查未通過（代碼見工程細節）。";
  // Fix 6（審查 r3c H-1、SAI 稽核 r3 H-1）：綠燈一定附上這段固定文字。禁忌閘門是詞表規則，只查出血與過敏性休克。
  // Fix 7（審查 r3d H-1、SAI 稽核 r4 M-1）：不再說「只認得常見寫法」；分開「已寫出的出血事件」與「出血風險」。
  // Fix 9（擁有者決定 OD-19）：寫出第三層「沒被明確否定的出血相關字至少黃燈」。
  var GREEN_SCOPE_NOTE = "綠燈不代表沒有禁忌。系統字根表裡、沒被明確否定的出血相關字（例如 血、bleed、hemo、melena、transfused、瘀青）至少是黃燈；" +
    "字根表以外的寫法（例如沒列入的外語、只寫數值或影像描述）認不出來；" +
    "橘燈只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克（另含字面寫出的抗凝禁忌）；" +
    "出血風險狀態（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、" +
    "懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。";
  var REASON_ORDER = Object.keys(REASONS);

  function normalizeLight(value) {
    var key = String(value == null ? "" : value).trim().toLowerCase();
    return LIGHTS[key] && key !== "gray" ? key : "gray";
  }

  function light(value) {
    return LIGHTS[normalizeLight(value)];
  }

  function greenScopeNote() {
    return el("p", { className: "rm-scope-note", "data-testid": "green-scope-note" }, [
      el("strong", { text: "請注意：" }), GREEN_SCOPE_NOTE
    ]);
  }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (name) {
      if (name === "text") node.textContent = attrs[name];
      else if (name === "className") node.className = attrs[name];
      else node.setAttribute(name, attrs[name]);
    });
    (children || []).forEach(function (child) {
      if (child == null) return;
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    });
    return node;
  }

  function lightBadge(value) {
    var spec = light(value);
    return el("span", { className: "rm-light rm-light--" + spec.key, "data-light": spec.key }, [
      el("span", { className: "rm-light__icon", "aria-hidden": "true", text: spec.icon }),
      el("span", { text: spec.label })
    ]);
  }

  function reasonText(code) {
    return Object.prototype.hasOwnProperty.call(REASONS, code) ? REASONS[code] : UNKNOWN_REASON;
  }

  function orderedReasons(codes) {
    var seen = {};
    var known = [];
    var unknown = false;
    (codes || []).forEach(function (code) {
      var value = String(code || "");
      if (!value || seen[value]) return;
      seen[value] = true;
      if (Object.prototype.hasOwnProperty.call(REASONS, value)) known.push(value);
      else unknown = true;
    });
    known.sort(function (a, b) { return REASON_ORDER.indexOf(a) - REASON_ORDER.indexOf(b); });
    var texts = known.map(reasonText);
    if (unknown) texts.push(UNKNOWN_REASON);
    return texts;
  }

  function strengthText(level) {
    var match = /level[_\s-]*([1-5])/i.exec(String(level || ""));
    if (!match) return "證據確定性：未分級";
    var n = Number(match[1]);
    if (n <= 1) return "證據確定性：高（指引或系統性回顧）";
    if (n === 2) return "證據確定性：中高（隨機對照試驗）";
    if (n === 3) return "證據確定性：中低（觀察性研究）";
    return "證據確定性：低（病例系列或專家意見）";
  }

  function safeDoiUrl(doi) {
    var value = String(doi || "").trim();
    return /^10\.\d{4,9}\/\S+$/.test(value) ? "https://doi.org/" + encodeURI(value) : "";
  }

  function safePmidUrl(pmid) {
    var value = String(pmid || "").trim();
    return /^\d{1,10}$/.test(value) ? "https://pubmed.ncbi.nlm.nih.gov/" + value + "/" : "";
  }

  var openDialog = null;

  function closeDialog() {
    if (!openDialog) return;
    var state = openDialog;
    openDialog = null;
    document.removeEventListener("keydown", state.onKey, true);
    if (state.backdrop.parentNode) state.backdrop.parentNode.removeChild(state.backdrop);
    if (state.trigger && typeof state.trigger.focus === "function") state.trigger.focus();
    if (state.onClose) state.onClose();
  }

  function trapFocus(event, dialog) {
    if (event.key !== "Tab") return;
    var items = dialog.querySelectorAll("button, a[href], input, select, textarea, [tabindex]:not([tabindex='-1'])");
    if (!items.length) return;
    var first = items[0];
    var last = items[items.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  }

  function showDialog(options) {
    closeDialog();
    var titleId = "rm-dialog-title-" + Date.now();
    var dialog = el("div", { className: "rm-dialog rm-ui", role: options.role || "dialog", "aria-modal": "true",
      "aria-labelledby": titleId, id: options.id || "rm-dialog" });
    dialog.appendChild(el("h2", { id: titleId, text: options.title }));
    (options.body || []).forEach(function (node) { dialog.appendChild(node); });
    var actions = el("div", { className: "rm-dialog__actions" });
    (options.actions || []).forEach(function (node) { actions.appendChild(node); });
    dialog.appendChild(actions);
    var backdrop = el("div", { className: "rm-backdrop" }, [dialog]);
    backdrop.addEventListener("mousedown", function (event) {
      if (event.target === backdrop && options.dismissible !== false) closeDialog();
    });
    var state = {
      backdrop: backdrop, trigger: options.trigger || document.activeElement, onClose: options.onClose,
      onKey: function (event) {
        if (event.key === "Escape" && options.dismissible !== false) { event.preventDefault(); closeDialog(); return; }
        trapFocus(event, dialog);
      }
    };
    document.addEventListener("keydown", state.onKey, true);
    document.body.appendChild(backdrop);
    openDialog = state;
    var focusTarget = options.initialFocus || actions.querySelector("button");
    if (focusTarget) focusTarget.focus();
    return dialog;
  }

  function button(label, options) {
    var opts = options || {};
    var node = el("button", { type: "button", className: "rm-btn" + (opts.variant ? " rm-btn--" + opts.variant : ""), text: label });
    if (opts.id) node.id = opts.id;
    if (opts.onClick) node.addEventListener("click", opts.onClick);
    return node;
  }

  function openCitation(citation, trigger) {
    var c = citation || {};
    var rows = el("dl");
    function addRow(label, value, href) {
      if (!value) return;
      rows.appendChild(el("dt", { text: label }));
      var dd = el("dd");
      if (href) dd.appendChild(el("a", { href: href, target: "_blank", rel: "noopener noreferrer", text: value }));
      else dd.textContent = value;
      rows.appendChild(dd);
    }
    addRow("年份", c.year ? String(c.year) : "");
    addRow("期刊", c.journal || "");
    addRow("證據強度", c.evidence_level ? strengthText(c.evidence_level) : "");
    addRow("DOI", c.doi || "", safeDoiUrl(c.doi));
    addRow("PMID", c.pmid || "", safePmidUrl(c.pmid));
    addRow("文獻編號", c.paper_id || "");
    var body = [];
    if (c.claim) body.push(el("p", { className: "rm-muted" }, ["為什麼引用：支持主張「", c.claim, "」"]));
    if (c.excerpt) {
      body.push(el("p", { text: "被引用的原文：" }));
      body.push(el("blockquote", { text: c.excerpt }));
    } else {
      body.push(el("p", { className: "rm-muted", text: "這筆引用沒有可顯示的原文段落。" }));
    }
    body.push(rows);
    var close = button("關閉", { id: "rm-cite-close", variant: "secondary", onClick: closeDialog });
    return showDialog({ id: "rm-cite-dialog", title: (c.index ? "[" + c.index + "] " : "") + (c.title || c.paper_id || "來源"),
      body: body, actions: [close], trigger: trigger, initialFocus: close });
  }

  function confirmDialog(options) {
    var opts = options || {};
    return new Promise(function (resolve) {
      var settled = false;
      function finish(value) { if (settled) return; settled = true; closeDialog(); resolve(value); }
      var body = [el("p", { text: opts.message || "" })];
      if (opts.detail) body.push(el("p", { className: "rm-muted", text: opts.detail }));
      var cancel = button(opts.cancelLabel || "取消", { id: "rm-confirm-cancel", variant: "secondary", onClick: function () { finish(false); } });
      var ok = button(opts.confirmLabel || "確定", { id: "rm-confirm-ok", variant: opts.danger ? "danger" : "", onClick: function () { finish(true); } });
      showDialog({ id: "rm-confirm-dialog", role: "alertdialog", title: opts.title || "請確認", body: body,
        actions: [cancel, ok], initialFocus: cancel, onClose: function () { finish(false); } });
    });
  }

  function promptText(options) {
    var opts = options || {};
    return new Promise(function (resolve) {
      var settled = false;
      function finish(value) { if (settled) return; settled = true; closeDialog(); resolve(value); }
      var form = el("form", { novalidate: "novalidate" });
      var field = el("div", { className: "rm-field" });
      field.appendChild(el("label", { "for": "rm-prompt-input", text: opts.label || "" }));
      var input = el("input", { id: "rm-prompt-input", type: "text", autocomplete: "off", "aria-describedby": "rm-prompt-error" });
      input.value = opts.value || "";
      field.appendChild(input);
      if (opts.hint) field.appendChild(el("span", { className: "rm-field__hint", text: opts.hint }));
      var error = el("span", { id: "rm-prompt-error", className: "rm-field__error", role: "alert" });
      field.appendChild(error);
      form.appendChild(field);
      var cancel = button(opts.cancelLabel || "取消", { id: "rm-prompt-cancel", variant: "secondary", onClick: function () { finish(null); } });
      var ok = el("button", { type: "submit", id: "rm-prompt-ok", className: "rm-btn", text: opts.confirmLabel || "確定" });
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var value = input.value.trim();
        if (!value) { error.textContent = opts.requiredMessage || "請填寫這個欄位。"; input.focus(); return; }
        finish(value);
      });
      form.appendChild(el("div", { className: "rm-dialog__actions" }, [cancel, ok]));
      var dialog = showDialog({ id: "rm-prompt-dialog", title: opts.title || "", body: [form], actions: [],
        initialFocus: input, onClose: function () { finish(null); } });
      var empty = dialog.querySelector(":scope > .rm-dialog__actions");
      if (empty && !empty.children.length) empty.parentNode.removeChild(empty);
      input.select();
    });
  }

  function notify(message, tone) {
    var region = document.getElementById("rm-toast-region");
    if (!region) {
      region = el("div", { id: "rm-toast-region", className: "rm-toast-region rm-ui", role: "status", "aria-live": "polite" });
      document.body.appendChild(region);
    }
    var toast = el("div", { className: "rm-toast" + (tone ? " rm-toast--" + tone : ""), text: String(message || "") });
    region.appendChild(toast);
    window.setTimeout(function () { if (toast.parentNode) toast.parentNode.removeChild(toast); }, tone === "error" ? 9000 : 5000);
    return toast;  // Fix 7（審查 r3d L-2）：呼叫端可以提早拿掉過時的提示
  }

  // Citation buttons: <button class="rm-cite" data-cite="KEY">[n]</button>; pages register the data per key.
  var citations = {};
  function registerCitation(key, data) { citations[key] = data; }
  function citeButton(index, key, label) {
    var node = el("button", { type: "button", className: "rm-cite", "data-cite": key,
      "aria-label": "開啟來源 " + index + (label ? "：" + label : ""), text: "[" + index + "]" });
    return node;
  }
  document.addEventListener("click", function (event) {
    var target = event.target && event.target.closest ? event.target.closest("[data-cite]") : null;
    if (!target || !citations[target.getAttribute("data-cite")]) return;
    event.preventDefault();
    openCitation(citations[target.getAttribute("data-cite")], target);
  });

  window.RMUI = {
    LIGHTS: LIGHTS,
    normalizeLight: normalizeLight,
    light: light,
    lightBadge: lightBadge,
    GREEN_SCOPE_NOTE: GREEN_SCOPE_NOTE,
    greenScopeNote: greenScopeNote,
    reasonText: reasonText,
    orderedReasons: orderedReasons,
    strengthText: strengthText,
    safeDoiUrl: safeDoiUrl,
    safePmidUrl: safePmidUrl,
    el: el,
    button: button,
    showDialog: showDialog,
    closeDialog: closeDialog,
    openCitation: openCitation,
    registerCitation: registerCitation,
    citeButton: citeButton,
    confirm: confirmDialog,
    promptText: promptText,
    notify: notify
  };
})();
