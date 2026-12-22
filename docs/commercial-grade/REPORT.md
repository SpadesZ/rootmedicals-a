> **權威說明（2026-12-12）**：historical（工作紀錄）。Rootmedicals 的現行規格看 `docs/SAI.md`（候選，未啟用），現況看 `PROJECT_STATE.md`；本文件第 5 節的待決事項仍有效，由 PROJECT_STATE.md 第 8 項引用。

# 四個系統「商用等級」分 phase 優化：總報告

日期：2026-12-11
狀態：**全部 phase 自審通過，等你 audit。沒有合併任何東西。**

這份報告在四個 repo 的同名分支 `commercial-grade-20261211` 都有一份，內容相同，路徑是 `docs/commercial-grade/REPORT.md`。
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
| Rootmedicals | SpadesZ/rootmedicals-a（原 LAVA-Cowork/rootmedicals；SHA 對照看 PROJECT_STATE.md 第 13 項） | main @ aa28f18 | 16 + 文件；Round 2 再 11 個（凍結點 68bdbcd 之後）；Round 2 Fix-2 再 7 個 + 文件（bb1af00 之後） | 沒有 CI → 305 passed（Round 1）→ 417 passed（Round 2）→ 449 passed（Round 2 Fix-2，4 組） | Round 2 的 bb1af00：CI run 48792130920 成功（4 組測試 × Python 3.10／3.12 全過；pip-audit 只報告，見第 7 節）。Fix-2 的 commit 寫報告時只在本機跑過（Python 3.12），CI 結果看 GitHub Actions |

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
    與來源矛盾的主張也能綠燈並標成 `evidence_backed`（F1）；`short_comment` 這句摘要也沒被驗證（F2）。Round 2 M5-1、M5-2 修了審查重現的路徑，
    **但第二次獨立審查（N1、N3）發現生成模型只要在輸出 JSON 裡多寫幾個 key（例如 `_production_gates_done`、`summary`）就能跳過驗證器或顯示沒驗證的摘要，
    所以 Round 2 的「已修」只算部分；Round 2 Fix-2 才把模型輸出和流程控制狀態分開（見下面 Fix-2 的表）**；
  - 沒來源的替代方案不顯示（Round 2 Fix-2 起：替代方案沒有經過驗證器，所以一律不回傳，見第 5 節第 29 項）。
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

### Phase 4 Round 2 Fix-2：依第二次獨立審查修正（Rootmedicals，bb1af00 之後）

第二次獨立審查（60/100，1 Critical、2 High、1 Medium、4 Low）的核心問題：**ebm-rag 把生成模型回的 JSON 物件直接當流程狀態用**，
模型自己寫的 key 會被當成可信的控制欄位讀回來。結果在正式模式（`ROOTMEDICALS_ENV=vm`）下，與唯一引用來源矛盾的主張可以拿到綠燈、
`evidence_backed=True`，驗證器根本沒被呼叫（N1）。觸發點是模型輸出，所以只要索引裡的文件 chunk 帶有提示注入就夠了。

修法（根本原因，不只修審查的探針）：
- 模型輸出先經過白名單（`ebm-rag/rag_core/core4_ragging/model_output.py`），只留 `light_color`、`llmaaj_score`、`evidence_sufficiency`、
  `short_comment`、`rag_comments`（topic/comment/evidence_level/grade/sources）、`alternatives`、`warnings`，放進**新的** dict；
  模型回的 warning 一律改成 `model_reported_warning`，不能冒充流程的 warning code。
- 要不要跑燈號閘門、正式驗證閘門、demo 閘門，只看流程自己的區域變數，不看結果 dict 裡的任何 key。
- 每則評論的 `evidence_level`／`grade` 一律用檢索 metadata（chunk 的 OCEBM／6S 等級）覆寫，模型自報的等級不再被信任。
- llmxx-server 自己再檢查一次：`evidence_backed` 除了上游驗證 pass，還要 `evidence_basis.status == cited_high_grade`，
  而且用 `retrieval.chunks` 的 metadata 重新算出每則評論都引用到高等級證據；摘要只看 `short_comment`，不再退回 `summary`，空的摘要不給綠燈。
- Medpilot 的證據等級改由檢索 metadata 決定，低等級證據會加上「低等級證據」標示。
- 整條路還找到一處同類問題：llmxx-server 的 LAVA `clinical_soap_parse`（模型輸出）會改寫 `tx`，而 ICD／處置硬閘門只看 `tx`，
  模型改寫就能把 ICD 與處置錯配（橘燈）洗掉。現在保留 P 欄原文 `tx_source_text`，閘門兩個都檢查。

| 審查 | 嚴重度 | 修了什麼 | 回歸測試（在 bb1af00 上因行為錯誤而失敗） | Commit |
|---|---|---|---|---|
| N1 | Critical | 模型輸出白名單；閘門只看流程區域狀態；`_production_gates_done` 這類 key 不再有作用 | `ebm-rag/tests/test_r2_model_output_injection.py`（把每個像控制欄位的 key 經 `execute_ebm_generate` 注入，斷言不會綠燈、驗證器一定被呼叫、結果與沒注入時相同）；`tests/test_r2_injection_end_to_end.py`（ebm-rag → llmxx-server → Medpilot） | 12d7c60、beb9183 |
| N2 | High | 「已經過 demo 閘門」不能由模型的 warning 決定；llmxx-server 獨立要求被引用的高等級證據 | 同上，加 `llmxx-server/tests/test_r2_evidence_backed_independent.py` | 12d7c60、e07b477 |
| N3 | High | 流程一律設定或清掉 `short_comment_claim_support`；llmxx-server 拿掉 `summary` 退路；空摘要不綠燈 | 同上 | 12d7c60、e07b477 |
| N4 | Medium | Medpilot 等級來自檢索 metadata；低等級加標示 | `llmebm/tests/test_r2_medpilot_retrieval_grade.py` | 9f25f9f |
| N5 | Low | 兩個 compose 的 qdrant 沒有 `QDRANT__SERVICE__API_KEY` 就拒絕啟動（entrypoint 守門；不用 `${VAR:?}`，因為 compose 插值不讀 env_file） | `tests/test_r2_qdrant_compose_key_guard.py` | ad9e6c2 |
| N6 | Low | 替代方案一律不回傳；`topic` 和評論一起被驗證；拒答備援 regex 補上「extrapolated from」「head-to-head … have not」「expert opinion only」等改寫 | 包含在 N1 與 N4 的測試檔 | 12d7c60、9f25f9f |
| N7 | Low，文件 | 本節與第 7 節寫進 pip-audit 結果；第 3 節 M5-1／M5-2 的「已修」加上更正 | —（文件） | 本次文件 commit |
| N8 | Low | `DELETE /auth/session` 在伺服器端撤銷該 session（行程內撤銷表，限制見第 5 節第 22 項） | `llmxx-server/tests/test_r2_session_revocation.py`、`llmebm/tests/test_r2_llmebm_session_revocation.py` | f4aa927 |
| 同類問題 | — | `clinical_soap_parse` 改寫 `tx` 不能洗掉 ICD／處置錯配 | `llmxx-server/tests/test_r2_clinical_parse_injection.py` | bb6a56a |

測試：tests 36、llmxx-server 66、llmebm 124、ebm-rag 223，共 449 passed（Round 2 是 417），沒有 skip。
Track 1 E 組基準跑兩次結果一模一樣，數字和 Round 2 相同（燈號準確率 1.0、拒答準確率 1.0、綠燈精確率 1.0、引用支持率 0.8333）。
改了既有測試的地方（行為本來就是審查要改的）都寫在 commit 12d7c60 的訊息裡。

### Phase 4 Round 3 Fix-3：前端、UX 與剩下的後端問題（Rootmedicals，7ab8487 → 2d28e9c）

以下摘自 fix agent 的報告（`/mnt/project-files/root-phases/fix3-rootmedicals-report.md`，repo 外），由 SAI agent 2026-12-12 帶進來；寫的時候這一輪**還沒有獨立審查**（2026-12-12 更正：之後 Round 3 review a 已審 c5a9670，結果與修正見下一段 Fix 4）。

- 審查並完成上一輪留下的 WIP 瀏覽器 e2e（WIP 原有 3 個失敗、1 個不穩定的測試、選擇器寫錯、Chrome 錯誤 hook 太晚裝、axe 沒固定版本、沒有 CI job）。
  現在 `tests/e2e` 用真的三個服務（假 LLM、假檢索、合成資料）跑瀏覽器測試，是 CI 必要 job「browser e2e (Chrome, py3.12)」（`ROOTMEDICALS_REQUIRE_E2E=1`）。
- e2e 找到並修好四個產品 bug：登入一個服務會把另一個登出（改成每個服務自己的 cookie `rm_session_<服務>`，53b90d6）；
  Medpilot 把證據服務停機說成「未設定金鑰」（63c9192）；灰燈沒有說下一步還問採用與否（fc29416）；醫師結果頁的來源卡只顯示內部 paper id（805c6f5）。
- 關閉審查 NEW-3（Pillow>=13、filelock>=4.3，Dockerfile 改 python:3.12-slim，CI 改 3.11／3.12，87f1b55）與 NEW-6（稽核原因代碼，0a007ce），確認 NEW-4 已在 cddf1ae 修好；Medpilot 不再在每個回答顯示 icd_missing（26ada0f）。
  NEW-1、NEW-2、NEW-5、NEW-7 在之前的 commit（199b6c3、cddf1ae、379d828）處理。新的單元測試都在凍結點 fe5cf78 上先失敗。
- 醫療安全規則沒有放寬（燈號讀原始 Hx／Dx／Tx／檢驗；每個主張要有 SUPPORTED 的高等級證據；等級來自檢索 metadata；稽核雜湊鏈；模型輸出白名單）。
- UX 文件：`docs/commercial-grade/UX_TASKS.md`、`UX_BENCHMARK.md`（e8b7833）。截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/`。
- CI run 48953597696（2d28e9c）成功；pip-audit `llmebm/requirements-scan.txt` 的 orjson 漏洞只報告，還沒有修好的版本。測試數以 CI 紀錄為準，不抄在這裡。
- 還沒做：Python 3.12 映像沒有實際建過；上傳五階段沒有在 e2e 跑完；橘燈替代方案與採用率報表等 UX 項目（UX_BENCHMARK 第 4 節）。
  Track 1 eval 由 SAI agent 在 2d28e9c 重跑一次，數字和 Round 2 相同（見 PROJECT_STATE.md 第 9 項）。

### Phase 4 Round 3 Fix 4：依 Round 3 review a 修正（Rootmedicals，c5a9670 之後）

Round 3 review a done; findings addressed in Fix 4; next: fresh review b。每個行為修正都先在凍結點 c5a9670 上寫出會失敗的測試，再修到通過。

| 審查編號 | 等級 | 修了什麼 | 測試 | commit |
|---|---|---|---|---|
| C1 | Critical | 禁忌硬閘門：ebm-rag `traffic_light.py` 與 llmxx-server `clinical_safety.py` 改用同一份 `contraindication_rules.py`（兩份內容必須一模一樣）；否定詞只蓋到同一子句（遇到 and／but／with／逗號／分號／。／，就停）；加中文（出血、解黑便、吐血…）與縮寫（GIB、UGIB、ICH…）；「無法排除」「r/o」「疑似」不算否定；看不懂的**否定**寫法偏向橘燈〔Fix 5 更正：原寫「不確定時偏向橘燈」說得太大。這只管否定詞，詞表外的出血寫法根本不會被認出；而且當時閘門讀的是截短的病歷、Medpilot 沒有病人端閘門，見 Fix 5 段〕 | `ebm-rag/tests/test_r3_fix4_contraindication_scope.py`、`llmxx-server/tests/test_r3_fix4_clinical_safety_scope.py`、`tests/test_r3_fix4_contraindication_cross_service.py`（用審查者原句）、e2e test_12 | d3a7462、7a196cd |
| H1、L9 | High、Low | llmxx-server 每筆 session 記錄送出它的 client（`owner_client_id`）；`/demo/latest`、`/api/demo/latest`、讀 session、回饋都只看自己的 client，別人的回 404；回饋記錄 client_id | `llmxx-server/tests/test_r3_fix4_session_client_scope.py`、e2e test_15 | 3088086 |
| M1 | Medium | 缺 ICD 的病例說要補什麼，不叫醫師「重新整理」；結果頁顯示病例時間、工作站與病人參照 | e2e test_14 | 301fbca |
| M6 | Medium | e2e 的假驗證器可以回 unsupported／contradicted | e2e test_13 | 7a196cd |
| M4 | Medium | ebm-rag 上傳頁改繁體中文、`lang="zh-Hant"`；「停止處理」只在處理中出現；只留一個管理連結（管理頁表單仍是英文） | e2e test_16 | df12fb3 |
| M5 | Medium | 管理端查詢結果改白話；表格在自己的捲動框裡，390 寬不再撐破頁面；工程欄位收進「技術細節」 | e2e test_17 | 3449211 |
| M3 | Medium | llmebm 科別樹讀主題索引（心臟科列出 AF）；首頁的「buyer demo」橫幅拿掉，只在有已發佈內容時列出主題 | `llmebm/tests/test_r3_fix4_topic_tree.py`、e2e test_05 | d55ba31 |
| M2 | Medium | 桌面浮窗：採用／不採用（含原因）回饋、可點的來源連結、只有橘燈置頂、gray＝「無法判讀」、處理中另用 pending | `llmxx-server/tests/test_r3_fix4_desktop_widget.py`（Qt 視窗測試在沒有 PySide6 的 CI 會 skip） | 0bf1cd6 |
| L1、L2、L3 | Low | Medpilot 空問題有文字訊息（aria-describedby）、跳到 Medpilot 的連結、開啟時聚焦輸入框；頁內標示改用文字節點與 `<mark>`，不再用 innerHTML | e2e test_18、test_19 | 4579da3 |
| L4 | Low | `verify_chain` 拒絕有重複 JSON key 的紀錄（兩份 `audit_chain.py`） | `llmxx-server/tests/test_r3_fix4_audit_duplicate_key.py` | 5b8d3b2 |
| L5 | Low | `POST /auth/session` 同一個位址 5 分鐘內錯 10 次就回 429（`Retry-After`），成功後清掉（三份 `service_auth.py`） | `llmxx-server/tests/test_r3_fix4_signin_backoff.py` | dbbf2c0 |
| L7 | Low | 本機 WebKitGTK 的 e2e `set_viewport` 重試 | e2e test_08 | 7a196cd |
| L8 | Low | `UX_TASKS.md` 對齊畫面、拿掉不實的說法 | — | 291fddf |
| L6 | Low | orjson 沒有修好的版本，**延後**（只在掃描用需求檔，pip-audit 只報告） | — | — |

截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix4/`（1280 與 390，外加 5 張桌面浮窗）。CI 與分支 HEAD 看 PROJECT_STATE.md 第 2、7 項。
還沒做：管理頁表單仍是英文；主題頁的「No content」標籤仍是英文；搜尋仍要登入；桌面浮窗沒有在 Windows 或 CI 實際開過視窗（CI 沒裝 PySide6）；`/demo/latest` 路由名稱沿用，只改了行為與文件。

### Phase 4 Round 3 Fix 5：依 Round 3 review b 與 SAI 稽核 r2 修正（Rootmedicals，9e1ed21 之後）

Round 3 review b（60/100，原始 70，Critical 封頂）與 SAI 稽核 r2（80/100，原始 85，High 封頂）的分數照錄自審查報告（reported）。每個行為修正都先寫出在修正前的程式上會失敗的測試，紅燈結果寫在 commit 訊息與 PROJECT_STATE 第 7 項。

| 審查編號 | 等級 | 修了什麼 | 測試 | commit |
|---|---|---|---|---|
| r3b C-1 | Critical | 禁忌閘門讀完整的 S／O／A／P，不讀畫面用的截短版（360／260 字）；有欄位被截短就不給綠燈，醫師頁與浮窗標「已截斷」；存起來的 ebm-rag 請求只留原文雜湊 | `llmxx-server/tests/test_fix5_full_text_gate.py`、`ebm-rag/tests/test_fix5_truncated_clinician_source.py`、`tests/test_fix5_full_text_cross_service.py`、浮窗 test_w9、e2e test_20 | 5c0ffca |
| r3b H-1 | High | Medpilot 問題文字送進 ebm-rag 的病人端硬閘門；命中時 `safety_review`、橘燈「先覆核」，不會顯示綠燈 | `llmebm/tests/test_fix5_medpilot_patient_gate.py`、e2e test_21 | 197f5b8、41d5084 |
| r3b H-2、SAI r2 H-1 | High | 出血詞表加字根（柏油便、tarry stool、coffee-ground emesis、腦溢血、hemoptysis…）、去掉看不見的字元、換掉外觀相同的西里爾／希臘字母；89 列片語表只增不減，每列兩個服務都要橘燈（SAI A-08 提議成 INV-M1 條件） | `tests/test_fix5_hard_gate_phrase_table.py`、兩個服務的 `test_fix5_hard_gate_vocabulary.py` | 33e8f1b |
| r3b L-1 | Low | 巢狀的 `labs.active_bleeding` 也算硬禁忌 | 同上 `NestedFlagTests`、`StructuredFlagTests` | 33e8f1b |
| r3b M-2 | Medium | 醫師頁重新整理後仍顯示「已記錄：不採用（原因）」與「改變決定」 | e2e test_22 | 7caa6b2 |
| r3b M-1 | Medium | 文件寫實際範圍：SAI 第 2、5、6 節（A-08）、本報告 Fix 4 列、UX_TASKS T1、T3、T5 | — | 文件 commit |
| r3b L-2 | Low | `/api/health` 的 not_ready 來自伺服器端沒裝 OCR，不是 LAVA；行為不變，補測試 | `llmxx-server/tests/test_fix5_health_scope.py` | c291d6b |
| SAI r2 M-1、M-2、L-1～L-7 | Medium、Low | SAI v0.1.2-proposed：A-07（對齊有效 SAI 的規則）、A-08、A-09（事實更正、OD-15 照錄）；每個版本釘固定 SHA；PROJECT_STATE 的 HEAD 規則、OD-15、P12、RJ 基準指令；主金鑰回饋測試 | `llmxx-server/tests/test_r3_fix4_session_client_scope.py::SessionClientScopeTests::test_other_client_cannot_post_feedback` | c291d6b、文件 commit |

沒修（PROJECT_STATE 第 10 項 B-20～B-22）：r3b L-3 管理端 RAG Operations 頁英文與原始 JSON（D13）；r3b L-4 早已有測試（`test_m5_session_retention.py`）；數值型檢驗值的閘門、Medpilot 答案第一句的改寫、片語表的臨床審閱（要醫師，G11）。
CI：最後一個改程式或 SAI 的 commit 2a6d9d5，run 48983927312 success（pip-audit orjson 照舊只報告）；中間 62eb1f7 的 run 有一次 e2e test_05 時間差失敗，2a6d9d5 修測試。最後 HEAD 看 PROJECT_STATE 第 2、7 項。截圖與 axe-core 4.14.1 結果在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix5/`（1280 與 390，0 個違規）。

### Phase 4 Round 3 Fix 6：依 Round 3 review c 與 SAI 稽核 r3 修正（Rootmedicals，9258461 之後）

Round 3 review c（78/100，有 open High，上限 80）與 SAI 稽核 r3（80/100，原始 89，High 封頂）的分數照錄自審查報告（reported）。每個行為修正都先寫出在修正前的程式（9258461）上會失敗的測試，紅燈結果寫在 commit 訊息與 PROJECT_STATE 第 7 項。

| 審查編號 | 等級 | 修了什麼 | 測試 | commit |
|---|---|---|---|---|
| r3c H-1 | High | 共用禁忌規則 `contraindication-rules/1.2`：中文字之間的空白、核心字 1 個編輯距離的錯字（hemmorhage、bleding、melana）、OCR 字母混淆（bIeeding、bleeiing、rn／m）都抓得到，寬容比對只會多抓；新字根 anaphyla*、無法止血、潛血陽性等；否定範圍遇到 until／since／except／直到／除了就結束；片語表 128 列 | `ebm-rag/tests/test_fix6_hard_gate_tolerant.py`（審查者探針、錯字／OCR／中文空白的性質測試、真實英文字不誤中）、`tests/test_fix5_hard_gate_phrase_table.py`、e2e test_23 | 7010b88 |
| r3c H-1、SAI r3 H-1 | High | 綠燈畫面（醫師頁、Medpilot、桌面浮窗）寫出範圍：「綠燈不代表沒有禁忌。系統的禁忌檢查只認得常見寫法，而且只檢查出血與過敏性休克……請醫師自己核對病史。」；SAI A-10 寫明這是「出血／過敏性休克禁忌硬閘門」，懷孕、機械瓣、腎／肝功能不全、一般藥物過敏、交互作用都**沒有**檢查（沒有新增這些規則） | `tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`、`ebm-rag/tests/test_fix6_known_green_scope.py`（範圍紀錄：斷言這些現在是綠燈）、e2e test_24 | a3d2859、7010b88、67009ce |
| r3c M-2 | Medium | OCR 路徑不在閘門前截短（原本每個欄位截到 700 字且沒記錄）；截短只由 `clinical_mapper.py` 做，記 `truncated_fields`、不給綠燈 | `llmxx-server/tests/test_fix6_ocr_full_text.py` | 0e5a76c |
| r3c M-1 | Medium | 管理端四個可捲動的 JSON 結果框鍵盤可聚焦、有名字、有焦點外框（axe `scrollable-region-focusable`） | `tests/test_fix6_green_scope_and_ui.py::AdminJsonBoxFocusTests`、e2e test_25（查詢後在 1280 與 390 跑 axe） | a3d2859 |
| SAI r3 M-1 | Medium | 文件寫實際行為：Medpilot 的問題只要提到出血（包括一般文獻問題）就是橘燈；行為沒改，列入擁有者待決 P4 與待辦 B-24（SAI A-11） | — | 67009ce |
| SAI r3 L-5 | Low | 刪掉沒有任何服務產生的 UI 原因代碼 `medpilot_question_hard_contraindication`，加測試要求每個 UI 原因代碼都有產生者 | `tests/test_fix6_green_scope_and_ui.py::ReasonCodesHaveProducersTests` | a3d2859 |
| SAI r3 L-1～L-4、L-6；r3c L-2 | Low | SAI v0.1.3-proposed（A-10～A-12）：v0.1.0 的最後文字 b837679、保存期限可設定的範圍與提議上限；PROJECT_STATE：第 14 項時間、OD-15 與 P12 改中文、B-09、RJ-12～RJ-15、Track 1 重跑、`test_fix5_health_scope.py` 是鎖定測試不是先紅後綠 | — | 67009ce |

沒修（PROJECT_STATE 第 10 項 B-23～B-25）：出血以外的禁忌規則（要醫師定規則、擁有者核准，P14）；Medpilot 只在描述病人時才算（P4）；r3c L-1 admin Query Tester 參數、L-3 390 上傳清單、L-4 Medpilot 橘燈第一句、L-5 英文頁面。
本機：四組單元測試、浮窗（0 skipped）、瀏覽器 e2e 31 個（WebKitGTK）全過；Track 1 E 組數字不變。CI：最後一個改程式或 SAI 的 commit 67009ce，run 48991784804 success（pip-audit orjson 照舊只報告）。最後 HEAD 看 PROJECT_STATE 第 2、7 項。截圖與 axe-core 4.14.1 結果在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix6/`（1280 與 390，0 個違規）。

### Phase 4 Round 3 Fix 7：依 Round 3 review d 與 SAI 稽核 r4 修正（Rootmedicals，7565e53 之後）

Round 3 review d（78/100，有 open High，上限 80）與 SAI 稽核 r4（92/100，沒有 Critical／High）的分數照錄自審查報告（reported）。通過門檻仍是 OD-16 的 > 95。每個行為修正都先寫出在修正前的程式（7565e53）上會失敗的測試，紅燈結果寫在 commit 訊息與 PROJECT_STATE 第 7 項。

| 審查編號 | 等級 | 修了什麼 | 測試 | commit |
|---|---|---|---|---|
| r3d H-1 | High | 共用禁忌規則 `contraindication-rules/1.3`：1.2 找不到時再跑第二輪，認得血字共現（vomiting／coughing up blood、blood in stool、bright red blood、bloody emesis、dark stools）、中文部位字＋血、下血、血痰、黑色便、鮮血、鼻血、日韓與歐洲語言的出血詞、字中空白（blee ding）、8 當 b；1.2 的結果不變；片語表 224 列 | `ebm-rag/tests/test_fix7_bleeding_wordings.py`、`tests/test_fix5_hard_gate_phrase_table.py`、e2e test_26 | e18fbfe |
| r3d H-1、SAI r4 M-1 | High／Medium | 綠燈說明改成分開出血事件與出血風險，拿掉「只認得常見寫法」；SAI A-14 寫出 caution 閘門（要文獻也提到出血風險才把綠燈降黃）與出血風險狀態不在硬閘門範圍（沒有新增規則） | `tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`、`ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests` | e18fbfe、SAI commit |
| r3d M-1 | Medium | 首頁搜尋打字時不再跳出登入框，改成「搜尋要先登入。」＋「登入後搜尋」按鈕；按 Enter 或按鈕才開登入框 | e2e test_27 | e18fbfe |
| SAI r4 M-2 | Medium | README 不再寫「臨床驗證狀態：已完成」、醫師端 LocalOCR、防止幻覺；SAI OC-07 | `tests/test_fix7_readme_claims.py` | SAI commit |
| r3d L-1、L-2、L-3、L-7 | Low | Medpilot 回答捲到開頭、再登入後清掉「已登出。」、浮窗標題不顯示燈號代碼、改變決定後沒有「-」 | e2e test_28～30、浮窗 W5 | e18fbfe |
| SAI r4 L-1～L-5；r3d L-4、L-5（文件） | Low | SAI v0.1.5-proposed（A-14）：第 8 節只留順序規則、完整詞表與混淆字母、第 1 節分開標狀態、PB-07 改 proposed；PROJECT_STATE：D9 寫明刪尾端驗不出、D23、B-23、RJ 標記、本機測試數標成本機紀錄；launch_service.py 開頭寫實情 | — | SAI commit |

沒修（PROJECT_STATE 第 10 項 B-20、B-26～B-28）：r3d M-2 輸血／Hb 急降（臨床門檻要擁有者與醫師定）、L-4 雜湊鏈 head hash 定期記到別處、L-5 e2e 上傳擷取路徑與失敗測試、L-6 英文頁面。
本機：四組單元測試、浮窗（0 skipped）、瀏覽器 e2e（WebKitGTK，含 test_26～30）全過；Track 1 E 組數字不變。CI 與最後 HEAD 看 PROJECT_STATE 第 2、7 項。截圖與 axe-core 4.14.1 結果在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix7/`（1280 與 390，0 個 critical／serious）。

### Rootmedicals 2026-12-19：只改文件（SHA 對照與狀態；SAI v0.1.6-proposed）

Round 3 review e（72/100，有 open High）與 SAI 稽核 r5（80/100，有 open High）的分數照錄自審查報告（reported）。程式審查分數 78 → 78 → 72 連續兩輪沒有進步，依 OD-16 停下，等擁有者決定修正循環要不要繼續（PROJECT_STATE P16）。這次**沒有改程式**。

- 2026-12-14 為了拿掉 AI 署名改寫了工作分支的歷史（OD-17）：樹沒變、SHA 全變。新增 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（51 列，每列用 tree 相等驗證）；SAI 第 0 節與 PROJECT_STATE 改用改寫後的 SHA；2026-12-19 改名 commit 改掉的歷史分支名稱已改回或加註（當時叫 `claude/commercial-grade-20261211`）。
- SAI v0.1.6-proposed：A-15（勘誤、照錄 OD-17／OD-18、PB-12：commit／PR 不得有 AI 署名）、A-16（INV-M1：風險字詞與外語否定也是橘燈、旗標最多 8 層、caution 閘門的容錯、程式與 INV-M1 不符的已知缺陷）。
- review e 的程式發現（常見出血寫法仍綠燈、抗凝禁忌的其他語序綠燈、雙重否定、AF 例行寫法誤報橘燈、Medpilot Esc、金鑰名稱、中英混雜）記成 PROJECT_STATE D24～D29、B-29～B-34；要不要改用結構性規則（出血字根沒被明確否定就最多黃燈）在 P15，請擁有者與醫師一起看。
- 最後 HEAD 與 CI 看 PROJECT_STATE 第 2、7 項。

### Rootmedicals Fix 9（2026-12-22，擁有者 OD-19 之後）：修 Round 3 review e

擁有者 OD-19（「Great 那你可以繼續做了 root那邊的」）選擇繼續修，並核准「沒被明確否定的出血字至少黃燈」。

- **第三層（只會升燈）**：病歷或 Medpilot 問題有出血相關字（血、bleed、hemo、melena、OB、transfused、bruising…）而沒被明確否定，就至少黃燈「需確認」；醫師頁結論說「病歷提到可能與出血有關的字詞……請先覆核病史」，並列出命中的字類別；Medpilot 第一則提醒說同樣的事；量測字（血壓、hemoglobin、凝血、缺血、血小板…）不算。黃燈會變多（OD-19 已預期）。
- **規則 1.4（硬閘門，橘燈）**：review e 的 10 句（melanotic stools、stool OB (+)、糞便潛血：陽性、大便黑色、仍未止血、吐咖啡色物、腦岀血、PR blood、wound oozing、heme-positive）、抗凝藥＋禁忌詞同一子句不論語序、雙重否定（not without bleeding、並非無出血）與限時否定（no bleeding in the last 2 hours）。
- **少誤報**：HAS-BLED、bleeding risk、出血風險改成黃燈（不是橘燈）；「Denies melena or hematochezia」「否認黑便及血便」這種明確否認清單是綠燈；真正的出血事件不會因此變綠。
- Medpilot 面板按 Esc 關閉、焦點回按鈕；醫師頁不再顯示內部金鑰名稱。
- SAI v0.1.7-proposed（A-17，照錄 OD-19）；片語表 249 列。r3e L-3（英文頁面）留在 backlog。
- 本機：四組單元測試、浮窗（0 skipped）、瀏覽器 e2e 38 個（WebKitGTK，含新的 test_31、test_32）全過；新測試在 9870c97 上先紅。截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix9/`。程式 commit 2a3cc15、SAI commit 4da1e1f，CI run 50987394362 整體 success（13 個 job success；3 個只報告的 pip-audit 因 Pillow 13.0.0 新公布的 CVE-2026-137940 失敗，沒有修好的版本，PROJECT_STATE D32）；分支 HEAD 是之後只改文件的 commit。

### Rootmedicals Fix 10（2026-12-22）：修 Round 3 review f 與 SAI 稽核 r6

Round 3 review f（74/100，2 個 High）與 SAI 稽核 r6（80/100，1 個 High）的分數照錄自審查報告（reported）。兩份報告都找到真正的出血事件拿到綠燈。狀態：**已實作，待獨立審查**。

- **否認清單收緊**：「No hematemesis or melena, active bleeding from the stoma」「denies melena or hematochezia, rectal bleeding today」「No hematuria and active rectal bleeding」這類句子回到橘燈；逗號只在最後一個連接詞之前延續清單，成員之間夾修飾語就是新子句；明確的否認清單仍是綠燈。
- **中文「血液」與輸血**：「痰中有血液」「大便中有血液」橘燈；「目前輸血中」「輸注紅血球」黃燈；血液檢查、血液科、紅血球數值照舊不算。
- **讀法**：第三層要每個讀法都被否定才算否定；換行與「：、 /」結束否定範圍（「藥物過敏：無、潛血 3+」黃燈）。
- **顏色、血塊、縮寫**：大便呈鮮紅色／暗紅色、red stools、clots per rectum、BRB PR、bld in stool、tar-colored stools、瀝青樣便 橘燈；紅色或粉紅色尿液、瘀青、瘀斑 黃燈。
- **OCR 替換表**不再把讀不懂的字改成「No …」；閘門也讀 OCR 原始文字。
- **綠燈說明**改成只說字根表裡的字，表以外的寫法認不出來。
- SAI v0.1.8-proposed（A-18）；片語表 277 列；規則版本 `contraindication-rules/1.5`。r3f L-1（Pillow CVE，沒有修好的版本）、L-2（管理頁）留在 backlog。
- 本機：四組單元測試、浮窗（0 skipped）、瀏覽器 e2e 40 個（WebKitGTK，含新的 test_33、test_34）全過；新測試在 5abb864 上先紅。截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix10/`。程式 commit 294e466，CI run 51002853135 整體 success（13 個 job success；3 個只報告的 pip-audit 是 Pillow CVE-2026-137940，PROJECT_STATE D32）；SAI commit 65d49c5，CI run 51003923214 整體 success（同樣 3 個只報告的 pip-audit）；分支 HEAD 是之後只改文件的 commit。

### Rootmedicals 證據補強（2026-12-22）：Fix 9 與 Fix 10 的來源與論證

照擁有者的證據規則，新寫 `docs/commercial-grade/EVIDENCE.md`：每個修正一段（問題位置、來源、論證、為什麼這樣修），醫療安全修正至少 3 個獨立來源（MeSH、ICD-10、MedlinePlus、Merck Manual、StatPearls、藥品仿單、ESC／ACC 指引、HAS-BLED 原始論文、NegEx／ConText 等臨床 NLP 論文、OCR 研究、台灣衛福部與醫院衛教）。

- 結論：17 段沒有 unsupported。Fix 9 的否認清單版本比來源寬（partly supported），Fix 10 已收緊。
- 給擁有者（PROJECT_STATE P19）：「否認 A 及 B」現在綠燈，但 ConText 把 and 當否定終止詞；第三層的德文、韓文、法文字根缺術語來源（只會升燈，沒有拿掉）。
- 程式行為沒改：兩份規則檔與 `traffic_light.py`、`medpilot.py`、`server_ocr.py` 只加指到 EVIDENCE 段落的註解。SAI v0.1.9-proposed（A-19）記錄證據規則。本機四組測試、浮窗、瀏覽器 e2e 40 個全過。commit bf4d76c，CI run 51054436988 整體 success（3 個只報告的 pip-audit failure：Pillow CVE，D32）。

## 4. 上線前一定要知道的事（部署影響）

1. **ASR、Rootmedicals（ebm-rag、llmxx-server、llmebm）現在沒設金鑰就拒絕所有請求。**
   - 要設的金鑰：`LAVASR_API_TOKEN`、`EBM_RAG_API_KEY`、`LLMXX_SERVER_API_KEY`、`LLMEBM_API_KEY`，Rootmedicals 的金鑰最少 24 字元。
   - 開發時可以用 `LAVASR_AUTH_DISABLED=1`，或 `ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加上 `ROOTMEDICALS_ENV=dev`。
2. **Rootmedicals 所有啟動方式都只綁 127.0.0.1**（Round 2：除了 VM compose，還有 `rootmedicals-control.sh`、兩個子 compose、PowerShell 啟動器與直接執行 `main_*.py`）。
   醫師端 thin client 的 `default_config.vm.json` 原本連的是已無機器的明文 http IP（34.81.209.251:8000），client 本來就會拒絕；
   Round 2 改成無法連線的 `https://…example.invalid` 佔位網址，打包時要用 `Build-ClientDelivery.ps1 -BackendUrl` 指定真正的 TLS 反向代理網址。
3. **Rootmedicals Round 2 新的部署行為**（細節在 `env-profiles/README.md`）：
   - `ROOTMEDICALS_ENV` 現在會被程式讀：demo 路徑只在 `dev`；稽核只在 `local/dev/development/test` 放行寫入失敗。
   - Qdrant 一定要設 `QDRANT__SERVICE__API_KEY`，否則 `rootmedicals-control.sh` 不啟動它；Round 2 Fix-2 起兩個 compose 的 qdrant 也會直接結束（看 `docker compose logs qdrant`）。
   - 醫師端與操作者請用 `tools/rootmedicals_client_keys.py` 發具名 key（`ROOTMEDICALS_CLIENT_KEYS_FILE`）。
   - 瀏覽器改用 HttpOnly session cookie（預設 8 小時，`ROOTMEDICALS_SESSION_TTL_SECONDS`）；Round 2 Fix-2 起 `DELETE /auth/session` 會在伺服器端撤銷。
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
11. 證據不足顯示「黃燈 + evidence_basis 警告」，不是灰燈，因為客戶端的灰燈代表「處理中」。（2026-12-12 Round 3 Fix 4 更正：桌面浮窗的 gray 已改成「無法判讀」，和網頁一致，處理中另用 pending；證據不足仍是黃燈。）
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

**Rootmedicals Round 2 Fix-2（臨床行為的改變，每一項都要你確認）**
28. 摘要 `short_comment` 是空的就不給綠燈（ebm-rag 加 `summary_claim_missing` 警告）；llmxx-server 也只顯示 `short_comment`，不再退回模型的 `summary`。
29. 替代方案（`alternatives`）一律不回傳，並加 `unverified_alternatives_withheld` 警告，因為驗證器沒有驗證它們。目前沒有介面顯示替代方案。
30. 每則評論的 `evidence_level` 改成被引用 chunk 中最好的 OCEBM 等級，`grade` 用檢索的 grade baseline（沒有就是 `unknown`）；模型自報的等級不再出現。
31. 評論的 `topic` 和評論內容一起送驗證器（`claim_verify.v0.4` 提示詞）：標題寫了內文沒有的主張，會被判不支持。
32. 拒答備援 regex 更嚴：「extrapolated from…」「head-to-head … have not」「based on expert opinion (only)」「does not address … population」及中文「外推／專家意見」會讓答案變黃燈（Medpilot 則回證據不足）。
33. Medpilot 對只有低等級證據的答案**照樣顯示，但標上「低等級證據」**並加 `low_grade_evidence` 警告，而不是拒答；要改成拒答是你的決定。
34. llmxx-server 的 `evidence_backed` 多一個條件：上游 `evidence_basis.status` 是 `cited_high_grade`，而且用檢索 metadata 重新算出每則評論都引用到高等級證據（6S 的 System／Summaries／Syntheses 或 OCEBM Level_1／Level_2）；不符時原因碼是 `evidence_not_cited_high_grade`。任何 `demo_` 開頭的 warning code 也視為 demo 結果。
35. 生成模型的名稱只從任務結果的 `model` 欄位取，不從模型輸出取；所以「同一模型自我驗證不給綠燈」在假模型的測試環境也會生效。
36. llmxx-server 的 ICD／處置硬閘門同時看 LLM 改寫後的 `tx` 和 P 欄原文：P 欄寫了跟 ICD 錯配的處置，就算 LLM 改寫成別的，也會是橘燈。
37. dev 用的 demo fixture 的 chunk 標成 Summaries／Level_1，並帶 `evidence_basis: cited_high_grade`，讓 dev 的 demo 流程仍走得通（只在 dev）。
38. **套件漏洞（審查 N7）**：CI run 48792130920 的 pip-audit 在 Python 3.10 解析時找到 pillow 12.3.0（42 個，13.0.0 修好；`requirements-ci.txt`、`ebm-rag/requirements.txt`、`llmxx-server/requirements.txt`）
    和 filelock 4.1.0（44 個，4.2.1～4.3.0 修好；`ebm-rag/requirements.txt`、`llmxx-server/requirements.txt`，經由 huggingface_hub／torch 間接安裝）；`llmebm/requirements-scan.txt`（只給掃描器）有 orjson 3.13.0 的 4 個，**目前沒有修好的版本**。
    這次**沒有升級**：pillow 13 和 filelock 4.2 以上已經不支援 Python 3.10，而 Dockerfile 用的是 `python:3.10-slim`，所以在需求檔要求新版本會讓映像建不起來。
    （2026-12-12 更正：上面是 Round 2 Fix-2 當時的狀態。Round 3 Fix-3 的 87f1b55 已升級：Pillow>=13.0.0、filelock>=4.3.0，Dockerfile 改 `python:3.12-slim`（`roothinx/Dockerfile` 除外，仍 3.10），CI 改 3.11／3.12；CI run 48953597696 的 pip-audit 除 orjson 外都通過。映像還沒有真的建過。）
    本機用 Python 3.12 解析同樣四個需求檔，除了 orjson 都沒有已知漏洞，四組測試在 3.12 也全過；建議把 Dockerfile 和 CI 換成 Python 3.12，但這台機器沒有 Docker daemon，映像沒建過，要你決定。

**Rootmedicals Round 3 Fix 4（行為改變，每一項都要你確認）**
39. 禁忌硬閘門更容易判出血：中文、縮寫、「無法排除／r/o／疑似」都算有，否定只蓋到同一子句。結果是更多病例變橘燈（寧可多覆核）。
40. llmxx-server 的病例只給送出它的 client（工作站金鑰）看；主金鑰的 client 是 `service-master-key`。**升級前已存的 session 沒有 owner，升級後任何人都看不到**（72 小時後本來就會刪）。
41. 同一個位址 5 分鐘內登入錯 10 次，`POST /auth/session` 回 429，等 `Retry-After` 秒；這張表只在行程記憶體裡，最多記 10,000 個位址。在反向代理後面時，看到的位址是代理的位址，要讓代理轉真實位址（或接受全部共用一個計數）。
42. 桌面浮窗只有橘燈會蓋在 HIS 上面；其他燈號不置頂。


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
  - pip-audit：CI run 48792130920 已經跑完六個需求檔（只報告、不擋）。`llmebm/requirements.txt`、`roothinx/requirements.txt` 沒有已知漏洞；
    其他四個的結果和處理方式見第 5 節第 38 項（pillow、filelock 要 Python 3.11 以上才有修好的版本，orjson 沒有修好的版本）。
  - Round 2 Fix-2 的 compose 守門只用 `/bin/sh` 跑過 entrypoint 指令（測試用假的 `./entrypoint.sh`），`docker compose config` 兩份都通過；沒有真的起 Qdrant 容器。
  - Round 2 Fix-2 的 session 撤銷表只在行程記憶體裡（見第 5 節第 22 項）。
- **不在 Round 2 範圍（G11，需要擁有者的硬體、資料或帳號）**：用真的供應商跑實驗、真實多語音檔金標準集、臨床醫師參與的真實醫療評估、
  GPU VRAM 實測、壓力／長時間測試、備份還原、完整的使用者帳號／SSO／RBAC（Rootmedicals 目前是具名 client key，不是使用者帳號）。
- **所有實驗數字**（Roothinks 的 PTSC 框架、Rootmedicals 的 E 組基準）都是假 provider 或合成資料，不代表真實效果或臨床效果。

## 8. 你怎麼 audit

- **每個 repo**：在 GitHub 比較 `commercial-grade-20261211` 和上面表格的「起點」。每個 commit 都對應一個驗收條件編號（R0-x、D2-x、A3-x、M4-x）。
- **重跑測試的指令在 `HANDOFF.md` 第 3 節。**
- **Rootmedicals Round 2**：比較凍結點 `68bdbcd` 和分支最新。每個 commit 訊息都有「在凍結點上失敗」的斷言訊息。建議先看 `9b1553a`（F1）、`d21ff32`（F2/F7/F8）、`447c152`（F3）、`36744e7`（F9）。
- **Rootmedicals Round 2 Fix-2**：比較 `bb1af00` 和分支最新，每個 commit 訊息都有在 `bb1af00` 上失敗的斷言訊息。建議先看 `12d7c60`（N1：模型輸出白名單）和 `e07b477`（llmxx-server 獨立檢查）。
- **建議看的順序**：
  1. Rootmedicals 的 `f53cd03`（燈號規則）；
  2. Rootmedicals 的 `739d1a4` 和 `38be139`（稽核不含病歷）；
  3. DTM 的 `d6d3b31`（人工確認）；
  4. Roothinks 的 `574f80a` 和 `4cc6365`（用量帳本）。
