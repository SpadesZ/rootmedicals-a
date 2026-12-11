/*
 * 模組定位: RootMedicals 管理頁共用的 API key 前端掛勾（M0-1）。
 * 主要責任: 對同源 fetch 自動加上 X-API-Key；收到 401 時請操作者輸入金鑰並重試一次（503 = 伺服器未設定金鑰，不提示）。
 * 呼叫來源: ebm-rag 的 _header.html / lava_setup.html，llmxx-server 的 demo_latest.html，
 *   llmebm 的 index/specialty/admin 模板（M4-6；必須在其他 script 之前載入）。
 * 輸入契約: 金鑰由操作者輸入，只存在 sessionStorage（關閉分頁即清除），不寫 localStorage、URL 或 log。
 * 輸出契約: 同源請求帶 X-API-Key；跨來源請求完全不動。
 * 安全邊界: 若 script 設定 data-cookie-path，另寫 SameSite=Strict cookie 只給該路徑的 <img> GET 使用。
 * 維護提醒: 本檔在 ebm-rag、llmxx-server、llmebm 各一份，內容必須相同。
 *   操作者取消輸入後，本分頁不再追問（避免搜尋框每個字都跳出提示），重新整理頁面才會再問。
 */
(function () {
  "use strict";
  var STORAGE_KEY = "rootmedicals_api_key";
  var COOKIE_NAME = "rm_api_key";
  var script = document.currentScript;
  var cookiePath = script && script.getAttribute("data-cookie-path");
  var originalFetch = window.fetch.bind(window);
  var declined = false;

  function readKey() {
    try {
      return window.sessionStorage.getItem(STORAGE_KEY) || "";
    } catch (error) {
      return "";
    }
  }

  function writeCookie(key) {
    if (!cookiePath) return;
    var secure = window.location.protocol === "https:" ? "; Secure" : "";
    document.cookie = COOKIE_NAME + "=" + encodeURIComponent(key) + "; Path=" + cookiePath + "; SameSite=Strict" + secure;
  }

  function storeKey(key) {
    try {
      window.sessionStorage.setItem(STORAGE_KEY, key);
    } catch (error) {
      /* sessionStorage unavailable: key lives only for this request */
    }
    writeCookie(key);
  }

  function askForKey() {
    if (declined) return "";
    var value = window.prompt("This page needs the RootMedicals API key (X-API-Key).", "");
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

  function withKey(init, key) {
    var next = Object.assign({}, init || {});
    var headers = new Headers((init && init.headers) || {});
    if (key) headers.set("X-API-Key", key);
    next.headers = headers;
    return next;
  }

  window.fetch = function (input, init) {
    if (!isSameOrigin(input)) return originalFetch(input, init);
    var key = readKey();
    return originalFetch(input, withKey(init, key)).then(function (response) {
      if (response.status !== 401) return response;
      var entered = askForKey();
      if (!entered) return response;
      storeKey(entered);
      return originalFetch(input, withKey(init, entered));
    });
  };

  var existing = readKey();
  if (existing) writeCookie(existing);
})();
