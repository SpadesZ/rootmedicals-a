# Rootmedicals SAI（單一權威規格）

> **版本 v0.1.0-proposed（2026-12-12）。狀態：PROPOSED，尚未啟用，等待 Owner Gate。**
> 本文件是 Rootmedicals 的 SAI 候選版。擁有者核准並在下方登錄表啟用之前，它**不改變任何現行約束**：
> 現行有約束力的是 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Round 1～3）與擁有者決定（第 12 節）。
> 動態現況（分支、SHA、測試、審查分數、阻礙）一律看 repo 根目錄的 `PROJECT_STATE.md`，本文件不放會變動的數字。
> 程式碼的家：擁有者 2026-12-12 已決定為 **SpadesZ/rootmedicals-a**（見 PROJECT_STATE.md 第 2 項與 OC-01）。〔2026-12-12 Round 3 Fix 4 更正事實，原句說「等擁有者決定」〕

## 0. 啟用登錄表（本 repo 唯一的版本機制）

| SAI 版本 | 檔案 | 狀態 | 擁有者核准 | 啟用時間 | 規格 SHA |
|---|---|---|---|---|---|
| v0.1.0-proposed | `docs/SAI.md` | proposed | 未核准 | — | `git log -1 --format=%h -- docs/SAI.md` |

- **現行啟用版本：無。** 在擁有者核准前，SAI 只是候選；衝突時以 ACCEPTANCE_CRITERIA 與擁有者原話為準。
- 新版本：在此表加一列，舊列保留不刪（第 14 節）。不另設 ACTIVE_SPEC 檔，避免兩個機制。

### 啟用狀態用語

| 狀態 | 意思 |
|---|---|
| proposed | 本候選版新寫或新整理，擁有者還沒核准 |
| approved architectural | 擁有者已核准的方向或架構，但還不是可執行的驗收條件 |
| activated executable | 已是現行驗收條件（ACCEPTANCE_CRITERIA 或擁有者決定），而且有測試或 CI 檢查 |
| deferred | 明確延後（G11 或擁有者待決），審查者不扣分 |
| experimental | 實驗或研究用，結果不代表臨床效果 |

### 各節狀態

| 節 | 主題 | 狀態 |
|---|---|---|
| 1 | 願景與定位 | approved architectural（OD-02） |
| 2 | 產品範圍 | proposed（依程式碼整理） |
| 3 | 架構與模組邊界 | proposed（依程式碼整理） |
| 4 | 擴充與相容 | proposed |
| 5 | 資料契約與權威來源 | proposed（內容取自已啟用條件） |
| 6 | 醫療安全不變量 INV-M1～M9 | INV-M1～M7 activated executable；INV-M8 部分 proposed；INV-M9 proposed |
| 7 | 安全、隱私、授權 | activated executable（M0、M5、F7）＋ proposed 補充 |
| 8 | 階段與相依 | activated（OD-03、OD-04）＋ proposed |
| 9 | 量化驗收條件 | activated executable（引用 ACCEPTANCE_CRITERIA） |
| 10 | 獨立審查與評分 | activated（OD-07、OD-08、Round 3 評分） |
| 11 | 發布與部署閘門 | proposed（整理既有規則） |
| 12 | 擁有者決定 | 照錄；待決事項見 PROJECT_STATE.md 第 8 項 |
| 13 | 禁止行為 | 部分 activated executable，部分 proposed |
| 14 | 版本與啟用程序 | proposed（依擁有者治理規則 OD-12） |
| 15～17 | 需求對照、文件權威、未解衝突 | proposed |

---

## 1. 願景與商業定位

- Rootmedicals 是「像人腦一樣分工、賣可驗證 AI」平台裡的**醫療旗艦專業大腦**（OD-02，擁有者 2026-12-11 07:52 「目前這樣的定位是對的」）。
- 產品：**實證醫學（EBM）的臨床決策輔助**。醫師看診時，系統讀病歷內容，對照醫學證據，用燈號提示，每個提示附證據等級與出處。
- 目標品質是「商用等級」；授權與實際商業上市不在範圍，等擁有者提出（OD-01）。
- 順序：Rootmedicals 放最後（OD-03）。法規路線（醫療器材軟體）只是藍圖的推測，**沒有決定**（`product-blueprint-2026-12-11.md` 第 5 節）。

## 2. 產品範圍

在範圍內（程式碼裡有、且有測試或 e2e）：
1. 醫師端：thin-capture client 擷取 HIS 畫面 → llmxx-server OCR、SOAP 整理、ICD 對應 → 燈號（綠「可參考」／黃「需確認」／橘「先覆核」／灰「無法判讀」）＋結論＋引用來源 → 醫師記錄採用或不採用（含原因）。
2. 醫師結果網頁：llmxx-server `/demo/latest`（路由名稱沿用；它顯示的是**呼叫者這把具名 client key（工作站）自己送出**的最新病例，看不到別的 client 的病例。c5a9670 以前它顯示任何 client 的最新病例，審查 r3a H1，Fix 4 修正，事實更正）。
3. Medpilot：llmebm 的單輪證據問答，回答的每段都要命中本次檢索。
4. 主題知識頁：llmebm 首頁、科別樹、主題頁（例如 AF），含醫學審核與發佈。
5. 文獻管理：ebm-rag 上傳指引 PDF、解析、切段、向量化、索引，管理端查「為什麼是這個燈號」。
6. 稽核：每次查詢一筆 append-only、雜湊鏈稽核紀錄。
7. Track 1 E 組基準：合成資料的工程回歸（experimental，不是臨床驗證）。

不在範圍（G11，需要擁有者的硬體、資料或帳號）：真供應商與臨床醫師參與的醫療評估、壓力／長時間測試、備份還原演練、完整使用者帳號／SSO／RBAC（目前是具名 client key）。
`roothinx/` 是空殼（見第 3 節），不算產品功能。

## 3. 架構與模組邊界

依 commit 2d28e9c 的程式碼整理（`git ls-files` 可查）。

| 模組 | 位置 | 責任 | 對外介面 | 邊界規則 |
|---|---|---|---|---|
| ebm-rag | `ebm-rag/`（`main_rag.py`、`rag_core/core0～core5`、`lava/`） | 文獻收集、PDF 解析與切段（core1）、embedding（core2）、Qdrant（core3）、檢索＋生成＋主張驗證＋燈號（core4）、API（core5）、LAVA 多模型調度、稽核（`rag_core/common/query_audit.py`、`audit_chain.py`）、Track 1 評估（`rag_core/evaluation/`） | FastAPI，compose 對外 `127.0.0.1:33301` | 燈號與證據等級在這裡決定；模型輸出一律先過 `core4_ragging/model_output.py` 白名單 |
| llmxx-server | `llmxx-server/server_app/` | 接收醫師端畫面（`/api/intake`）、OCR、SOAP 整理、ICD 硬閘門、呼叫 ebm-rag、**獨立再檢查**證據（`core/response_builder.py`）、醫師結果頁與回饋（`/api/sessions/{id}/feedback`）、稽核 | FastAPI，compose `127.0.0.1:8000`；腳本 `127.0.0.1:8017` | 不信任 ebm-rag 的單一旗標；寫入端點只有 intake 與 feedback，沒有寫回 HIS 或開醫囑的路徑 |
| llmebm | `llmebm/`（`main_ebm.py`、`app/`） | Medpilot 問答、主題頁、科別樹、醫學審核與發佈、主題自動化佇列 | FastAPI，compose `127.0.0.1:8001`；腳本 `127.0.0.1:8001` | 透過服務金鑰呼叫 ebm-rag；證據等級取檢索 metadata |
| llmxx-client | `llmxx-client/apps/thin-capture-client`、`clinicalguard-standalone` | Windows 桌面端：擷取畫面、送 llmxx-server、顯示燈號浮窗；Mock HIS（ClinicalGuard） | 桌面程式；交付包由 `Build-ClientDelivery.ps1` 產生 | 只截圖與送出，OCR 在伺服器；交付包不放金鑰、只接 https 非 loopback 端點 |
| roothinx | `roothinx/` | 只有 8 行的註解檔，沒有 `app` 物件 | 根目錄 `docker-compose.yml` 會建它，但啟動指令指到不存在的 `paper_generator:app` | 缺陷，見 PROJECT_STATE.md 第 6 項 |
| legacy | `legacy/` | 舊啟動器、舊 local OCR、舊 llmebm CAD/LAVA 殘留，只留追溯 | 無 | 不得被新程式引用 |
| shared_data | `shared_data/` | 掛載目錄；只追蹤 `.gitkeep` 與 `icd10/icd10cm_master_demo.json` | 無 | 不得放病歷或執行期資料 |
| 部署與工具 | `docker-compose*.yml`、`rootmedicals-control.sh`、`RootMedicals-Control.ps1/.cmd`、`env-profiles/`、`tools/rootmedicals_client_keys.py` | 啟動、環境設定、發／撤銷具名 client key | — | 只綁 127.0.0.1；Qdrant 必須有 API key |

共用檔案規則（activated executable）：`service_auth.py`、`auth_fetch.js`、`body_limit.py`（ebm-rag、llmxx-server、llmebm 三份）與 `audit_chain.py`（ebm-rag、llmxx-server 兩份）內容必須一模一樣，改一份全部一起改（`tests/test_r3_shared_ui_kit.py`、審查 r2 的 sha256 比對）。

## 4. 擴充與相容

- 新增模型輸出欄位：同時改 `model_output.py` 白名單與 `ebm-rag/tests/test_r2_model_output_injection.py`（activated）。
- 新增拒答／降級原因：同時加進 `query_audit.SYSTEM_REASON_CODES`（`ebm-rag/tests/test_r3_audit_reason_codes.py`）與前端 `rm_ui.js` 的 REASONS（`tests/test_r3_shared_ui_kit.py`）。
- 新增服務或對外埠：同步 `docker-compose.vm.yml`、`env-profiles/README.md`、`tests/test_m5_deploy_bindings.py`。
- 新增疾病主題：照 AF 的 source policy／affected-slot map 檔格式（`rag_core/core1_ingestion/*.v1.json`）。
- 舊用戶端相容：沒有送 `clinician_source` 的舊用戶端行為不變（`ebm-rag/tests/test_r3_gate_context.py::test_without_source_context_is_unchanged`）。
- Session cookie 名稱是 `rm_session_<服務>`（例如 `rm_session_ebm_rag`），每個服務一個，同主機多服務互不登出（`tests/test_r3_session_cookie_per_service.py`）。
- 與 NOUS／DTM 的整合：藍圖說平台的驗證方法要搬過來用，但**沒有任何介面或條件**；proposed，等 Roothinks 的 Track 1 實驗結果。

## 5. 資料契約與權威資料來源

| 資料 | 權威來源 | 規則 |
|---|---|---|
| 證據等級（OCEBM Level、6S、grade） | ingest 時操作者提供的檢索 metadata | 模型自報的等級一律覆寫（INV-M3） |
| 病人臨床內容 | 醫師原文 Hx／Dx／Tx／labs（`clinician_source`、`tx_source_text`） | LLM 改寫版只能用於檢索；安全閘門讀原文（INV-M1） |
| ICD-10 | `shared_data/icd10/icd10cm_master_demo.json`、`llmxx-server/server_app/domain/icd10_master.py` | demo 主檔；正式主檔來源未定（PROJECT_STATE.md 待決） |
| 稽核紀錄 | `EBM_RAG_AUDIT_LOG_PATH`、`LLMXX_AUDIT_LOG_PATH` 的 JSONL | append-only、雜湊鏈、無病歷原文（INV-M7） |
| 檢索紀錄 `retrieval_logs` | ebm-rag state_db | 只存 HMAC 參照、30 天保存 |
| llmxx session（含 dx/tx/hx 與回應） | llmxx-server state_db | 72 小時後刪除 |
| 醫師回饋 | llmxx-server `clinical_events`（`clinician_feedback`） | 只存結果、原因代碼、燈號與最多 500 字說明 |
| 環境設定 | `env-profiles/README.md` | 金鑰只放未進版控的 `.env.topic` |
| 主題內容 | llmebm SQLite（topic_content） | 發佈要經醫學審核 |

## 6. 醫療安全不變量（第一級）

每條都有測試；測試在 CI 的必要 job 裡跑。修改任何一條都要 SAI 版本修訂與擁有者核准（第 14 節）。

| ID | 不變量 | 測試（證據） | 來源 | 狀態 |
|---|---|---|---|---|
| INV-M1 | 燈號、禁忌硬閘門、ICD 閘門、計算器讀**醫師原文** Hx／Dx／Tx／labs（與 LLM 改寫版取聯集），LLM 改寫不能移除硬閘門；llmxx-server 自己再用原文判一次。ICD／處置硬閘門同時看改寫的 `tx` 與 P 欄原文 | `ebm-rag/tests/test_r3_gate_context.py`、`tests/test_r3_clinician_source_gates.py`、`llmxx-server/tests/test_r3_clinician_source.py`、`llmxx-server/tests/test_r2_clinical_parse_injection.py`、`ebm-rag/tests/test_r3_fix4_contraindication_scope.py`、`llmxx-server/tests/test_r3_fix4_clinical_safety_scope.py`、`tests/test_r3_fix4_contraindication_cross_service.py`、e2e `test_12` | 審查 r2 NEW-1；Fix-2 同類問題；審查 r3a C1 | activated executable（事實更正：c5a9670 以前禁忌硬閘門本身可被繞過，否定詞範圍跨過子句、沒有中文與縮寫，例如「Denies chest pain and reports active GI bleeding」得綠燈，審查 r3a C1；Fix 4 改成兩個服務共用同一份規則，待 Round 3 review b） |
| INV-M2 | 每一個主張（評論內文、標題 topic、摘要 `short_comment`）都必須被**高等級證據支持**：supporting chunk 與高等級 chunk 的交集不為空，只「引用」不算；ebm-rag 與 llmxx-server 各自獨立檢查；空摘要不綠燈 | `ebm-rag/tests/test_r3_claim_high_grade_support.py`、`tests/test_r3_high_grade_support.py`、`ebm-rag/tests/test_m5_claim_scope.py`、`llmxx-server/tests/test_r2_evidence_backed_independent.py`、`llmxx-server/tests/test_final_gate_claim_support.py`、e2e `test_13`（假驗證器可回 unsupported／contradicted） | M4-2、M4-3、M5-2、M5-3、審查 F7、NEW-2、審查 r3a M6 | activated executable（事實更正：審查 r3a 在 c5a9670 用 C1 的句子得到綠燈且 `evidence_backed=true`，原因是 INV-M1 的硬閘門被繞過；Fix 4 修正，待 Round 3 review b） |
| INV-M3 | 證據等級只來自檢索 metadata，**不能由模型自報**；Medpilot 也一樣，低等級要標示 | `ebm-rag/tests/test_r2_model_output_injection.py`、`llmebm/tests/test_r2_medpilot_retrieval_grade.py` | M4-2、審查 N4 | activated executable |
| INV-M4 | 生成模型輸出先經白名單（`model_output.py`）放進新 dict；閘門狀態只在流程區域變數；模型 warning 改成 `model_reported_warning`，不能冒充流程代碼，也不顯示給使用者 | `ebm-rag/tests/test_r2_model_output_injection.py`、`tests/test_r2_injection_end_to_end.py`、`tests/test_r3_high_grade_support.py::test_model_warning_text_never_reaches_users`、`::test_five_model_warnings_do_not_hide_safety_warning_in_medpilot` | 審查 N1、N2、N3、NEW-4 | activated executable |
| INV-M5 | demo 旗標**不能繞過主張驗證**：demo 只在 `ROOTMEDICALS_ENV=dev`；請求旗標在正式環境無效；demo 只能標記、不能升燈；正式閘門在 demo 也照跑；dev 以外的 demo 內容不能綠燈 | `ebm-rag/tests/test_m5_demo_mode_gate.py`、`ebm-rag/tests/test_demo_claim_verifier.py`、`llmxx-server/tests/test_m5_production_evidence_backed.py` | M5-1、M5-4、審查 F1、F11 | activated executable |
| INV-M6 | 驗證 fail closed：驗證器出錯、沒有 claim_verify、同一模型自我驗證（預設）、沒有 `evidence_sufficiency`、超過 12 個主張 → 不綠燈；驗證器只看被引用的 chunk；拒答以結構化欄位為主、regex 只當備援 | `ebm-rag/tests/test_m5_claim_scope.py`、`ebm-rag/tests/test_m5_refusal_detection.py`、`ebm-rag/tests/test_cited_evidence_gate.py`、`llmebm/tests/test_medpilot_round2_gates.py` | M4-3、M5-3、M5-7、審查 F6、F8 | activated executable |
| INV-M7 | 稽核：每次查詢一筆 append-only 紀錄；SHA-256 雜湊鏈；每個拒答／降級都有 `SYSTEM_REASON_CODES` 裡的原因代碼；沒有病歷原文，病人只用 HMAC 參照；正式環境寫入失敗就不交出臨床結果；用量算不到時 `token_usage.complete=false` | `ebm-rag/tests/test_query_audit.py`、`ebm-rag/tests/test_m5_query_audit_integrity.py`、`ebm-rag/tests/test_r3_audit_reason_codes.py`、`llmxx-server/tests/test_intake_audit.py`、`llmxx-server/tests/test_m5_intake_audit_integrity.py`；檢查工具 `python ebm-rag/rag_core/common/audit_chain.py verify <file>` | M4-4、M5-8、審查 F9、NEW-6 | activated executable |
| INV-M8 | **測試與 repo 不放真實病人資料**：測試、e2e、截圖只用合成病例與假 LLM；稽核與檢索紀錄不存病歷原文；交付包重新檢查不夾帶執行期病歷 | 部分：`ebm-rag/tests/test_query_audit.py::test_no_clinical_text_or_identifiers_leak_into_audit_or_response_summary`、`ebm-rag/tests/test_m5_retrieval_log_privacy.py`、`tests/test_client_delivery.py::test_runtime_phi_and_secrets_are_rechecked`、`tests/test_deployment_hardening.py::test_secret_files_are_gitignored`；**缺**：沒有掃描整個 repo 的測試 | reviewer-rules「No real patient data」、UX_TASKS 量測方法 | 規則 activated；整庫掃描測試 proposed（待補） |
| INV-M9 | 系統錯誤、服務停機、未知燈號一律顯示「無法判讀」（灰），不能用臨床燈號顏色，也不問採用與否 | `llmxx-server/tests/test_r3_doctor_ui.py::test_system_error_and_unknown_lights_are_gray_cannot_assess`、e2e `test_11_evidence_service_down_reads_as_not_evaluable_not_as_a_clinical_light` | Round 3 U4／U5 | proposed（OC-03 的不一致已在 Fix 4 修正：浮窗 gray 也是「無法判讀」，處理中另用 pending；待審查） |

## 7. 安全、隱私、授權

已啟用（activated executable，引用條件編號，不重抄）：M0-1～M0-4、M4-6、M5-5、M5-6、M5-9、M5-10、G8、F7。要點：
- 所有服務沒設金鑰就拒絕（fail closed），金鑰至少 24 字元；開發繞過要 `ROOTMEDICALS_AUTH_DEV_BYPASS=1` 加 `ROOTMEDICALS_ENV=dev`。
- 具名、可撤銷的 client key（只存 SHA-256），client_id 寫進稽核。
- 瀏覽器用 HttpOnly、SameSite=Strict 的 `rm_session_<服務>` cookie，加 `X-RM-Session` 標頭；金鑰不放 JS 讀得到的地方。
- 所有啟動方式只綁 127.0.0.1，對外走 TLS 反向代理；Qdrant 一定要有 API key。
- 每個服務有 CSP 與安全標頭、沒有 inline script（`tests/test_r3_shared_ui_kit.py`）。
- 上傳只取檔名、驗 paper_id、串流時限制大小、檢查 PDF 檔頭。

Proposed（本候選版新增，待核准）：
- 稽核雜湊鏈最後的 `record_hash` 定期匯出到別的系統（REPORT 第 5 節第 25 項）。
- session 撤銷表改成跨行程（REPORT 第 5 節第 22 項）。
- 整庫合成資料掃描測試（INV-M8）。

## 8. 實作階段與相依

- 已核准的流程（OD-04）：分 phase，先訂驗收條件，做完自審，通過才往下；下一個 phase 連同前面一起重審。
- Rootmedicals 放最後（OD-03）。歷程：Phase 0（M0）→ Phase 4（M4）→ Round 2（M5、G6～G11）→ Round 3（U1～U7、F1～F8）。
- 目前階段與下一步：看 `PROJECT_STATE.md` 第 2、5 項。
- 相依：程式碼新家（擁有者決定）→ 搬移與 CI 重建 → Round 3 獨立審查。Owner Gate（本 SAI 啟用）不擋 Round 3 審查，但擋任何修改規格的工作。

## 9. 量化驗收條件

唯一來源：`docs/commercial-grade/ACCEPTANCE_CRITERIA.md`。本文件只用編號引用：
- Round 1：G1～G5、M0-1～M0-4、M4-1～M4-7。
- Round 2：G6～G11、M5-1～M5-10、Round 2 評分（歷史）。
- Round 3：U1～U7、F1～F8、Round 3 評分（功能 30、安全／隱私 20、前端與 UX 25、測試 15、部署／CI 5、文件 5）。
- 可量化的回歸基準：Track 1 E 組（`python ebm-rag/tools/run_track1_eval.py --out <file> --min-light-accuracy 1.0`），燈號正確率門檻 1.0；experimental，不是臨床驗證。

UX 的做法清單（`docs/commercial-grade/UX_BENCHMARK.md` 第 3 節，做法 1～20）是採用計畫，不是驗收條件；要升格成條件需擁有者核准。

## 10. 獨立審查與評分

- 審查者必須是全新、獨立的 agent，不能是做事的同一個 session（OD-07）。
- 每輪打分滿分 100；低於 90 繼續修；高於 90 換另一位全新審查者（OD-08）。
- 通過：**連續兩位不同的全新審查者都 > 90，而且沒有 Critical／High**；每個 repo 最多 5 輪，第 5 輪還不到就停下回報卡點。
- 上限：有 Critical 最多 60；有 High 最多 80；主要使用者流程走不完或令人困惑視為 High。
- Round 3 起用新評分（前端與 UX 25 分），審查者要自己跑真的畫面並截圖；**Round 2 舊標準的分數不計入**（OD-09、OD-10）。
- 通過後擁有者送 GPT 做外部 audit（OD-08）；外部 audit 用 `docs/commercial-grade/AUDIT_PROMPT.md`。

## 11. 發布與部署閘門（proposed，整理既有規則）

1. 不合併、不推 main，擁有者先 audit（OD-05、G1）。
2. CI 必要 job 全綠：四組單元測試 × Python 3.11／3.12、browser e2e（Chrome）；pip-audit 只報告，但新出現且有修好版本的漏洞要修。
3. Round 3 審查通過（第 10 節）。
4. 部署前在真機做：Python 3.12 映像實建、Windows PowerShell 控制台實跑、VM TLS 反向代理與 thin client 新網址（REPORT 第 7 節、HANDOFF 第 6 節）。
5. 部署設定：所有金鑰、`QDRANT__SERVICE__API_KEY`、`LLMEBM_TOPIC_GENERATION_TOKEN` 都已設；`ROOTMEDICALS_ENV` 不是 dev。
6. 臨床行為改變（REPORT 第 5 節第 9～38 項）要擁有者逐項確認。
7. 臨床醫師參與的評估（G11）完成前，不得對外宣稱臨床效果。

## 12. 擁有者決定

完整原話與日期：共用紀錄 `OWNER_DECISIONS.md`（repo 外）；repo 內的照錄與待決清單在 `PROJECT_STATE.md` 第 8 項。和 Rootmedicals 有關的已核准決定：
- OD-01 商用等級品質，授權與上市之後再說。
- OD-02 定位：醫療旗艦。
- OD-03 Rootmedicals 放最後。
- OD-04 分 phase、先訂條件、累積重審。
- OD-05 報告與 handoff 放 GitHub，不合併。
- OD-06 可在雲端工作機安裝 repo 列出的套件。
- OD-07、OD-08 獨立審查與打分循環。
- OD-09、OD-10 從使用者角度驗收，前端與後端一樣重要。
- OD-12 SAI 單一權威、PROJECT_STATE、Owner Gate。
- 2026-12-12 08:29Z（協調者轉述）：不要改任何 LAVA-Cowork repo，只在擁有者私人 SpadesZ repo 工作；搬移後刪掉 LAVA-Cowork/rootmedicals 的工作分支（「刪掉」）。
- 2026-12-12 09:09Z～09:12Z（協調者轉述）：新家是 SpadesZ/rootmedicals-a；擁有者說「先維持公開反正沒有敏感資料」、舊版「沒在跑，照樣推」。

## 13. 禁止行為

| ID | 禁止 | 依據 | 狀態 |
|---|---|---|---|
| PB-01 | 系統自己做臨床決定：輸出只是提示，處置由醫師決定並自己記錄採用或不採用；不寫回 HIS、不開醫囑 | llmxx-server 寫入端點只有 intake 與 feedback；`llmxx-server/tests/test_r3_doctor_ui.py` 回饋測試 | proposed（程式現況符合） |
| PB-02 | 寫死「某診斷就給某治療」的建議 | `llmxx-server/tests/test_r3_doctor_ui.py::test_no_hardcoded_treatment_advice_for_a_diagnosis` | activated executable |
| PB-03 | 讓模型自評決定燈號、分數或證據等級 | INV-M3、M4-2 | activated executable |
| PB-04 | 顯示沒經過驗證器的替代方案 | REPORT 第 5 節第 29 項；`unverified_alternatives_withheld` | activated executable |
| PB-05 | repo、測試、稽核、log、截圖放真實病人資料或金鑰 | INV-M8、G2 規則 | activated（整庫掃描 proposed） |
| PB-06 | 服務對外綁 0.0.0.0，或沒有金鑰也能用 | M0-1、M0-4、M5-5、G8 | activated executable |
| PB-07 | 把 Track 1 合成基準或假 LLM 的數字說成臨床效果 | README、REPORT 第 7 節 | activated（文件規則） |
| PB-08 | 觀察到失敗後降低驗收條件，或悄悄改規格來配合實作 | 擁有者治理規則第 7 節 | activated |
| PB-09 | 合併、推 main、開 PR；修改 LAVA-Cowork 的 repo | OD-05、G1、2026-12-12 08:29Z 決定 | activated |
| PB-10 | 給一般使用者看 stack trace、內部代碼或 raw JSON | U4；`tests/test_r3_shared_ui_kit.py::test_500_handler_does_not_return_the_exception_text` | activated executable |
| PB-11 | 正式 runtime 掃描、登入或依賴 DynaMed，或複製其內容、圖片、表格、版型 | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md`「唯一完成定義」（2026-07 的使用者要求，轉述） | proposed（待擁有者確認，見 OC-05） |

## 14. 規格版本與啟用程序

1. 只有擁有者能核准與啟用 SAI 版本。agent 只能提出修訂。
2. 每個實質修訂要寫：前一版、改了什麼、理由與證據、受影響的需求與介面、相容與遷移、受影響的測試與條件、擁有者核准與啟用狀態。
3. 版本號：`v<主>.<次>.<修>-proposed`；核准後去掉 `-proposed`，在第 0 節加一列，舊列不刪。
4. 不刪既有章節，只增修；被取代的內容標「已取代（版本）」保留。
5. 不得在觀察到失敗後降低條件；歷史版本與負面證據保留在 PROJECT_STATE.md 第 9、11 項。
6. 改進提案不會自動改 SAI；影響醫療安全、證據規則、安全邊界、範圍或發布條件的改變，必須走本程序。
7. 每次實質工作、審查、整合或擁有者決定後，更新 `PROJECT_STATE.md`。

---

## 15. 需求對照表

狀態：activated＝現行條件且有測試或 CI；proposed＝本候選版新寫或待核准；deferred＝延後。達成情形以審查紀錄為準（PROJECT_STATE.md 第 7 項）。

| 需求 ID | 內容（簡述） | SAI 節 | 狀態 | 證據 |
|---|---|---|---|---|
| G1 | 只在工作分支、不合併 | 11、13 PB-09 | activated | 流程規則；PROJECT_STATE 第 13 項 |
| G2 | 每個修正有先紅後綠回歸測試 | 9 | activated | commit 訊息；PHASE_RESULTS |
| G3 | 原有測試不能少、不能 skip | 9 | activated | CI run（PROJECT_STATE 第 7 項） |
| G4 | 有 GitHub Actions CI 且綠燈 | 11 | activated | `.github/workflows/ci.yml` |
| G5 | 累積重審 | 8 | activated | PHASE_RESULTS |
| M0-1 | 端點驗證身分、fail closed | 7 | activated | `ebm-rag/tests/test_service_auth.py`、`llmxx-server/tests/test_api_auth_integration.py` |
| M0-2 | 上傳路徑安全 | 7 | activated | `ebm-rag/tests/test_upload_safety.py` |
| M0-3 | 金鑰讀取錯誤 | 7 | activated | `llmxx-server/tests/test_settings_key_resolution.py` |
| M0-4 | VM compose 綁 127.0.0.1 | 7、13 PB-06 | activated | `tests/test_deployment_hardening.py` |
| M4-1 | 移植 rootmedicals-a 修正 | 2 | activated（部分達成，REPORT 第 3 節更正） | `ebm-rag/tests/test_citation_ref_indirection.py`、`tests/test_client_delivery.py` |
| M4-2 | 燈號只看被引用證據 | 6 INV-M2、INV-M3 | activated | `ebm-rag/tests/test_cited_evidence_gate.py` |
| M4-3 | 無來源意見拒絕；claim_verify 在正式流程 | 6 INV-M2、INV-M6 | activated | `ebm-rag/tests/test_m5_claim_scope.py` |
| M4-4 | 每次查詢稽核、無病人識別資料 | 6 INV-M7 | activated | `ebm-rag/tests/test_query_audit.py`、`llmxx-server/tests/test_intake_audit.py` |
| M4-5 | Track 1 E 組評估 | 9 | activated（experimental 數字） | `ebm-rag/tests/test_track1_eval.py` |
| M4-6 | llmebm 查詢端點驗證身分 | 7 | activated | `llmebm/tests/test_endpoint_auth.py` |
| M4-7 | G1～G5 累積 | 9 | activated | CI |
| G6 | 審查 C／H／M 都要修 | 10 | activated | reviews r1、r2 |
| G7 | 在凍結版本先紅 | 9 | activated | commit 訊息（凍結點 68bdbcd、bb1af00、fe5cf78） |
| G8 | 每個部署入口安全 | 7 | activated | `tests/test_m5_deploy_bindings.py` |
| G9 | 文件與程式一致 | 16、17 | activated | 本 SAI 第 17 節列出的衝突 |
| G10 | CI 跑新測試＋依賴漏洞掃描 | 11 | activated | ci.yml `dependency-audit` |
| G11 | 範圍外項目 | 2 | deferred | REPORT 第 7 節 |
| M5-1 | demo 旗標不改變驗證強度 | 6 INV-M5 | activated | `ebm-rag/tests/test_m5_demo_mode_gate.py` |
| M5-2 | 摘要也驗證 | 6 INV-M2 | activated | `ebm-rag/tests/test_m5_claim_scope.py` |
| M5-3 | 每條主張有自己的高等級證據 | 6 INV-M2 | activated | `ebm-rag/tests/test_r3_claim_high_grade_support.py` |
| M5-4 | 正式 evidence_backed 可為 true；demo fixture 只在 dev | 6 INV-M5 | activated | `llmxx-server/tests/test_m5_production_evidence_backed.py` |
| M5-5 | 啟動腳本與 compose 只綁 127.0.0.1；Qdrant key | 7 | activated | `tests/test_m5_deploy_bindings.py`、`tests/test_r2_qdrant_compose_key_guard.py` |
| M5-6 | 具名 client key；HttpOnly cookie | 7 | activated | `ebm-rag/tests/test_m5_client_keys.py`、`llmebm/tests/test_m5_llmebm_client_keys.py`、`llmxx-server/tests/test_m5_intake_client_identity.py` |
| M5-7 | 拒答以結構化欄位為主 | 6 INV-M6 | activated | `ebm-rag/tests/test_m5_refusal_detection.py` |
| M5-8 | 稽核完整、雜湊鏈、fail closed | 6 INV-M7 | activated | `ebm-rag/tests/test_m5_query_audit_integrity.py`、`llmxx-server/tests/test_m5_intake_audit_integrity.py` |
| M5-9 | retrieval_logs 不存原文 | 5、7 | activated | `ebm-rag/tests/test_m5_retrieval_log_privacy.py`、`llmxx-server/tests/test_m5_session_retention.py` |
| M5-10 | health、topic token、body limit 等 | 7 | activated | `ebm-rag/tests/test_m5_small_hardening.py`、`llmebm/tests/test_m5_llmebm_small_hardening.py`、`llmxx-server/tests/test_m5_health_and_body_limit.py` |
| U1 | 主要任務清單 | 9 | activated | `docs/commercial-grade/UX_TASKS.md` |
| U2 | 同類產品研究 | 9 | activated | `docs/commercial-grade/UX_BENCHMARK.md` |
| U3 | 真 app 操作截圖 | 9 | activated | UX_TASKS 截圖清單（截圖在 repo 外） |
| U4 | 清楚文字、不顯示內部代碼 | 9、13 PB-10 | activated | `tests/test_r3_shared_ui_kit.py`、e2e |
| U5 | loading／empty／error 狀態 | 9、6 INV-M9 | activated | e2e `test_11`、`llmebm/tests/test_r3_medpilot_warning_noise.py` |
| U6 | 風險步驟確認或可復原 | 9 | activated | e2e、`tests/test_r3_shared_ui_kit.py::test_no_native_browser_dialogs` |
| U7 | 不需終端機完成主要任務 | 9 | activated | UX_TASKS；上傳五階段未在 e2e 跑完（PROJECT_STATE 第 6 項） |
| F1 | 端對端可用 | 9 | activated | `tests/e2e/test_browser_e2e.py` |
| F2 | 瀏覽器 e2e 且 CI 跑 | 9 | activated | CI job「browser e2e (Chrome, py3.12)」 |
| F3 | 前後端表單驗證 | 9 | activated | e2e test_03、test_06、test_07、test_19；`llmxx-server/tests/test_r3_doctor_ui.py`（事實更正：c5a9670 的 Medpilot 空問題沒有文字訊息，審查 r3a L1；Fix 4 加上，test_19） |
| F4 | 1280／390 響應式 | 9 | activated | e2e test_08、test_09、test_17（事實更正：c5a9670 的管理端查詢結果在 390 寬是 481 px，e2e 沒有在查詢後量，審查 r3a M5；Fix 4 修正，test_17 在查詢後量） |
| F5 | 基本無障礙、axe 無 critical／serious | 9 | activated | e2e test_08、test_09（axe-core 4.14.1） |
| F6 | 無 console error | 9 | activated | e2e（Chrome CDP 收集） |
| F7 | 前端安全（XSS、CSP、token） | 7 | activated | e2e test_10、`tests/test_r3_shared_ui_kit.py` |
| F8 | 視覺一致 | 9 | activated | `tests/test_r3_shared_ui_kit.py`；燈號語意見 OC-03（Fix 4 已統一 gray） |
| 審查 F1～F12（audit） | 見 audit-work/rootmedicals.md | 6、7 | activated（F12 confused deputy：deferred） | REPORT 第 3 節表格；審查 r2 第 3 節 |
| 審查 N1～N8（r1） | 模型輸出當流程狀態等 | 6 INV-M4 | activated | REPORT 第 3 節 Fix-2 表格 |
| NEW-1 | 原文 Hx 閘門 | 6 INV-M1 | activated | 見 INV-M1 |
| NEW-2 | 支持而非引用 | 6 INV-M2 | activated | 見 INV-M2 |
| NEW-3 | Pillow／filelock 漏洞 | 11 | activated | `tests/test_r3_dependency_floor.py` |
| NEW-4 | 模型 warning 文字 | 6 INV-M4 | activated | `tests/test_r3_high_grade_support.py` |
| NEW-5 | PS 腳本讀 health | 7 | activated | `tests/test_r3_launcher_health.py`（Windows 未實跑） |
| NEW-6 | 稽核原因代碼 | 6 INV-M7 | activated | `ebm-rag/tests/test_r3_audit_reason_codes.py` |
| NEW-7 | Qdrant placeholder key | 7 | activated | `tests/test_r2_qdrant_compose_key_guard.py::test_qdrant_refuses_placeholder_or_short_key` |
| INV-M8（整庫掃描） | 合成資料掃描測試 | 6 | proposed | 尚無 |
| INV-M9 | 灰燈＝無法判讀 | 6 | proposed | `llmxx-server/tests/test_r3_doctor_ui.py` |
| PB-01、PB-11 | 不做臨床決定；不依賴 DynaMed | 13 | proposed | 第 13 節 |
| 7 節三項補充 | record_hash 匯出、跨行程撤銷、整庫掃描 | 7 | proposed | — |
| 第 11 節發布閘門 | 整理既有規則 | 11 | proposed | — |
| UX_BENCHMARK 做法 1～20 | 採用計畫 | 9 | proposed（不是條件） | UX_BENCHMARK 第 3 節 |
| Master Checklist「唯一完成定義」 | llmebm 完成定義 | 13 PB-11、17 OC-05 | proposed（待擁有者） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` |

統計：activated 54 列、proposed 7 列、deferred 1 列（G11；另審查 F12 的 confused deputy 在「審查 F1～F12」列內標 deferred）。

## 16. 文件權威表

預設規則：沒有列在這裡的文件（各模組 README、`env-profiles/README.md`、`ebm-rag/docs/`、`legacy/`、client 的 HANDOFF）一律是 **supporting**；與 SAI 衝突時以 SAI（啟用後）或 ACCEPTANCE_CRITERIA（啟用前）為準，並回報衝突。

| 文件 | 權威 | 理由 |
|---|---|---|
| `docs/SAI.md` | normative（候選，未啟用） | 本文件 |
| `PROJECT_STATE.md` | normative（現況唯一入口） | 擁有者規則第 4 節 |
| `docs/commercial-grade/ACCEPTANCE_CRITERIA.md` | normative | 驗收條件唯一來源（Round 1～3） |
| `docs/commercial-grade/HANDOFF.md` | supporting | 怎麼跑測試、環境變數；四個 repo 共用的舊內容 |
| `docs/commercial-grade/REPORT.md` | historical | 2026-12-11 起的工作報告；第 5 節的待決事項仍有效，由 PROJECT_STATE 第 8 項引用 |
| `docs/commercial-grade/PHASE_RESULTS.md` | historical | Phase 0～4 自審紀錄，Round 2 以後的歷程在 PROJECT_STATE 第 7 項 |
| `docs/commercial-grade/AUDIT_PROMPT.md` | supporting | 外部 audit 用的提示；沒有 Round 3 前端內容 |
| `docs/commercial-grade/UX_TASKS.md` | supporting | U1、U3 的證據；檔案由 fix agent 擁有，本次未加權威註記 |
| `docs/commercial-grade/UX_BENCHMARK.md` | supporting | U2 的證據；同上，本次未加註記 |
| `README.md` | supporting | 專案介紹與快速開始；部分說法過時（OC-04） |
| `HANDOFF_NOTES.md` | historical | 舊的一鍵 demo 交接 |
| `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` | supporting（衝突待決） | 自稱唯一完成定義（OC-05） |
| `doc/LLMEBM_OPERATIONS_RUNBOOK.md` | supporting | SQLite 備份還原步驟，仍有測試 `llmebm/tests/test_sqlite_backup.py` |
| `doc/` 其他 13 份（LLMXX_*、LLMEBM_* 驗收與交接、RAG_LLM_RELATION、ROOTMEDICALS_A_DELIVERABLE_HANDOFF、procedure） | historical | 2026-06～07 的交付與驗收紀錄，早於 Phase 0 的安全修正 |

## 17. 未解衝突（Open conflicts，不在這裡選邊）

| ID | 衝突 | 涉及 | 誰決定 |
|---|---|---|---|
| OC-01 | ~~程式碼的家~~：**已解決**（2026-12-12 09:12Z），擁有者選 SpadesZ/rootmedicals-a 並同意維持公開 | HANDOFF、REPORT、AUDIT_PROMPT、README | 擁有者（已決定） |
| OC-02 | 〔Fix 4 已更正 UX_TASKS：浮窗在本 repo，T9 是浮窗任務〕`UX_TASKS.md` 說桌面浮窗（thin-capture client）在另一個 repo，但它就在本 repo `llmxx-client/apps/thin-capture-client`；Round 3 的 UI 範圍包含「client 交付流程」 | UX_TASKS、ACCEPTANCE_CRITERIA Round 3 | 擁有者／下一位審查者 |
| OC-03 | 燈號值 `gray` 的意思不一致：網頁（`rm_ui.js`）是「無法判讀」，桌面浮窗（`doctor_alert_widget.py`）是「處理中」，浮窗的 `red` 才是「無法判讀」；REPORT 第 5 節第 11 項也寫客戶端灰燈是「處理中」。〔事實更正：Fix 4（0bf1cd6）起浮窗 gray 也是「無法判讀」，處理中改用另一個狀態 pending；REPORT 第 11 項已註記。擁有者仍可推翻〕 | INV-M9、F8 | 擁有者 |
| OC-04 | README 寫「不記錄敏感患者隱私資料 (PHI)」，但 llmxx-server session 會保存 dx／tx／hx 72 小時（REPORT 第 5 節第 21 項） | README、第 5 節 | 下一個修文件的 agent（G9） |
| OC-05 | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 自稱 llmebm 的「唯一完成定義」（2026-07-15 使用者指定），和 commercial-grade 的驗收條件是兩套；本 SAI 沒有把它的 P0～P8 收進來 | Master Checklist、ACCEPTANCE_CRITERIA | 擁有者 |
| OC-06 | agent 規則說 Fix-3 收尾「進行中」，fix agent 報告說已完成（HEAD 2d28e9c、CI 綠）；以報告與 CI 為準記錄，但沒有獨立審查 | PROJECT_STATE 第 4 項 | 協調者 |
