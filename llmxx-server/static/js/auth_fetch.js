/*
 * 模組定位: RootMedicals 管理頁共用的 API 驗證前端掛勾（M0-1；Round 2 M5-6 v0.2 改為伺服器 session）。
 * 主要責任: 對同源 fetch 加上 X-RM-Session header；收到 401 時請操作者輸入金鑰，只用這一次去
 *   POST /auth/session 換取伺服器簽發的 HttpOnly session cookie，再重試原請求一次（503 = 伺服器未設定金鑰，不提示）。
 * 呼叫來源: ebm-rag 的 _header.html / lava_setup.html，llmxx-server 的 demo_latest.html，
 *   llmebm 的 index/specialty/admin 模板（M4-6；必須在其他 script 之前載入）。
 * 輸入契約: 金鑰由操作者輸入，只存在這個函式的區域變數裡；不寫 sessionStorage、localStorage、cookie、URL 或 log
 *   （審查 F5：舊版把主金鑰寫進 JS 可讀的 rm_api_key cookie 與 sessionStorage）。
 * 輸出契約: 同源請求帶 X-RM-Session: 1（CSRF 防護：跨站表單送不出自訂 header）；跨來源請求完全不動。
 *   session cookie 是 HttpOnly、SameSite=Strict、內容是簽章的 client_id + 到期時間，JS 讀不到，也不是金鑰。
 * 安全邊界: 建議操作者使用具名 client key（ROOTMEDICALS_CLIENT_KEYS_FILE），不要在瀏覽器輸入服務主金鑰。
 * 維護提醒: 本檔在 ebm-rag、llmxx-server、llmebm 各一份，內容必須相同。
 *   操作者取消輸入後，本分頁不再追問（避免搜尋框每個字都跳出提示），重新整理頁面才會再問。
 * 版本: v0.3（2026-12-11, Round 2 Fix-2 / 審查 N8）：window.rootmedicalsSignOut() 送 DELETE /auth/session，
 *   伺服器端撤銷這個 session 並清掉 cookie（頁面目前沒有登出按鈕，可由按鈕或主控台呼叫）。
 */
(function () {
  "use strict";
  var SESSION_PATH = "/auth/session";
  var originalFetch = window.fetch.bind(window);
  var declined = false;
  var pending = null;

  function askForKey() {
    if (declined) return "";
    var value = window.prompt("This page needs a RootMedicals API key (X-API-Key). It is exchanged for a session and not stored.", "");
    var key = value ? value.trim() : "";
    if (!key) declined = true;
    return key;
  }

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
    var headers = new Headers((init && init.headers) || {});
    headers.set("X-RM-Session", "1");
    next.headers = headers;
    next.credentials = "same-origin";
    return next;
  }

  function openSession() {
    if (pending) return pending;
    var key = askForKey();
    if (!key) return Promise.resolve(false);
    pending = originalFetch(SESSION_PATH, {
      method: "POST",
      headers: { "X-API-Key": key },
      credentials: "same-origin",
      cache: "no-store"
    }).then(function (response) {
      return response.ok;
    }, function () {
      return false;
    }).then(function (ok) {
      key = "";
      pending = null;
      return ok;
    });
    return pending;
  }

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

  window.fetch = function (input, init) {
    if (!isSameOrigin(input)) return originalFetch(input, init);
    return originalFetch(input, withSessionHeader(init)).then(function (response) {
      if (response.status !== 401) return response;
      return openSession().then(function (ok) {
        if (!ok) return response;
        return originalFetch(input, withSessionHeader(init));
      });
    });
  };
})();
