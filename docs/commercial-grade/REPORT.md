# 四個系統「商用等級」分 phase 優化：總報告

日期：2026-12-11
狀態：**全部 phase 自審通過，等你 audit。沒有合併任何東西。**

這份報告在四個 repo 的同名分支 `claude/commercial-grade-20261211` 都有一份，內容相同，路徑是 `docs/commercial-grade/REPORT.md`。
同一個資料夾還有：
- `ACCEPTANCE_CRITERIA.md`：每個 phase 事先訂好的驗收條件。
- `PHASE_RESULTS.md`：每個 phase 的自審紀錄。
- `HANDOFF.md`：給下一個接手的人（或 AI）的交接說明。

範圍：只做「商用等級的品質」。商業授權（例如 NLLB 權重是 CC-BY-NC）不在這次範圍。

---

## 1. 一眼看完

| 系統 | Repo | 起點 | 提交數 | 測試（前 → 後） | GitHub CI（最新） |
|---|---|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | codex/integration-hotfix-r7-20261102 @ a0f0c32 | 9 + 文件 | 沒有 CI → 1969 passed, 51 skipped | 見 PHASE_RESULTS / 第 6 節 |
| Dev Triangle MCP | SpadesZ/dev-triangle-mcp | main @ 10368d6 | 16 + 文件 | 162 → 280 passed，2 個 smoke 都通過 | 見第 6 節（Actions 剛開） |
| ASR (LAVASR) | LAVA-Cowork/LAVASR | main @ ee94334 | 11 + 文件 | main 上有 1 個舊測試本來就失敗 → 160 passed，0 失敗 | 見第 6 節 |
| Rootmedicals | LAVA-Cowork/rootmedicals | main @ aa28f18 | 16 + 文件；Round 2 再 11 個（凍結點 68bdbcd 之後） | 沒有 CI → 305 passed（Round 1）→ 417 passed（Round 2，4 組，Python 3.10 與 3.12 都跑） | 見第 6 節 |

順序照你定的：Phase 0 先修四個系統的安全漏洞 → Phase 1 Roothinks → Phase 2 DTM → Phase 3 ASR → Phase 4 Rootmedicals（最後）。

## 2. 做法

1. 每個 phase 開始前，先把驗收條件寫進 `ACCEPTANCE_CRITERIA.md`。共同條件 G1–G5：
   - 每個修正都有回歸測試，而且先證明測試在舊程式碼上會失敗（先紅後綠）。
   - 原有測試不能壞，不能加 skip 跳過。
   - 不放金鑰、資料庫、病歷、模型檔進 repo。
   - CI 要跑到新測試。
   - 有改設定或部署行為的，要寫進文件。
2. 做完自審：我自己重跑全部測試、看 diff、檢查有沒有敏感檔案，再推上分支看 CI。
3. 通過才開下一個 phase。每個新 phase 做完，**連同前面所有 phase 一起重審**（重跑前面 repo 的測試、確認 CI 還是綠的）。
4. 最後一次累積重審：四個 repo 在最終版本全部重跑（結果在第 6 節）。

## 3. 每個 phase 做了什麼（白話）

### Phase 0：四個系統的安全漏洞

- **Roothinks**
  - 網址帶 token 登入預設關掉。
  - 修掉「登入後跳轉到任意網站」的漏洞。
  - LaTeX OCR 不再用 shell 執行指令。
  - docx 壓縮檔有大小上限，防壓縮炸彈。
  - 正式環境用預設的 SECRET_KEY 會拒絕啟動。
  - 新增 GitHub Actions CI。
- **DTM**
  - 「跳過權限確認」改成要明確打開才有。
  - 工具呼叫不能自己指定要執行哪個程式。
  - 模型回傳的檔案路徑必須在 repo 裡面。
  - API 端點只能連 https 和白名單主機。
- **ASR**
  - 拿掉全域的 torch.load 不安全載入。
  - API 金鑰在畫面和回應裡遮起來。
  - 加上 token 驗證，沒設 token 就拒絕（fail closed）。
  - SECRET_KEY 從環境變數讀。
  - 上傳有大小上限，開發伺服器只綁本機。
  - 新增 CI。
- **Rootmedicals**
  - ebm-rag 和 llmxx-server 沒有金鑰就拒絕請求。
  - 上傳和刪除都防路徑穿越。
  - 修正 AES/HMAC 金鑰「把值當成變數名」的 bug。
  - VM 的 docker compose 只綁 127.0.0.1，前面要放 TLS 反向代理。
  - 新增 CI。

### Phase 1：Roothinks（NOUS PTSC Track 1 的實驗地基）

- **LLM 用量帳本**：每一次呼叫 provider 都記下來，包含：
  - 失敗的、被取消的、重試的呼叫；
  - 延遲；
  - 實驗編號和組別。
  這是「取消一次省多少錢」能算得準的前提。
- **只留一層重試**：之前 SDK、provider、dispatcher 三層重試會疊起來，現在只剩一層。
- **取消訊號一路傳下去**：Study 的 tutor 和比較功能也能中途停。
- **外部文字包成「不可信資料」區塊**：文獻、上傳檔、網頁內容放進 prompt 前都會包起來，防 prompt injection。
- **新增 `app/orchestration/` Track 1 控制層**：
  - checkpoint 和 state_version；
  - 過期訊號丟掉；
  - 三種 advisory 訊號；
  - 每段最多介入 1 次、冷卻時間、總預算。
- **EXP-PTSC-T1-001 實驗框架**：
  - 有 E / A / B / B+ / B+Delayed 五組；
  - 有 K1–K6 停止條件；
  - 有預先登記的實驗計畫和 CLI。
  - **目前只用假 provider 模擬，數字不代表真實效果。**

### Phase 2：Dev Triangle MCP

- **同時處理多個請求**：MCP server 用 worker pool 同時處理多個 tool call，會處理 `notifications/cancelled`，取消時整個子程序樹都會被終止。
- **測試套件的確認綁到「HEAD + 工作目錄內容雜湊」**：改了沒提交的檔案也要重新確認。
- **confirmSuite / confirmPublish 要人確認**：用 MCP elicitation，或一次性確認碼（10 分鐘、最多 5 次）。agent 不能自己替人按確認。
- 同一個 job 的第二個 patch 可以疊在第一個上面。
- **job 有 Track 1 的 checkpoint 語意**：訊號、預算、取消時已計費的 token 都記下來。

### Phase 3：ASR（LAVASR）

- 語言設定集中成一個登錄表，不再寫死只有中英。這是「一句話多語言」的第一步。
- 語言辨識可替換（預設用 Unicode 文字系統判斷）。
- 新增 norm_v2 評分：按語言分開算。舊的 norm_v1 一個位元組都沒變，舊分數可以直接比。
- 多個 slot 共用一個 ASR 模型，每個檔案只做一次語者分離。
- **正式部署**：
  - Docker 用非 root 使用者；
  - 用 gunicorn 跑，固定 1 個 worker（因為模型和工作狀態在記憶體）；
  - 不准用 Werkzeug 開發伺服器上線。
- **可重現的評分 CLI**：
  - 輸入清單和參考答案都記 sha256；
  - 算 P50/P95 延遲；
  - 支援盲測匯出：打亂順序，答案表另外存。

### Phase 4：Rootmedicals（放最後）

- **把 rootmedicals-a `fix/client-endpoint-and-stale-paths` 的修正移植過來**：
  - 引用代號 C1..CN 對回真實 chunk；
  - 拒答偵測補上改寫語序；
  - legacy 過時路徑；
  - 醫師端交付包。
  會讓 Phase 0 退步的部分沒有移植，原因見 PHASE_RESULTS。
  （Round 2 審查更正：「拒答偵測補上改寫語序」只補了四種句型，常見的改寫仍會漏（審查 F6，已在 Round 2 M5-7 改成結構化欄位優先）；
  客戶端 VM 設定仍指向已無機器的明文 http IP，所以 M4-1 只算部分達成，Round 2 已改成無法連線的 https 佔位網址。）
- **燈號只看「答案真的引用到」的證據**（Round 2 審查更正：Round 1 的版本只要引用一個高等級 chunk 就能讓整個答案綠燈，
  驗證器也看得到沒被引用的 chunk（F7、F8）；Round 2 M5-3 改成每個主張各自要有被引用的高等級證據、驗證器只看被引用的 chunk）：
  - 沒引用就不能綠燈；
  - 只引用低等級證據也不能綠燈；
  - 不再用模型自己報的燈號補分數；
  - 分數對應只能降燈，不能升燈。
- **claim_verify 放進正式流程**：
  - 每個主張都通過才能綠燈；
  - 驗證器出錯也不能綠燈（fail closed）——**Round 2 審查更正：這在 Round 1 只對正式模式成立**。demo 模式下驗證器出錯會退回字詞重疊啟發式，
    與來源矛盾的主張也能綠燈並標成 `evidence_backed`（F1）；`short_comment` 這句摘要也沒被驗證（F2）。Round 2 M5-1、M5-2 已修；
  - 沒來源的替代方案不顯示。
- **每次查詢寫 append-only 稽核紀錄**：
  - 有模型、prompt 版本、token、延遲、費用估計、拒答原因、引用的 chunk、最後燈號；
  - **不存病歷文字**，病人只用 HMAC 參照；
  - 有測試確認合成的病歷標記字串不會出現在稽核檔裡。
  - Round 2 審查更正：Round 1 的稽核漏算部分模型呼叫、被拒/衝突/重送沒有紀錄、寫入失敗照樣回臨床結果、也沒有防竄改（F9，Round 2 M5-8 已修）；
    另外 `retrieval_logs` 仍存病歷摘要原文（F10，Round 2 M5-9 已修）。
- **Track 1 E 組基準評估**：
  - 合成題目，明確標示「不是臨床驗證」；結果每次跑都一模一樣。
  - Round 1 基準（12 題）：燈號準確率 1.0、拒答準確率 1.0、引用支持率 0.875。
  - Round 2 基準（16 題）：燈號準確率 1.0、拒答準確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167。
    數字改變的原因：加了 E13–E16 四題，專門重現審查的繞過手法（矛盾摘要、一個高等級 chunk 撐整個答案、改寫的拒答句、只靠沒被引用的 chunk）。
    新題目的預期燈號是黃燈，答案中有被正確降級的主張，所以引用支持率從 0.875 降到 0.8333；舊程式碼在這組題目上燈號準確率只有 0.75。
- **llmebm 的查詢端點加上金鑰**：MedPilot query、source-details、search、user-state 更新都要 X-API-Key，沒設就拒絕。

**Round 1 自評的更正（依獨立審查）**：PHASE_RESULTS 寫的「M4-1～M4-7 全部達成」不正確：M4-3 未達成（F1、F2），M4-4 與 M4-1 只部分達成。
「每項先紅後綠」在 Round 1 也只對 M0-3 真的證明過；其他新測試在舊程式碼上多半是 import 失敗，不是證明了漏洞。
Round 2 每個修正的「在凍結點 68bdbcd 上因行為錯誤而失敗」的斷言訊息都寫在 commit message 裡。

### Phase 4 Round 2：依獨立審查修正（Rootmedicals，凍結點 68bdbcd 之後）

| 審查 | 嚴重度 | 修了什麼 | Commit |
|---|---|---|---|
| F1 | Critical | demo 驗證器只在 `ROOTMEDICALS_ENV=dev` 能用；拿掉字詞重疊退路；demo 不能把黃燈升綠燈；正式模式的閘門在 demo 也照跑 | 9b1553a |
| F2 | High | `short_comment` 摘要也要過驗證，沒過就不能綠燈 | d21ff32 |
| F7、F8 | Medium | 每個主張各自要有被引用的高等級證據；驗證器只看被引用的 chunk；用 claim_index 對應；同一模型自我驗證預設不給綠燈 | d21ff32 |
| F6 | Medium | 拒答優先看模型回的結構化欄位 `evidence_sufficiency`，regex 只當備援並擴充；Medpilot 也套用 | febb55c |
| F3、F11 | High、Medium | llmxx-server 的 `evidence_backed` 改由正式驗證結果決定（上游驗證 pass、摘要被支持、證據足夠）；demo fixture 只在 dev | 447c152 |
| F4 | High | 所有啟動器與 compose 只綁 127.0.0.1；Qdrant 沒有 API key 就不啟動；有掃描測試 | 3d8bfb3 |
| F5 | High | 具名、可撤銷的 client key（只存 SHA-256）；身分寫進稽核；瀏覽器改用 HttpOnly session cookie，不再把金鑰放在 sessionStorage | f2549b2 |
| F9 | Medium | 每次模型呼叫都記帳（含查詢擴寫、embedding、驗證器、llmxx 自己的 SOAP 解析與 adjudication）；被拒/衝突/重送都有紀錄；SHA-256 雜湊鏈；寫入失敗 fail closed | 36744e7 |
| F10 | Medium | `retrieval_logs` 只存 HMAC 參照、舊資料啟動時改寫、30 天保存期限；llmxx session 72 小時後刪除 | 523303d |
| F12 | Low | 公開 health 只回 ok/status、空資料庫不回 500；topic generation 不再信任 loopback；刪除 `llm_routes.py`；上傳在串流時限制大小；CI 加 Python 3.10 | ba3fb3d、d7f747d |
| §8 第 9 點 | — | `default_config.vm.json` 不再指向已無機器的明文 http IP | e15a3d6 |
| G10 | — | CI 加 pip-audit 報告工作（只報告，不擋） | d7f747d |

## 4. 上線前一定要知道的事（部署影響）

1. **ASR、Rootmedicals（ebm-rag、llmxx-server、llmebm）現在沒設金鑰就拒絕所有請求。**
   - 要設的金鑰：`LAVASR_API_TOKEN`、`EBM_RAG_API_KEY`、`LLMXX_SERVER_API_KEY`、`LLMEBM_API_KEY`，Rootmedicals 的金鑰最少 24 字元。
   - 開發時可以用 `LAVASR_AUTH_DISABLED=1`，或 `ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加上 `ROOTMEDICALS_ENV=dev`。
2. **Rootmedicals 所有啟動方式都只綁 127.0.0.1**（Round 2：除了 VM compose，還有 `rootmedicals-control.sh`、兩個子 compose、PowerShell 啟動器與直接執行 `main_*.py`）。
   醫師端 thin client 的 `default_config.vm.json` 原本連的是已無機器的明文 http IP（34.81.209.251:8000），client 本來就會拒絕；
   Round 2 改成無法連線的 `https://…example.invalid` 佔位網址，打包時要用 `Build-ClientDelivery.ps1 -BackendUrl` 指定真正的 TLS 反向代理網址。
3. **Rootmedicals Round 2 新的部署行為**（細節在 `env-profiles/README.md`）：
   - `ROOTMEDICALS_ENV` 現在會被程式讀：demo 路徑只在 `dev`；稽核只在 `local/dev/development/test` 放行寫入失敗。
   - Qdrant 一定要設 `QDRANT__SERVICE__API_KEY`，否則 `rootmedicals-control.sh` 不啟動它。
   - 醫師端與操作者請用 `tools/rootmedicals_client_keys.py` 發具名 key（`ROOTMEDICALS_CLIENT_KEYS_FILE`）。
   - 瀏覽器改用 HttpOnly session cookie（預設 8 小時，`ROOTMEDICALS_SESSION_TTL_SECONDS`）。
   - 稽核寫不進去時不交出臨床結果（ebm-rag 回 not_evaluable、llmxx-server 回 503），可用 `ROOTMEDICALS_AUDIT_FAIL_CLOSED` 覆寫；
     稽核檔用 `python ebm-rag/rag_core/common/audit_chain.py verify <file>` 檢查。
   - `RAG_RETRIEVAL_LOG_RETENTION_DAYS`（預設 30）、`LLMXX_SESSION_RETENTION_HOURS`（預設 72）、`ROOTMEDICALS_LOG_HMAC_KEY`。
   - Topic generation 一定要設 `LLMEBM_TOPIC_GENERATION_TOKEN`（不再信任 loopback）。
   - 公開 health 只回 ok/status；控制台腳本讀模式旗標要有 `LLMXX_SERVER_API_KEY`（讀 `/api/health/details`）。
4. **Roothinks**：
   - 網址帶 token 預設不能用了；要用的話設 `API_QUERY_TOKEN_ALLOWED=1`。
   - 正式環境沒設真的 SECRET_KEY / FERNET_KEY 會拒絕啟動。
5. **ASR**：
   - 正式環境請用 gunicorn（`wsgi.py` + `gunicorn.conf.py`）。
   - 新增套件 `gunicorn==23.0.0`。
6. **DTM**：
   - 要用跳過權限、自訂執行程式、非白名單 API 主機，都要明確設環境變數或設定檔才行（見 DTM 的 SECURITY.md「Hardened Defaults」）。
   - confirmSuite 會要人確認。

## 5. 需要你決定的事

**Roothinks**
1. `docker-compose.override.yml` 會讓單純的 `docker compose up` 進入 dev 模式並關掉驗證。如果公開 VM 是這樣啟動的，就等於沒有驗證。這次沒動它，要你決定。
2. 取消如果發生在 provider 已回傳之後，仍記為「取消」，token 照記。
3. prereg 的 K4 門檻 0.05 是我暫定的。prereg 還少兩個指標（Incorrect-Hypothesis Contamination、Specialization Retention）。

**DTM**
4. 一次性確認碼存在使用者家目錄的檔案裡，同一個 OS 使用者下、能跑 shell 的 agent 讀得到。真正強的保護要靠 MCP elicitation。
5. 會產生未追蹤檔案的測試套件，每次都要重新確認。
6. USD 預算在沒有價格資料時，第一次呼叫後就會停。
7. Track 1 的 Delayed 交付在 DTM 沒做；Jules 進行中的 HTTP 請求無法中途取消。

**ASR**
8. norm_v2 的切字規則：
   - 日文句子裡有假名時，漢字算日文；
   - 韓文按音節切；
   - 數字算拉丁詞。
   評分 CLI 預設仍是 norm_v1。

**Rootmedicals（臨床行為，最重要）**
9. 綠燈變得嚴很多：
   - 要引用高等級證據；
   - 每個主張都要通過驗證；
   - 模型的「黃燈 + 分數 ≥90」不再升成綠燈。
10. 正式環境沒設 claim_verify 的 LAVA 連線就不會出現綠燈。每次有評論的查詢會多一次 LLM 呼叫（多一筆費用）。
11. 證據不足顯示「黃燈 + evidence_basis 警告」，不是灰燈，因為客戶端的灰燈代表「處理中」。
12. llmebm 的 GET user-state 和主題閱讀端點仍是公開的，只有四個會花錢或改資料的端點要金鑰。

**Rootmedicals Round 2（臨床與營運行為的改變，每一項都要你確認）**
13. demo 路徑（ebm-rag demo 驗證器與 synthetic fallback、llmxx demo fixture）只在 `ROOTMEDICALS_ENV=dev` 才會啟用；`dev.env` 設的是 `local`，所以那裡 demo 預設是關的，要用 demo 啟動器。
14. demo 驗證器不再有字詞重疊的退路：驗證器不能用時一律不給綠燈。demo 不能把正式閘門的黃燈升成綠燈，正式閘門在 demo 也照跑。
15. 摘要 `short_comment` 也要通過驗證；每個主張都要有自己被引用的高等級證據；驗證器只看被引用的 chunk（每段截 4000 字）；「supported」必須指到在範圍內的 chunk id；
    超過 12 個評論不給綠燈；模型要回 `evidence_sufficiency` 欄位，沒回就不給綠燈；拒答 regex 擴充（可能讓更多答案變黃燈）。
16. 生成和驗證用同一個模型時預設不給綠燈，除非設 `ROOTMEDICALS_ALLOW_SELF_VERIFICATION=1`。
17. Medpilot（llmebm）也套用同樣的閘門：沒過就回「證據不足」。
18. llmxx-server 的 `evidence_backed` 只在上游驗證 pass、沒有矛盾、摘要被支持、證據足夠時才是 true；demo 內容在 dev 以外一律不能綠燈。
19. 稽核寫不進去時，正式環境不交出臨床結果（ebm-rag 回 not_evaluable，llmxx-server 回 503 audit_unavailable）。這是「寧可不給建議也不留無紀錄的建議」，可能在磁碟滿時讓服務看起來停擺。
20. embedding adapter 不回報 token 數，所以有 embedding 的查詢 `token_usage.complete` 一律是 false，費用估計是下限。
21. 保存期限：`retrieval_logs` 30 天（只存 HMAC 參照）；llmxx-server session（含 dx/tx/hx 和回應全文）72 小時後刪除，之後醫師端就查不到那次結果。
22. 瀏覽器 session cookie 預設 8 小時（上限 12 小時）。Round 2 Fix-2（審查 N8）起，`DELETE /auth/session`（或頁面上的 `window.rootmedicalsSignOut()`）會在伺服器端撤銷該 session；但撤銷表只在該服務行程的記憶體裡，服務重啟後消失、多 worker 部署時只有收到登出的行程知道，頁面也還沒有登出按鈕。要立刻全面切斷，仍請撤銷 client key 或換主金鑰。
23. Topic generation 一定要設 token；`.env.topic.example` 的佔位值不算。公開 health 只回 ok/status。

**Rootmedicals Round 2 延後或不修（都是 Low，需要你決定）**
24. 「confused deputy」（F12，Low）：llmebm 公開的 GET（scope-review 狀態、readiness、revisions）會用服務金鑰呼叫 ebm-rag。這次不修，理由：只讀、回的是主題與證據版本的指紋與審核狀態，不含病歷；
    公開主題頁需要它們判斷內容是否過期。要改的話是產品決定（主題閱讀頁要不要登入）。
25. 雜湊鏈只能偵測檔案內的修改或刪除，擋不住能整份重寫檔案的人；要真的防竄改需把最後的 `record_hash` 定期匯出到別的系統（文件有寫做法，沒有自動化）。
26. Windows 上稽核檔的鎖只在同一個 process 內有效（Linux 用 fcntl 跨 process）。
27. PowerShell `RootMedicals-Control.ps1` 的 LiveSynthetic 模式用 docker compose 啟 ebm-rag 時沒有設 `ROOTMEDICALS_ENV=dev`，所以 ebm-rag 那一側的 synthetic fallback 會是關的（fail closed）；要用的話需要你決定 compose 的 dev 設定方式。

## 6. 最後一次累積重審（四個 repo 都在最終版本重跑）

最終結果見 `PHASE_RESULTS.md` 最後一節「最終累積重審」。

## 7. 沒做到或沒驗證的

- **Roothinks**：這台機器下載不到 torch（pytorch 下載站被擋），所以有 51 個需要 torch 的測試跳過。GitHub CI 有裝完整依賴。
- **ASR**：Docker 映像、GPU、GKE 部署都沒有在真機上建或跑過；只跑了單元測試。
- **Rootmedicals**：Round 1 這裡列的舊問題，Round 2 都已處理（見第 3 節 Round 2 表）。Round 1 的寫法有兩處要更正：
  - 「port 33301/33300 仍綁所有網卡」漏了更嚴重的：`rootmedicals-control.sh` 把三個 API（8001、33301、8017）綁 0.0.0.0，而且啟動沒有驗證的 Qdrant（F4）。
  - 「`llm_routes.py` 有開放的路由」說過頭了：那個 Flask blueprint 從來沒有註冊，實際上沒有對外服務；Round 2 已刪除。
  - 「`evidence_backed` 在正式環境永遠是 false」沒說後果：唯一能顯示「有證據支持」的路是閘門最弱的 demo 模式（F1、F3）。
- **Rootmedicals 這台機器驗不到的**：
  - venv 沒有 jinja2，llmebm 的 `main_ebm.py` 仍只能用原始碼／AST 檢查；授權與閘門邏輯用直接呼叫的單元測試驗證。
  - PowerShell 腳本（控制台、Start-LLMXX-Server）的改動沒有在 Windows 上實跑；`rootmedicals-control.sh` 有用假的 qdrant 實跑。
  - pip-audit 只在本機跑過 `requirements-ci.txt` 和 `llmebm/requirements.txt`（都沒有已知漏洞）；其他需求檔要等 CI 的報告。
- **不在 Round 2 範圍（G11，需要擁有者的硬體、資料或帳號）**：用真的供應商跑實驗、真實多語音檔金標準集、臨床醫師參與的真實醫療評估、
  GPU VRAM 實測、壓力／長時間測試、備份還原、完整的使用者帳號／SSO／RBAC（Rootmedicals 目前是具名 client key，不是使用者帳號）。
- **所有實驗數字**（Roothinks 的 PTSC 框架、Rootmedicals 的 E 組基準）都是假 provider 或合成資料，不代表真實效果或臨床效果。

## 8. 你怎麼 audit

- **每個 repo**：在 GitHub 比較 `claude/commercial-grade-20261211` 和上面表格的「起點」。每個 commit 都對應一個驗收條件編號（R0-x、D2-x、A3-x、M4-x）。
- **重跑測試的指令在 `HANDOFF.md` 第 3 節。**
- **Rootmedicals Round 2**：比較凍結點 `68bdbcd` 和分支最新。每個 commit 訊息都有「在凍結點上失敗」的斷言訊息。建議先看 `9b1553a`（F1）、`d21ff32`（F2/F7/F8）、`447c152`（F3）、`36744e7`（F9）。
- **建議看的順序**：
  1. Rootmedicals 的 `f53cd03`（燈號規則）；
  2. Rootmedicals 的 `739d1a4` 和 `38be139`（稽核不含病歷）；
  3. DTM 的 `d6d3b31`（人工確認）；
  4. Roothinks 的 `574f80a` 和 `4cc6365`（用量帳本）。
