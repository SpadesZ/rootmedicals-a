/*
 * 檔案路徑: rootmedicals-a/llmxx-server/static/js/app.js
 * 產生時間: 2026-06-17 16:10 +08:00
 * 版本: v1.3（2026-12-22 Fix 9：工作站名稱不顯示內部金鑰名稱（審查 r3e L-2）；OD-19 黃燈列出命中的出血字類別）
 *   v1.2（2026-12-12 Fix 5：已記錄的決定從伺服器 clinician_feedback 事件讀回，重新整理後仍顯示「已記錄：不採用（原因）· 改變決定」（審查 r3b M-2））
 *   v1.1（2026-12-12 Fix 5：欄位被截短時標「已截斷：只顯示前段」並在值後加 …，不再標「已擷取」（審查 r3b C-1））
 *   v1.0（2026-12-12 Round 3 Fix-4：灰燈分「資料不足」與「系統問題」——缺 ICD 等資料問題說要補什麼、重新送出，
 *         不叫醫師按重新整理（審查 r3a M1）；結果卡顯示病例時間、工作站與病人代號，讓醫師確認是自己的病例（H1））
 *   v0.9（2026-12-12 Round 3 Fix-3：來源卡標題／期刊／年份改讀 retrieval chunk 的 payload，不再顯示內部 paper_id）
 *   v0.8（2026-12-12 Round 3 Fix-3：灰燈（系統無法判讀）說明下一步、不問採用／不採用；系統狀態代碼有白話原因）
 *   v0.7（2026-12-11 Round 3 Fix-3：醫師可讀的結果頁）
 * 說明: /demo/latest 頁的資料渲染與醫師回饋。
 * 版本紀錄:
 * - v0.1–v0.6: latest-session fetch、evidence table、event log、ICD anchor 與 ICD gate。
 * - v0.7: 共用燈號 RMUI（未知值與系統降級一律灰色「無法判讀」）；一句結論先行（固定文字＋已驗證的 headline）；
 *         原因代碼轉成固定白話文字；每個主張 [n] 引用 → 來源卡（原文段落）；採用／不採用＋原因；
 *         載入／空／錯誤／需要登入狀態；不再顯示 Level_x 原始代碼給醫師（只在工程細節）。
 * 安全筆記:
 * - 只讀 server-minimized /api/demo/latest 與 event endpoints；所有文字用 textContent。
 * - 模型寫的 warning 文字不顯示；結論句只有 final gate 允許 evidence-backed（綠燈）時才用模型 headline。
 * ----------------------------------------------------------------------------------------------------
 */

"use strict";

const RM = window.RMUI;
let latestSessionId = "";

const DEGRADED_TEXT = {
  rag_not_ready: "證據索引尚未就緒",
  rag_timeout: "證據服務沒有及時回應",
  rag_unavailable: "證據服務暫時無法連線",
  rag_malformed_json: "證據服務回傳的資料無法讀取",
  audit_unavailable: "稽核紀錄暫時無法寫入",
};

// Fix-4 M1：灰燈不一定是系統壞了。病歷資料不足（缺 ICD、ICD 認不得、找不到文獻段落）時，
// 說清楚缺什麼、怎麼補，不叫醫師按重新整理（重新整理不會讓缺的資料出現）。
const INPUT_GRAY_TEXT = {
  icd_missing: "病歷沒有可對應的 ICD-10 診斷碼，所以這次沒有做證據判讀。請在病歷補上診斷碼後，重新擷取送出。",
  icd_unknown_family: "系統認不得這個 ICD-10 診斷碼，無法確認診斷。請確認診斷碼後，重新擷取送出。",
  icd_review_required: "ICD-10 診斷碼需要人工確認，這次沒有做證據判讀。請確認診斷碼後，重新擷取送出。",
  icd_dx_not_confirmed_by_assessment_text: "ICD-10 診斷碼和評估（A）的內容對不上。請確認診斷後，重新擷取送出。",
  sources_missing: "本地文獻沒有找到可以引用的段落，所以這次無法判讀。可以改用其他資料來源查詢，或請管理員補上相關指引。",
  retrieval_not_ready_or_empty: "本地文獻沒有找到可以引用的段落，所以這次無法判讀。可以改用其他資料來源查詢，或請管理員補上相關指引。",
};

function grayConclusion(result) {
  const codes = (result.final_gate || {}).reason_codes || [];
  if (!DEGRADED_TEXT[result.error_code]) {
    const input = codes.find((code) => INPUT_GRAY_TEXT[code]);
    if (input) return "無法判讀：" + INPUT_GRAY_TEXT[input] + "這不是臨床判讀，不代表有或沒有證據。";
  }
  const why = DEGRADED_TEXT[result.error_code] || "系統這次無法完成證據檢查";
  return "無法判讀：" + why + "。這不是臨床判讀，不代表有或沒有證據。請稍後按「重新整理」再試；持續發生請聯絡系統管理員。";
}

function caseMeta(session) {
  const parts = [];
  const when = session.created_at ? new Date(session.created_at) : null;
  if (when && !Number.isNaN(when.getTime())) {
    parts.push("病例時間 " + when.toLocaleString("zh-TW", { hour12: false }));
  }
  if (session.owner_client_id) parts.push("送出的工作站 " + workstationLabel(session.owner_client_id));
  const ref = String(session.patient_uid_ref || "");
  if (ref) parts.push("病人代號 …" + ref.slice(-6));
  return parts.length ? parts.join(" · ") + "。請確認這是你的病人。" : "";
}

// Fix 9（審查 r3e L-2）：主金鑰與開發繞過不是工作站，不把內部金鑰名稱給醫師看。
function workstationLabel(clientId) {
  const id = String(clientId || "");
  if (id === "service-master-key") return "系統測試金鑰（不是工作站）";
  if (id.indexOf("dev-bypass") === 0) return "開發模式（未驗證）";
  return id;
}

function byId(id) {
  return document.getElementById(id);
}

function text(id, value) {
  const node = byId(id);
  if (node) node.textContent = value === undefined || value === null || value === "" ? "-" : String(value);
}

function score(value) {
  const number = Number(value);
  return value === undefined || value === null || value === "" || !Number.isFinite(number) ? "-" : number.toFixed(2);
}

function setPageState(kind, message, action) {
  const box = byId("pageState");
  box.hidden = kind === "ready";
  box.className = "rm-status page-state" + (kind === "error" ? " rm-status--error" : "");
  box.textContent = "";
  if (kind === "loading") box.appendChild(RM.el("span", { className: "rm-spinner", "aria-hidden": "true" }));
  box.appendChild(RM.el("span", { id: "pageStateText", text: message || "" }));
  if (action) box.appendChild(RM.button(action.label, { id: action.id, variant: "secondary", onClick: action.onClick }));
}

function displayLight(result) {
  const gate = result.final_gate || {};
  const raw = RM.normalizeLight(gate.light_color || (result.ebm || {}).light_color);
  // A degraded / not-evaluable run is a system state, not a clinical one: only the orange safety gate survives it.
  if ((result.status === "degraded" || result.status === "not_evaluable" || result.status === "failed") && raw !== "orange") {
    return "gray";
  }
  return raw;
}

// 真正的 ebm-rag 檢索結果（retriever._merge_hits）只把 id、等級、原文放在最上層，
// 標題、期刊、年份留在 chunk.payload。這裡只取顯示用的文字，證據等級仍讀最上層的 ocebm_level。
function sourceMeta(chunk, source) {
  const payload = (chunk && typeof chunk.payload === "object" && chunk.payload) || {};
  return {
    title: chunk.title || payload.guideline_title || payload.title || payload.citation_text
      || payload.filename || source.paper_id,
    year: chunk.year || payload.publication_year || payload.guideline_year,
    journal: chunk.journal || payload.journal || payload.guideline_organization,
  };
}

function chunkIndex(result) {
  const chunks = (((result.ebm || {}).retrieval || {}).chunks) || [];
  const map = {};
  chunks.forEach((chunk) => { if (chunk && chunk.chunk_id) map[chunk.chunk_id] = chunk; });
  return map;
}

function conclusionFor(light, result, reasons) {
  const ebm = result.ebm || {};
  const gate = result.final_gate || {};
  if (light === "green" && gate.evidence_backed === true && ebm.short_comment) return ebm.short_comment;
  if (light === "green") return "有高等級證據支持這個處置。";
  if (light === "orange") return "先覆核：" + (reasons[0] || "系統偵測到高風險。") + "這個處置暫不當成有證據支持的建議。";
  // Fix 9（OD-19）：黃燈原因是病歷有沒被否定的出血相關字時，結論先說這件事（證據本身可能是高等級的）。
  if (light === "yellow" && (gate.reason_codes || []).indexOf("patient_context_bleeding_word_review") >= 0) {
    return "需確認：病歷提到可能與出血有關的字詞，系統無法確定已排除出血。請先覆核病史，再參考下面的證據。";
  }
  if (light === "yellow") return "需確認：目前沒有足夠且經過驗證的高等級證據支持這個處置，請依臨床判斷。";
  return grayConclusion(result);
}

function renderClaims(light, result) {
  const list = byId("claims");
  list.textContent = "";
  const chunks = chunkIndex(result);
  const comments = Array.isArray((result.ebm || {}).rag_comments) ? result.ebm.rag_comments : [];
  let index = 0;
  const seen = {};
  comments.forEach((comment, ci) => {
    const claim = String((comment && (comment.comment || comment.topic)) || "").trim();
    if (!claim) return;
    const item = RM.el("li");
    item.appendChild(document.createTextNode(claim + " "));
    const sources = Array.isArray(comment.sources) ? comment.sources : [];
    const supporting = Array.isArray(comment.supporting_chunk_ids) ? comment.supporting_chunk_ids : [];
    sources.forEach((source) => {
      const chunk = chunks[source.chunk_id] || {};
      if (!seen[source.chunk_id]) { index += 1; seen[source.chunk_id] = index; }
      const key = "claim-" + ci + "-" + source.chunk_id;
      const meta = sourceMeta(chunk, source);
      RM.registerCitation(key, {
        index: seen[source.chunk_id], title: meta.title, year: meta.year, journal: meta.journal,
        doi: source.doi || chunk.doi, pmid: source.pmid || chunk.pmid, paper_id: source.paper_id,
        evidence_level: chunk.ocebm_level || source.ocebm_level, excerpt: chunk.text || "", claim: claim,
      });
      item.appendChild(RM.citeButton(seen[source.chunk_id], key, meta.title));
    });
    const level = supporting.map((id) => (chunks[id] || {}).ocebm_level).filter(Boolean)[0] || comment.evidence_level;
    item.appendChild(RM.el("span", { className: "rm-strength", text: RM.strengthText(level) }));
    if (comment.claim_support && comment.claim_support !== "supported") {
      item.appendChild(RM.el("span", { className: "rm-strength", text: "（未被引用的證據支持）" }));
    }
    list.appendChild(item);
  });
  const titles = { green: "證據重點", yellow: "文獻怎麼說（尚未全部通過驗證）", orange: "文獻怎麼說（與這位病人的狀況衝突，請先覆核）", gray: "文獻怎麼說" };
  text("claimTitle", titles[light]);
  byId("claimBox").hidden = list.children.length === 0;
  byId("noClaims").hidden = list.children.length !== 0;
}

// Fix 5（審查 r3b C-1）：欄位超過長度上限時畫面只有前段；標「已截斷」，不標「已擷取」。
const CUT_TEXT = "已截斷：只顯示前段";

function tag(id, present, missingText, cut) {
  const node = byId(id);
  node.textContent = !present ? missingText : (cut ? CUT_TEXT : "已擷取");
  node.className = "tag " + (!present ? "tag--missing" : (cut ? "tag--cut" : "tag--ok"));
}

function shown(id, value, cut) {
  text(id, cut && value ? value + "…" : value);
}

function renderInputs(clinical) {
  const missing = Array.isArray(clinical.missing_fields) ? clinical.missing_fields : [];
  const cutFields = Array.isArray(clinical.truncated_fields) ? clinical.truncated_fields : [];
  const cut = (...fields) => fields.some((field) => cutFields.includes(field));
  const icd = clinical.icd10_code || clinical.icd_code || "";
  const label = clinical.diagnosis_label || clinical.icd_label || "";
  shown("dxTextValue", clinical.dx_text || clinical.dx, cut("A", "dx_text"));
  text("icdValue", icd ? (label ? icd + "（" + label + "）" : icd) : "-");
  shown("txValue", clinical.tx, cut("P"));
  shown("hxValue", clinical.hx, cut("S", "O"));
  tag("dxTag", !missing.includes("soap.A") && Boolean(clinical.dx_text || clinical.dx), "缺：請補診斷", cut("A", "dx_text"));
  tag("icdTag", !missing.includes("icd10_code") && Boolean(icd), "缺：請補 ICD-10", cut("diagnosis_label"));
  tag("txTag", !missing.includes("soap.P") && Boolean(clinical.tx), "缺：請補處置", cut("P"));
  tag("hxTag", !missing.includes("soap.S_or_O") && Boolean(clinical.hx), "缺：沒有病史", cut("S", "O"));
}

function renderEngineering(payload, result) {
  const session = payload.session || {};
  const gate = result.final_gate || {};
  const adj = result.adjudication || {};
  const clinical = result.clinical_parse || {};
  const icdGate = gate.icd_gate || (result.ebm || {}).icd_gate || {};
  text("sessionValue", latestSessionId);
  text("clientValue", result.client_session_id || session.client_session_id);
  text("createdValue", session.created_at);
  text("statusValue", result.status || session.status);
  text("displayMode", gate.display_mode);
  text("evidenceBacked", gate.evidence_backed === true ? "true" : "false");
  text("reasonCodes", (gate.reason_codes || []).join(", "));
  text("icdGate", [icdGate.status, icdGate.code, icdGate.reason].filter(Boolean).join(" / "));
  text("scores", "semantic " + score(adj.semantic_alignment_score) + " · support " + score(adj.evidence_support_score) +
    " · conflict " + score(adj.conflict_score) + " · risk " + score(adj.risk_score));
  text("claimVerify", ((result.claim_verify || {}).verdict || "-") + " / " + score((result.claim_verify || {}).overall_claim_support));
  text("parseInfo", "confidence " + score(clinical.parse_confidence) + " · " + (clinical.llm_status || "-"));
  const events = latestSessionId ? "/api/sessions/" + encodeURIComponent(latestSessionId) + "/events" : "/api/demo/latest";
  byId("eventsLink").setAttribute("href", events);
  const list = byId("eventList");
  list.textContent = "";
  (payload.events || []).forEach((event) => {
    list.appendChild(RM.el("li", { text: (event.stage || "-") + " · " + (event.event_type || "-") + "：" + (event.message || "-") }));
  });
}

function render(payload) {
  const result = payload.response || {};
  latestSessionId = (payload.session || {}).id || result.session_id || "";
  const light = displayLight(result);
  const spec = RM.light(light);
  const gate = result.final_gate || {};
  const reasons = light === "green" ? [] : RM.orderedReasons(gate.reason_codes || []);
  const badge = byId("lightBadge");
  badge.textContent = "";
  badge.appendChild(RM.lightBadge(light));
  text("lightHint", spec.hint);
  byId("resultCard").className = "panel result-panel rm-panel rm-panel--" + light;
  text("conclusion", conclusionFor(light, result, reasons));
  // Fix 6（審查 r3c H-1）：綠燈固定說明禁忌檢查的範圍（只認常見寫法、只查出血與過敏性休克）。
  const scopeNote = byId("greenScopeNote");
  scopeNote.textContent = "";
  if (light === "green") scopeNote.appendChild(RM.greenScopeNote());
  scopeNote.hidden = light !== "green";
  const meta = caseMeta(payload.session || {});
  byId("caseMeta").textContent = meta;
  byId("caseMeta").hidden = !meta;
  const reasonList = byId("reasons");
  reasonList.textContent = "";
  reasons.forEach((reason) => reasonList.appendChild(RM.el("li", { text: reason })));
  // Fix 9（OD-19）：黃燈時寫出命中的出血字類別（只有類別，不是病歷原文），醫師知道要找哪個字。
  if (light !== "green" && gate.bleeding_review_word && (gate.reason_codes || []).indexOf("patient_context_bleeding_word_review") >= 0) {
    reasonList.appendChild(RM.el("li", { text: "命中的出血相關字：" + String(gate.bleeding_review_word).slice(0, 40) }));
  }
  byId("reasonBox").hidden = reasons.length === 0;
  renderClaims(light, result);
  renderInputs(result.clinical_parse || {});
  renderEngineering(payload, result);
  resetFeedback();
  const decision = latestFeedback(payload.events);
  if (decision) showRecorded(decision);
  // A gray result is a system state with nothing clinical to adopt or reject, so it gets no feedback question.
  byId("feedbackForm").hidden = light === "gray";
  ["resultCard", "inputCard", "engineering"].forEach((id) => { byId(id).hidden = false; });
  setPageState("ready");
}

async function loadLatest() {
  setPageState("loading", "載入中…");
  let response;
  try {
    response = await fetch("/api/demo/latest", { cache: "no-store" });
  } catch (error) {
    setPageState("error", "無法連線到伺服器。請確認網路後再試一次。", { id: "retryBtn", label: "再試一次", onClick: loadLatest });
    return;
  }
  if (response.status === 401) {
    ["resultCard", "inputCard", "engineering"].forEach((id) => { byId(id).hidden = true; });
    setPageState("error", "需要登入才能看病例結果。", {
      id: "signInBtn", label: "登入", onClick: () => window.rootmedicalsSignIn().then((ok) => { if (ok) loadLatest(); }),
    });
    return;
  }
  if (!response.ok) {
    setPageState("error", "伺服器暫時無法提供結果（HTTP " + response.status + "）。請稍後再試，若持續發生請聯絡管理員。",
      { id: "retryBtn", label: "再試一次", onClick: loadLatest });
    return;
  }
  const payload = await response.json();
  if (!payload.ok) {
    ["resultCard", "inputCard", "engineering"].forEach((id) => { byId(id).hidden = true; });
    // Fix-4 H1：只顯示「這個登入身分（工作站金鑰）」送出的病例。
    setPageState("empty", "這個登入身分還沒有病例。這台工作站擷取病歷後，結果會出現在這裡；按「重新整理」更新。"
      + "若病例是用別的工作站金鑰送出的，請用那把金鑰登入。");
    return;
  }
  render(payload);
}

// Fix 5（審查 r3b M-2）：已記錄的決定來自伺服器的 clinician_feedback 事件（最新一筆為準），
// 所以按「重新整理」或重開頁面後仍顯示「已記錄：不採用（原因）」與「改變決定」，不會再問一次採用／不採用。
function reasonLabel(code) {
  const input = document.querySelector("input[name='override_reason'][value='" + String(code).replace(/[^a-z_]/g, "") + "']");
  return input && input.parentElement ? input.parentElement.textContent.trim() : "";
}

function recordedText(outcome, reason) {
  if (outcome === "accepted") return "已記錄：採用";
  const label = reasonLabel(reason);
  return "已記錄：不採用" + (label ? "（" + label + "）" : "");
}

function latestFeedback(events) {
  let found = null;
  (events || []).forEach((event) => {
    if (!event || event.stage !== "clinician_feedback") return;
    let meta = {};
    try { meta = JSON.parse(event.event_metadata_json || "{}") || {}; } catch (error) { meta = {}; }
    const outcome = meta.outcome || event.event_type;
    if (outcome === "accepted" || outcome === "overridden") found = { outcome: outcome, reason: meta.override_reason || "" };
  });
  return found;
}

function showRecorded(decision) {
  byId("overrideBox").hidden = true;
  byId("fbOverride").setAttribute("aria-expanded", "false");
  byId("feedbackButtons").hidden = true;
  byId("fbChange").hidden = false;
  text("feedbackStatus", recordedText(decision.outcome, decision.reason));
}

function changeDecision() {
  byId("fbChange").hidden = true;
  byId("feedbackButtons").hidden = false;
  byId("feedbackStatus").textContent = "";  // Fix 7（審查 r3d L-7）：text() 會把空字串顯示成「-」
  byId("fbAccept").focus();
}

function resetFeedback() {
  byId("feedbackButtons").hidden = false;
  byId("fbChange").hidden = true;
  byId("overrideBox").hidden = true;
  byId("fbOverride").setAttribute("aria-expanded", "false");
  byId("feedbackStatus").textContent = "";
  ["reasonError", "commentError"].forEach((id) => { byId(id).textContent = ""; });
  byId("feedbackForm").reset();
  ["fbAccept", "fbOverride", "fbSubmit"].forEach((id) => { byId(id).disabled = false; });
}

async function sendFeedback(body) {
  ["fbAccept", "fbOverride", "fbSubmit"].forEach((id) => { byId(id).disabled = true; });
  text("feedbackStatus", "儲存中…");
  let response;
  try {
    response = await fetch("/api/sessions/" + encodeURIComponent(latestSessionId) + "/feedback", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
  } catch (error) {
    response = null;
  }
  ["fbAccept", "fbOverride", "fbSubmit"].forEach((id) => { byId(id).disabled = false; });
  if (response && response.ok) {
    showRecorded({ outcome: body.outcome, reason: body.override_reason || "" });
    byId("fbChange").focus();
    return;
  }
  let errors = {};
  if (response && response.status === 422) {
    try { errors = (await response.json()).errors || {}; } catch (error) { errors = {}; }
  }
  byId("reasonError").textContent = errors.override_reason || "";
  byId("commentError").textContent = errors.comment || "";
  text("feedbackStatus", response && response.status === 422 ? "請修正上面標出的欄位。" : "沒有存成功，請再試一次。");
}

function submitOverride(event) {
  event.preventDefault();
  const chosen = document.querySelector("input[name='override_reason']:checked");
  const comment = byId("fbComment").value.trim();
  byId("reasonError").textContent = chosen ? "" : "不採用時請選一個原因。";
  byId("commentError").textContent = chosen && chosen.value === "other" && !comment ? "選「其他」時請寫一句說明。" : "";
  if (!chosen || (chosen.value === "other" && !comment)) {
    (chosen ? byId("fbComment") : document.querySelector("input[name='override_reason']")).focus();
    return;
  }
  sendFeedback({ outcome: "overridden", override_reason: chosen.value, comment: comment });
}

document.addEventListener("DOMContentLoaded", () => {
  byId("refreshBtn").addEventListener("click", loadLatest);
  byId("signOutBtn").addEventListener("click", async () => {
    await window.rootmedicalsSignOut();
    const signedOut = RM.notify("已登出。");
    await loadLatest();
    // Fix 7（審查 r3d L-2）：重新登入、結果載入後，「已登出。」提示立刻拿掉。
    if (signedOut && signedOut.parentNode && byId("lightBadge").querySelector("[data-light]")) signedOut.remove();
  });
  byId("fbAccept").addEventListener("click", () => sendFeedback({ outcome: "accepted" }));
  byId("fbOverride").addEventListener("click", () => {
    const box = byId("overrideBox");
    box.hidden = !box.hidden;
    byId("fbOverride").setAttribute("aria-expanded", String(!box.hidden));
    if (!box.hidden) document.querySelector("input[name='override_reason']").focus();
  });
  byId("feedbackForm").addEventListener("submit", submitOverride);
  byId("fbChange").addEventListener("click", changeDecision);
  loadLatest().catch(() => {
    setPageState("error", "畫面載入時發生問題。請重新整理頁面。", { id: "retryBtn", label: "再試一次", onClick: loadLatest });
  });
});
