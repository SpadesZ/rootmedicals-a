/*
 * 模組定位: RootMedicals 管理頁共用的 API 驗證前端掛勾（M0-1；Round 2 M5-6 v0.2 改為伺服器 session）。
 * 主要責任: 對同源 fetch 加上 X-RM-Session header；收到 401 時在頁面內開一個登入表單請操作者輸入金鑰，只用這一次去
 *   POST /auth/session 換取伺服器簽發的 HttpOnly session cookie，再重試原請求一次（503 = 伺服器未設定金鑰，顯示說明）。
 * 呼叫來源: ebm-rag 的 _header.html / lava_setup.html，llmxx-server 的 demo_latest.html，
 *   llmebm 的 index/specialty/admin 模板（M4-6；必須在其他 script 之前載入）。
 * 輸入契約: 金鑰由操作者在 type=password 欄位輸入，只存在這個函式的區域變數裡；送出後立刻清空欄位；
 *   不寫 sessionStorage、localStorage、cookie、URL 或 log（審查 F5）。
 * 輸出契約: 同源請求帶 X-RM-Session: 1（CSRF 防護：跨站表單送不出自訂 header）；跨來源請求完全不動。
 *   session cookie 是 HttpOnly、SameSite=Strict、內容是簽章的 client_id + 到期時間，JS 讀不到，也不是金鑰。
 * 安全邊界: 建議操作者使用具名 client key（ROOTMEDICALS_CLIENT_KEYS_FILE），不要在瀏覽器輸入服務主金鑰。
 * 維護提醒: 本檔在 ebm-rag、llmxx-server、llmebm 各一份，內容必須相同。
 *   操作者按「取消」後，本分頁不再自動跳出表單（避免搜尋框每個字都跳出）；頁面可呼叫 window.rootmedicalsSignIn() 再開。
 * 版本: v0.5（2026-12-12, Fix 7，審查 r3d M-1）：fetch(url, { rmSignIn: false }) 收到 401 時不開登入表單，直接把
 *   401 交回呼叫端（打字中的即時搜尋用；使用者按 Enter／按鈕時才明確要求登入），避免打字中途搶走焦點。
 *   v0.4（2026-12-11, Round 3 Fix-3 / U4、F5、WCAG 3.3.8）：window.prompt 改成頁內登入表單（label、遮蔽輸入、
 *   密碼管理器可填、錯誤顯示在欄位旁、Esc 取消、焦點留在表單內）；新增 rootmedicalsSignIn()。
 *   v0.3：window.rootmedicalsSignOut() 送 DELETE /auth/session，伺服器端撤銷這個 session 並清掉 cookie。
 */
(function () {
  "use strict";
  var SESSION_PATH = "/auth/session";
  var originalFetch = window.fetch.bind(window);
  var declined = false;
  var pending = null;

  function node(tag, attrs, text) {
    var element = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (name) { element.setAttribute(name, attrs[name]); });
    if (text) element.textContent = text;
    return element;
  }

  function exchange(key) {
    return originalFetch(SESSION_PATH, {
      method: "POST",
      headers: { "X-API-Key": key },
      credentials: "same-origin",
      cache: "no-store"
    }).then(function (response) { return response.status; }, function () { return 0; });
  }

  function errorFor(status) {
    if (status === 401 || status === 403) return "金鑰不正確或已停用。請確認後再試一次，或向管理員申請新的金鑰。";
    if (status === 503) return "伺服器尚未設定金鑰，目前無法登入。請聯絡系統管理員。";
    if (status === 429) return "嘗試太多次，請稍後再試。";
    return "無法連線到伺服器，請檢查網路後再試一次。";
  }

  // In-page sign-in form. Resolves true once the server issued a session, false if the operator cancelled.
  function showSignIn() {
    return new Promise(function (resolve) {
      var previousFocus = document.activeElement;
      var backdrop = node("div", { "class": "rm-backdrop rm-ui", id: "rm-signin-dialog" });
      var dialog = node("div", { "class": "rm-dialog", role: "dialog", "aria-modal": "true", "aria-labelledby": "rm-signin-title" });
      var form = node("form", { novalidate: "novalidate" });
      dialog.appendChild(node("h2", { id: "rm-signin-title" }, "登入 RootMedicals"));
      dialog.appendChild(node("p", { "class": "rm-muted" },
        "這個頁面需要登入。請輸入管理員發給你的 API 金鑰；金鑰只用來換一個登入階段，瀏覽器不會保存它。"));
      var field = node("div", { "class": "rm-field" });
      field.appendChild(node("label", { "for": "rm-signin-key" }, "API 金鑰"));
      var input = node("input", { id: "rm-signin-key", name: "password", type: "password", autocomplete: "current-password",
        required: "required", spellcheck: "false", "aria-describedby": "rm-signin-error rm-signin-hint" });
      field.appendChild(input);
      field.appendChild(node("span", { id: "rm-signin-hint", "class": "rm-field__hint" }, "可以貼上，也可以用密碼管理器填入。"));
      var error = node("span", { id: "rm-signin-error", "class": "rm-field__error", role: "alert" });
      field.appendChild(error);
      form.appendChild(field);
      var actions = node("div", { "class": "rm-dialog__actions" });
      var cancel = node("button", { type: "button", id: "rm-signin-cancel", "class": "rm-btn rm-btn--secondary" }, "取消");
      var submit = node("button", { type: "submit", id: "rm-signin-submit", "class": "rm-btn" }, "登入");
      actions.appendChild(cancel);
      actions.appendChild(submit);
      form.appendChild(actions);
      dialog.appendChild(form);
      backdrop.appendChild(dialog);

      function finish(ok) {
        document.removeEventListener("keydown", onKey, true);
        input.value = "";
        if (backdrop.parentNode) backdrop.parentNode.removeChild(backdrop);
        if (previousFocus && typeof previousFocus.focus === "function") previousFocus.focus();
        resolve(ok);
      }
      function onKey(event) {
        if (event.key === "Escape") { event.preventDefault(); declined = true; finish(false); return; }
        if (event.key !== "Tab") return;
        var items = [input, cancel, submit];
        var index = items.indexOf(document.activeElement);
        if (event.shiftKey && index <= 0) { event.preventDefault(); items[items.length - 1].focus(); }
        else if (!event.shiftKey && index === items.length - 1) { event.preventDefault(); items[0].focus(); }
      }
      cancel.addEventListener("click", function () { declined = true; finish(false); });
      form.addEventListener("submit", function (event) {
        event.preventDefault();
        var key = input.value.trim();
        if (!key) {
          error.textContent = "請輸入 API 金鑰。";
          input.setAttribute("aria-invalid", "true");
          input.focus();
          return;
        }
        submit.disabled = true;
        submit.textContent = "登入中…";
        error.textContent = "";
        exchange(key).then(function (status) {
          key = "";
          if (status >= 200 && status < 300) { finish(true); return; }
          input.value = "";
          input.setAttribute("aria-invalid", "true");
          error.textContent = errorFor(status);
          submit.disabled = false;
          submit.textContent = "登入";
          input.focus();
        });
      });
      document.addEventListener("keydown", onKey, true);
      (document.body || document.documentElement).appendChild(backdrop);
      input.focus();
    });
  }

  function openSession(force) {
    if (pending) return pending;
    if (force) declined = false;
    if (declined) return Promise.resolve(false);
    pending = showSignIn().then(function (ok) {
      pending = null;
      return ok;
    });
    return pending;
  }

  window.rootmedicalsSignIn = function () {
    return openSession(true);
  };

  window.rootmedicalsSignOut = function () {
    return originalFetch(SESSION_PATH, {
      method: "DELETE",
      headers: { "X-RM-Session": "1" },
      credentials: "same-origin",
      cache: "no-store"
    }).then(function (response) {
      return response.ok;
    }, function () {
      return false;
    });
  };

  function isSameOrigin(input) {
    try {
      var url = new URL(typeof input === "string" ? input : input.url, window.location.href);
      return url.origin === window.location.origin;
    } catch (error) {
      return false;
    }
  }

  function withSessionHeader(init) {
    var next = Object.assign({}, init || {});
    delete next.rmSignIn;
    var headers = new Headers((init && init.headers) || {});
    headers.set("X-RM-Session", "1");
    next.headers = headers;
    next.credentials = "same-origin";
    return next;
  }

  window.fetch = function (input, init) {
    if (!isSameOrigin(input)) return originalFetch(input, init);
    return originalFetch(input, withSessionHeader(init)).then(function (response) {
      if (response.status !== 401) return response;
      if (init && init.rmSignIn === false) return response;
      return openSession(false).then(function (ok) {
        if (!ok) return response;
        return originalFetch(input, withSessionHeader(init));
      });
    });
  };
})();
