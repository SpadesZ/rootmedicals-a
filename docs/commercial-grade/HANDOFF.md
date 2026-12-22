> **權威說明（2026-12-12）**：本文件是 supporting（怎麼跑測試、環境變數）。Rootmedicals 新接手者請先讀 `docs/SAI.md`（版本與啟用狀態看它的第 0 節；目前沒有啟用的版本），再讀 `PROJECT_STATE.md`（現況唯一入口），最後才讀本文件與 `REPORT.md`。
> 程式碼的家：**SpadesZ/rootmedicals-a**（公開，擁有者 2026-12-12 決定）。擁有者 2026-12-12 起不准再改 LAVA-Cowork 的 repo。舊 SHA 與本 repo SHA 的對照看 PROJECT_STATE.md 第 13 項。

# Handoff：四個系統商用等級優化

更新：2026-12-11。這份給下一個接手的人或 AI。先讀 `REPORT.md`，再讀這份。

## 1. 現在的狀態

- Phase 0～4 全部自審通過，最終累積重審結果在 `PHASE_RESULTS.md` 最後一節。
- 四個 repo 的工作都在分支 `commercial-grade-20261211`，**都沒有合併**。
- 擁有者 rickiekuo 要先 audit。**不要合併、不要推到 main 或預設分支。**
- 沒有開 PR。要不要開 PR，或要不要合併，由擁有者決定。

| 系統 | Repo | 比較的起點 | 分支最新 |
|---|---|---|---|
| Roothinks | SpadesZ/roothinks-1.0.1 | `codex/integration-hotfix-r7-20261102` (a0f0c32) | 見 git log |
| Dev Triangle MCP | SpadesZ/dev-triangle-mcp | `main` (10368d6) | 見 git log |
| ASR | LAVA-Cowork/LAVASR | `main` (ee94334) | 見 git log |
| Rootmedicals | SpadesZ/rootmedicals-a（原 LAVA-Cowork/rootmedicals） | 原 `main` (aa28f18)＝本 repo 同步 commit；Round 2 從凍結點 `68bdbcd`（舊 SHA）開始 | 見 git log |

參考：SpadesZ/rootmedicals-a 的 `fix/client-endpoint-and-stale-paths` 已移植到 Rootmedicals（M4-1），原分支沒有動。

## 2. 文件在哪裡

每個 repo 的 `docs/commercial-grade/`：
- `REPORT.md`：總報告：做了什麼、部署影響、要擁有者決定的事、沒驗證的。
- `ACCEPTANCE_CRITERIA.md`：驗收條件 G1–G5、Phase 0（R0/D0/A0/M0）、R1、D2、A3、M4。
- `PHASE_RESULTS.md`：每個 phase 的自審紀錄與測試數字。
- `HANDOFF.md`：本文件。

## 3. 怎麼重跑測試

**Roothinks**（Python 3.12，依賴在 `requirements*.lock`）：
```
python -m pytest tests test/unit -q -p no:cacheprovider --tb=short
```
沒有 torch 時，需要 torch 的測試會跳過（約 51 個）。

**Dev Triangle MCP**（Python 3.12+，`requirements-dev.txt`）：
```
python -m pytest -q tests
python tests/protocol_smoke.py
python tests/report_server_smoke.py
```

**ASR / LAVASR**（Python 3.11，`requirements-ci.txt`）：
```
LAVASR_REQUIRE_FLASK_TESTS=1 python -m pytest -q -p no:cacheprovider
```

**Rootmedicals**（Python 3.11 與 3.12 都要過，`requirements-ci.txt`；Dockerfile 用 `python:3.12-slim`，只有 `roothinx/Dockerfile` 仍是 3.10。2026-12-12 更正：原寫「3.12 與 3.10；Dockerfile 用 3.10」，Round 3 Fix-3 的 87f1b55 已改）。四組要分開跑，因為測試檔名會撞：
```
python -m pytest -q -p no:cacheprovider tests
python -m pytest -q -p no:cacheprovider llmxx-server/tests
python -m pytest -q -p no:cacheprovider llmebm/tests
python -m pytest -q -p no:cacheprovider ebm-rag/tests
```

Round 2 結束時：tests 31、llmxx-server 54、llmebm 120、ebm-rag 212，共 417 passed（Round 1 是 305）。
Round 2 Fix-2 結束時：tests 36、llmxx-server 66、llmebm 124、ebm-rag 223，共 449 passed，沒有 skip（本機 Python 3.12）。Round 2 的 bb1af00 在 CI run 48792130920 全綠。
Round 3 Fix-3 之後的結果不再抄在這裡：看 `PROJECT_STATE.md` 第 7 項（CI run 與報告連結）。瀏覽器 e2e：`xvfb-run -a python -m pytest -q tests/e2e`（CI 用 Chrome，`ROOTMEDICALS_REQUIRE_E2E=1`）。

**Rootmedicals Track 1 E 組基準**（合成資料，不是臨床驗證；Round 2 有 16 題，基準數字見 REPORT 第 3 節）：
```
python ebm-rag/tools/run_track1_eval.py --help
```

**Rootmedicals 稽核檔檢查**（雜湊鏈）：
```
python ebm-rag/rag_core/common/audit_chain.py verify <audit.jsonl>
```

**Rootmedicals 發／撤銷具名 client key**：
```
python tools/rootmedicals_client_keys.py --file <path> add <client_id> --service LLMXX_SERVER_API_KEY
python tools/rootmedicals_client_keys.py --file <path> revoke <client_id>
```

## 4. 重要的新設定（環境變數）

**Roothinks**
- `API_QUERY_TOKEN_ALLOWED`：預設 0。
- 正式環境必須設 `SECRET_KEY` 和 `FERNET_KEY`。
- `OPENROUTER_MAX_RETRIES`：預設 2。

**DTM**
- `ANTIGRAVITY_AGY_SKIP_PERMISSIONS`
- `ANTIGRAVITY_COMMAND` 和 `ANTIGRAVITY_ALLOWED_COMMANDS`
- `DEV_TRIANGLE_ALLOWED_API_HOSTS`（或 `config/api-endpoints.json` 的 `allowedHosts`）
- `DEV_TRIANGLE_MAX_WORKERS`：預設 4。
- `DEV_TRIANGLE_CONFIRM_MODE`：auto、code 或 flag。

**ASR**
- `LAVASR_API_TOKEN`：必設，沒設就 fail closed。
- `LAVASR_AUTH_DISABLED=1`：只限開發。
- `LAVASR_SECRET_KEY`
- `LAVASR_MAX_UPLOAD_MB`：預設 500。
- `ASR_ALLOW_TRUSTED_PICKLE_FALLBACK`
- `ASR_SLOT_LANGS`、`ASR_MAX_SLOTS`、`LAVASR_LANGUAGES_FILE` 或 `LAVASR_LANGUAGES_JSON`
- `LAVASR_LID`
- `ASR_SHARE_MODEL`：設 0 可以關掉共用模型。
- `LAVASR_ALLOW_UNSAFE_WERKZEUG`

**Rootmedicals**
- 金鑰：`EBM_RAG_API_KEY`、`LLMXX_SERVER_API_KEY`、`LLMEBM_API_KEY`，最少 24 字元。
- 開發用：`ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加上 `ROOTMEDICALS_ENV=dev`。
- 稽核檔位置：`EBM_RAG_AUDIT_LOG_PATH`、`LLMXX_AUDIT_LOG_PATH`。
- 費用估計：`EBM_RAG_MODEL_PRICES_JSON`。
- Round 2 新增（說明在 `env-profiles/README.md`）：
  - `ROOTMEDICALS_ENV` 現在會被程式讀（demo 只在 `dev`；稽核寫入失敗只在 `local/dev/development/test` 放行）。
  - `ROOTMEDICALS_CLIENT_KEYS_FILE`、`ROOTMEDICALS_SESSION_TTL_SECONDS`。
  - `QDRANT__SERVICE__API_KEY`（Qdrant 必設）。
  - `ROOTMEDICALS_AUDIT_FAIL_CLOSED`、`ROOTMEDICALS_LOG_HMAC_KEY`、`RAG_RETRIEVAL_LOG_RETENTION_DAYS`、`LLMXX_SESSION_RETENTION_HOURS`。
  - `ROOTMEDICALS_ALLOW_SELF_VERIFICATION`（預設關：生成和驗證同一模型不給綠燈）。
  - `LLMEBM_TOPIC_GENERATION_TOKEN` 現在是 topic generation 的必要條件。
- Round 3 Fix-3（53b90d6）：瀏覽器 session cookie 名稱從 `rm_session` 改成每個服務一個 `rm_session_<服務>`（例如 `rm_session_ebm_rag`），登入一個服務不會把另一個登出（`env-profiles/README.md`）。

## 5. 要小心的地方

- Rootmedicals 的生成模型輸出只能經過 `ebm-rag/rag_core/core4_ragging/model_output.py` 的白名單進流程；**不要再從結果 dict 的 key 判斷要不要跑閘門**，閘門狀態只放在流程的區域變數。新增模型欄位時，要同時加進白名單和 `ebm-rag/tests/test_r2_model_output_injection.py`。
- Rootmedicals 的 `service_auth.py`、`auth_fetch.js`、`body_limit.py` 各有三份（ebm-rag、llmxx-server、llmebm），`audit_chain.py` 有兩份（ebm-rag、llmxx-server），**內容必須一模一樣**，改一份要全部一起改（有測試檢查）。
  Round 3 Fix 4 起，禁忌與出血規則 `contraindication_rules.py` 也有兩份（`ebm-rag/rag_core/core4_ragging/`、`llmxx-server/server_app/core/`），同樣必須一模一樣（`tests/test_r3_fix4_contraindication_cross_service.py` 比對 sha256）；改詞表或否定範圍時兩份一起改，並用審查者的原句加測試。
- Rootmedicals llmxx-server 的病例屬於送出它的 client（Fix 4）：新讀取端點一定要用 `get_owned_session`／依 `owner_client_id` 過濾，別人的回 404。
- Rootmedicals Fix 5（2026-12-12，修 Round 3 review b 與 SAI 稽核 r2）：禁忌閘門讀完整病歷，截短的欄位不給綠燈並標「已截斷」；Medpilot 問題也過病人端閘門；出血詞表規則版本 `contraindication-rules/1.1`，片語表 `tests/fixtures/hard_gate_bleeding_phrases.tsv` 只能加列、不能刪改（`.baseline.sha256` 釘住）；醫師頁重新整理後仍顯示已記錄的決定。llmebm 的測試不要 `import main_ebm`（CI 沒有 jinja2），用 AST 取函式。最後 HEAD 與 CI 看 `PROJECT_STATE.md` 第 2、7 項。
- Rootmedicals Fix 6（2026-12-12，修 Round 3 review c 與 SAI 稽核 r3）：規則版本 `contraindication-rules/1.2`，比對時另外看去掉中文空白、接回斷行連字號的版本，核心醫學字容許 1 個編輯距離與 OCR 字形混淆（`FUZZY_TARGETS`、`FUZZY_EXCLUDED_WORDS`；新增會誤中的真實英文字時加進排除清單並補 `NoFalseAlarmOnOrdinaryWordsTests`）；until／since／except 結束否定。這個閘門**只管出血與過敏性休克**（SAI A-10、PROJECT_STATE D21），綠燈畫面有固定的範圍說明（三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`、浮窗的 `GREEN_SCOPE_NOTE`，文字要同義）；`ebm-rag/tests/test_fix6_known_green_scope.py` 是範圍紀錄，補了出血以外的規則就把它翻成橘燈。OCR 不再截短 SOAP 欄位，截短只在 `clinical_mapper.py`。e2e 的埠可用 `ROOTMEDICALS_E2E_PORT_RANGE` 限定。最後 HEAD 與 CI 看 `PROJECT_STATE.md` 第 2、7 項。
- Rootmedicals Fix 7（2026-12-12，修 Round 3 review d 與 SAI 稽核 r4）：規則版本 `contraindication-rules/1.3`，`find_unnegated` 在 1.2 的比對都找不到時才跑第二輪（`EXTRA_STEMS` 的血字共現、中文部位字＋血、外語；`_joined_fragment_spans` 的字中空白；混淆字母加 b／8、g／q），所以 1.2 的結果不會變；新增寫法時加 `EXTRA_STEMS` 並在片語表加列（只增不減）、在 `ebm-rag/tests/test_fix7_bleeding_wordings.py::NoFalseAlarmTests` 補不能誤中的句子。綠燈說明分開出血事件與出血風險（三份 `rm_ui.js` 與浮窗要同義）；caution 閘門要文獻也提到出血風險才把綠燈降黃（SAI INV-M1 (r)）。`auth_fetch.js` v0.5：`fetch(url, { rmSignIn: false })` 收到 401 不開登入框（首頁搜尋打字時用）。README 不能寫臨床驗證或醫師端 OCR（`tests/test_fix7_readme_claims.py`）。最後 HEAD 與 CI 看 `PROJECT_STATE.md` 第 2、7 項。
- Rootmedicals 2026-12-19（只改文件）：工作分支改名為 `commercial-grade-20261211`（OD-18）；2026-12-14 的歷史改寫（OD-17）讓文件裡的舊 SHA 都不在分支上，換算看 `docs/commercial-grade/SHA_MAP_2026-12-14.md`。修正循環依 OD-16 停下（程式審查 78 → 78 → 72），未解缺陷在 PROJECT_STATE D24～D29，擁有者待決 P15～P17；SAI 候選是 v0.1.6-proposed（A-15、A-16）。
- Rootmedicals Fix 9（2026-12-22，擁有者 OD-19 之後，修 Round 3 review e）：規則版本 `contraindication-rules/1.4`；新增第三層 `find_bleeding_word`（沒被明確否定的出血相關字 → 至少黃燈，只會升燈；ebm-rag 警告 `patient_bleeding_word_review`、llmxx 原因 `patient_context_bleeding_word_review`、`final_gate.bleeding_review_word` 只寫字根類別），抗凝禁忌任意語序、雙重與限時否定、否定清單、風險字詞改走黃燈；Medpilot `safety_caution` 最多黃燈、Esc 關閉；醫師頁不顯示內部金鑰名稱。改規則時兩份規則檔一起改（sha256 相同），片語表只加不減（249 列）。程式 commit 2a3cc15、SAI commit 4da1e1f，CI run 50987394362 success（3 個只報告的 pip-audit 是 Pillow 新 CVE，PROJECT_STATE D32）；分支 HEAD 是之後只改文件的 commit。
- Rootmedicals Fix 10（2026-12-22，修 Round 3 review f 與 SAI 稽核 r6；已實作，待獨立審查）：規則版本 `contraindication-rules/1.5`。否認清單規則在 `_list_members`（成員之間只能是連接詞、逗號或「、」，逗號只在最後一個連接詞之前）；`find_bleeding_word` 要每個讀法都被否定才算否定，新的 `_line_view` 讓換行結束否定範圍（ebm-rag 交給規則檔的文字與 llmxx `clinical_mapper._full_text` 都保留換行）；「血液」只在 `_ZH_BLOOD_TEST` 的檢查寫法排除。`server_ocr.LITERAL_REPLACEMENTS` 的每一列不能改變否定詞數（`llmxx-server/tests/test_fix10_ocr_and_final_gate.py`），閘門也讀 `normalizations` 的 `from`。片語表 277 列。程式 commit 294e466（CI run 51002853135）、SAI commit 65d49c5（CI run 51003923214），都 success（3 個只報告的 pip-audit 是 Pillow CVE，D32）；分支 HEAD 是之後只改文件的 commit。
- Rootmedicals 證據補強（2026-12-22）：每個 Fix 9／Fix 10 修正的來源與論證在 `docs/commercial-grade/EVIDENCE.md`（段落編號 `EV-RM-…`，規則檔註解會指到它）。之後的修正也要在這裡加一段（SAI 第 10 節，A-19）；審查者要檢查。待擁有者：PROJECT_STATE P19。commit bf4d76c，CI run 51054436988 success。
- Rootmedicals 的 venv 沒有 jinja2，llmebm 的 `main_ebm.py` 只能用原始碼和 AST 檢查。這表示作者沒有實際跑過 llmebm 真正 app 的授權；
  獨立審查者把 ML import 換成替身後實跑過，授權成立。Round 2 的 llmebm 行為（topic 授權、Medpilot 閘門、endpoint_auth）用直接呼叫的單元測試驗證，接線仍是 AST 檢查。
- ASR 的 norm_v1 要保持一個位元組都不變，舊分數才能比較。新規則只能加在 norm_v2。
- ASR 的 gunicorn 只能開 1 個 worker，因為模型和工作狀態在記憶體裡。
- Roothinks AGENTS.md 規則：不能提交 `.env`、`data/`、執行時資料庫、論文、log、模型檔、`.codegraph/`。
- 所有實驗數字都來自假 provider 或合成資料。

## 6. 下一步建議（等擁有者 audit 之後）

1. 擁有者先決定 `REPORT.md` 第 5 節的事項（Rootmedicals 在第 9～12、Round 2 的第 13～27 項、Round 2 Fix-2 的第 28～38 項），尤其是 Rootmedicals 綠燈規則和 Roothinks 的 docker-compose.override.yml。
2. 合併前，在真機上跑一次：
   - ASR Docker / GPU；
   - Rootmedicals VM 的 TLS 反向代理和 thin client 新網址；
   - Roothinks 完整依賴（含 torch）。
3. **Roothinks**：用真的 provider 跑 EXP-PTSC-T1-001 的 E 組和 A 組，先補齊 prereg 少的兩個指標。
4. **Rootmedicals**（Round 1 列的三件事 Round 2 已做完：retrieval_logs 不存原文、`evidence_backed` 由正式驗證決定、所有 LLM 呼叫進稽核）：
   - 在 Windows 實跑改過的 PowerShell 控制台與 Start-LLMXX-Server（Round 2 沒有 Windows 機器可跑）；
   - ~~決定要不要把 Dockerfile 和 CI 換成 Python 3.12~~（2026-12-12 更正：Round 3 Fix-3 的 87f1b55 已換成 CI 3.11／3.12、Dockerfile `python:3.12-slim`，Pillow>=13、filelock>=4.3）；剩下：映像還沒有真的建過一次，`roothinx/Dockerfile` 仍是 3.10；
   - 把稽核雜湊鏈的最後 `record_hash` 定期匯出到別的系統；
   - 用真的供應商與臨床醫師做評估（G11，範圍外）。
5. **DTM**：如果要做 Track 1 的 Delayed 組，在 job 層加延遲交付。
6. **ASR**：做真正的「一句話多語言」：
   - 在登錄表加第三種語言；
   - 用 norm_v2 和盲測 CLI 建基準。
