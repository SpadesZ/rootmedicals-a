# Rootmedicals PROJECT_STATE（現況唯一入口）

> 本 repo 唯一的動態現況文件（擁有者治理規則第 4 節）。每次實質實作、研究、審查、整合或擁有者決定之後都要更新。
> 標記：**[verified]** 寫這一版的 agent 這次親自檢查過（附指令或證據）；**[reported]** 開發者、審查者或 agent 報告說的（附來源）；**[assumed]** 假設；**[proposed]** 提案；**[unknown]** 不知道。
> 沒有證據就不寫 PASS。測試數以 CI 紀錄為準，這裡只放 run id 與指令，不手抄細數。
> 「repo 外」的路徑在協調用的雲端資料夾 `/mnt/project-files/`，新 agent 不一定讀得到；有約束力的內容（擁有者原話、驗收條件、發現清單）都已帶進 repo（本文件第 8 項、`docs/SAI.md` 第 15 節）。

## 1. 現行 SAI 版本、啟用狀態、規格 SHA

- SAI 候選：`docs/SAI.md` **v0.1.2-proposed**（Fix 5，2026-12-12；取代 v0.1.1-proposed 與 v0.1.0-proposed；修訂 A-01～A-09 記在 SAI 第 18 節，A-07～A-09 是這一版新加的），狀態 **PROPOSED，尚未啟用，等 Owner Gate**；啟用前還要先向擁有者報告定位（OD-15 (b)，第 8 項 P12）。[verified：`docs/SAI.md` 第 0 節與第 18 節，Fix 5 agent，2026-12-12]
- 現行啟用的 SAI：**無**。擁有者核准前，有約束力的是 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Round 1～3）、擁有者決定（本文件第 8 項）與 G6（審查發現就是要求）。[verified：讀檔]
- 規格 SHA（每個版本的最後文字，固定 SHA，不用會變的指令）：
  - v0.1.0-proposed：`fc888ba673458ddf4ed9187eff6753f5da617d16`。
  - v0.1.1-proposed：`9e1ed21fdcd2d54d6ea5b20644fa1b9bc29cc622`（A-01～A-06 在 0750bae，9e1ed21 加了第 14 節「對齊有效 SAI」段落，Fix 5 補記為 A-07；SAI 稽核 r2 M-1 指出前一版寫「在 0750bae」已過期）。
  - v0.1.2-proposed：`62eb1f75698794d61d54093850664b4b693593fd`（Fix 5 的文件 commit；由之後這個只改本文件的 commit 補上）。
  - 還沒有被啟用的版本。SAI 第 14 節第 8 點：擁有者啟用時把那一刻的 40 字元完整 SHA 寫進 SAI 第 0 節。要自己查時注意：`git log -1 --format=%H -- docs/SAI.md` 需要完整歷史，淺層 clone（`--depth`）會得到錯的答案，先 `git fetch --unshallow`。[verified：`git log --format=%H -- docs/SAI.md`，完整 clone]

## 2. 目前階段、里程碑、分支、實作 SHA

- 階段：**Round 3**（前端與 UX 驗收，U1～U7、F1～F8）。review a（60/100）→ Fix 4 → SAI 稽核 r1（68/100）→ SAI fix r1 → **Round 3 review b（60/100）與 SAI 稽核 r2（80/100）→ Fix 5（本次，已修完並推上）**。**下一步：Round 3 review c 與 SAI 稽核 r3**（第 5 項）。[verified：第 7 項的 CI run 與 `git log`]
- 分支：`claude/commercial-grade-20261211`（SpadesZ/rootmedicals-a）。
  - **HEAD 記錄規則**（Fix 5 起，SAI 稽核 r2 M-1）：這裡寫「最後一個改程式或 SAI 的 commit」與它的 CI run；之後若還有只改 `PROJECT_STATE.md`／`REPORT.md`／`HANDOFF.md` 的 commit，逐一列在下面，不寫「只多一個」。改 SAI 的 commit 要在同一個 commit 更新本文件第 1、2、7、14 項；它自己的 SHA 與 CI 由下一個只改本文件的 commit 補上。
  - **最後一個改程式或 SAI 的 commit：2a6d9d5**（Fix 5，e2e test_05 的等待改看路徑），CI run **48983927312** success：desktop widget、browser e2e（Chrome）、四組單元測試 × py3.11／3.12 全部 success；pip-audit `llmebm/requirements-scan.txt` 照舊 failure（只報告，D3、P7）。[verified：`gh api .../actions/runs/48983927312/jobs`]
  - 最後一個改 SAI 的 commit：**62eb1f7**（SAI v0.1.2-proposed），CI run 48983048562 failure：只有 browser e2e test_05 失敗（主題頁載入後自己加上 `#slot=...`，測試比對整個網址，時間差造成；同樣的程式在 41d5084 的 run 48982531342 是 success），2a6d9d5 修測試（斷言沒改）。
  - 之後只改文件的 commit：只有補這些紀錄的 PROJECT_STATE／REPORT commit（Fix 5 最後一個 commit，是分支 HEAD）；它的 CI 看分支最新的 run。
  - Fix 5 的 commit（`git log 9e1ed21..HEAD`）：33e8f1b（H-2、L-1）、5c0ffca（C-1）、197f5b8（H-1）、7caa6b2（M-2）、c291d6b（L-2、SAI r2 L-4 測試）、41d5084（CI 修測試）與文件 commit。[verified：`git log`]
  - Round 3 review b 與 SAI 稽核 r2 審的都是 **9e1ed21**（CI run 48976875096 success）。[reported：兩份審查報告的表頭；CI verified：`gh api .../actions/runs`]
  - 更早：SAI fix r1 最後的程式與文件 commit c233e0b（CI run 48972148212 success），之後 d66cb58（只改本文件，run 48972749705 success）與 9e1ed21（改 SAI 第 14 節與本文件第 13 項，run 48976875096 success；前一版說 c233e0b 之後「只多一個更新本文件的 commit」是錯的，SAI 稽核 r2 M-1）；Fix 4 的最後 HEAD fe19b18（run 48965391646 success）；review a 審 c5a9670（run 48957740031 success）；SAI 稽核 r1 審 0bf1cd6（run 48963131633 success）。[verified：`gh api "repos/SpadesZ/rootmedicals-a/actions/runs?branch=claude/commercial-grade-20261211"`；更早的 reported]
- 程式碼的家：**SpadesZ/rootmedicals-a**（擁有者私人帳號下，**公開** repo），見 OD-14（第 8 項，有原話）。[verified：`git remote -v`；擁有者原話照錄自 repo 外 `OWNER_DECISIONS.md`]
- 搬移方式：在 rootmedicals-a 的 main (408b4fe) 上做一個同步 commit，讓樹等於舊 repo 的 main aa28f18（保留本 repo 的 docs/assets），再依序套用全部 59 個 commit（到 SAI commit）。套用後的樹和舊工作分支完全相同（docs/assets 除外）。舊 SHA 對照看第 13 項。[reported：搬移時的 `git ls-tree` 比對，協調者與 SAI agent 2026-12-12]
- 舊家 LAVA-Cowork/rootmedicals：OD-13 之後不准再改；它的工作分支由**擁有者自己在 GitHub 上刪**（這台機器不能刪 GitHub 分支），**agent 不得對任何 LAVA-Cowork repo 做任何寫入**。[reported：OWNER_DECISIONS「Not decided」段]
- 比較基準：原始 `main` @ ca4cefa（＝舊 aa28f18）；凍結點 ef554b4（Round 2）、7744e10（Fix-2）、ba2120f（Fix-3 起點）。[reported：第 13 項對照表]

## 3. 已完成的工作與已驗證的交付

| 範圍 | 內容 | 證據 | 標記 |
|---|---|---|---|
| Phase 0（M0-1～M0-4） | 端點 fail closed、上傳路徑、金鑰讀取、VM 綁 127.0.0.1 | `PHASE_RESULTS.md`；CI run 48742754353（舊家） | [reported] |
| Phase 4（M4-1～M4-7） | rootmedicals-a 修正移植、燈號看被引用證據、claim_verify 進正式流程、稽核、Track 1 E 組、llmebm 端點驗證 | `PHASE_RESULTS.md`；REPORT 第 3 節（含審查後的更正：M4-3 當時未達成，M4-1、M4-4 部分） | [reported] |
| Round 2（M5、G6～G11） | demo 閘門、摘要驗證、每主張高等級證據、具名 key、雜湊鏈稽核、retrieval_logs 隱私 | REPORT 第 3 節 Round 2 表；審查 r2 第 2 節 | [reported] |
| Round 2 Fix-2（N1～N8） | 模型輸出白名單、llmxx 獨立檢查、Medpilot 等級取檢索 metadata | REPORT 第 3 節 Fix-2 表 | [reported] |
| Round 3 Fix-3（NEW-1～NEW-7、UX、e2e） | 原文 Hx 閘門、支持而非引用、Python 3.12、稽核原因碼、共用 UI kit、CSP、醫師結果頁、Medpilot／首頁／管理 UX、瀏覽器 e2e 必要 CI job、每服務 cookie | REPORT 第 3 節 Fix-3 段；`fix3-rootmedicals-report.md`（repo 外）；Round 3 review a 已審（第 7 項） | [reported] |
| Round 3 review a（全新獨立審查者） | 審 c5a9670，**60/100**，Critical 1、High 1、Medium 6、Low 9（原始分 63，因有 Critical 封頂 60）。發現 ID 與狀態見下一列與 SAI 第 15 節 r3a 各列 | repo 外 `/mnt/project-files/root-phases/reviews/rootmedicals-r3a.md` | [reported：審查報告第 1 行與第 1 節] |
| Round 3 Fix 4（修 r3a） | 已修：C1 共用禁忌規則（否定只到子句、中文與縮寫、不確定語氣算有）d3a7462；H1 病例只屬於送出它的 client 3088086、301fbca；M1 缺 ICD 說要補什麼 301fbca；M2 桌面浮窗回饋、可點來源、只有橘燈置頂、gray＝無法判讀 0bf1cd6；M3 科別樹讀主題索引、拿掉 buyer demo 橫幅 d55ba31；M4 上傳頁中文 df12fb3（**部分**：/admin 表單仍英文，D13）；M5 管理端查詢結果白話、390 不撐破 3449211；M6 假驗證器可說不支持 7a196cd；L1～L3 Medpilot 鍵盤與訊息、不用 innerHTML 4579da3；L4 稽核拒絕重複 key 5b8d3b2；L5 登入錯誤退避 dbbf2c0；L7 e2e viewport 7a196cd；L8 UX_TASKS 291fddf；L9 回饋記錄 client 3088086。**延後**：L6 orjson（沒有修好的版本，P7） | commit d3a7462～fe19b18；每個發現對應的測試函式在 SAI 第 15 節；截圖 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix4/` | [verified：`git log c5a9670..fe19b18`、CI run 48965391646]；未經第二位審查者審（等 review b） |
| SAI 稽核 r1（全新獨立、唯讀） | 審 0bf1cd6，**68/100**，Critical 0、High 3、Medium 9、Low 6 | repo 外 `/mnt/project-files/root-phases/reviews/sai-rootmedicals-r1.md` | [reported：稽核報告「分數」節] |
| SAI fix r1（本次，修 SAI 稽核 r1） | 逐項狀態見下表「SAI 稽核 r1 的發現與狀態」 | commit bd633a3、cc80865、e69fed6、7825776、0750bae、c233e0b 與本文件的 commit；CI run 48971637899、48972148212 | [verified] |
| 四組單元測試與浮窗測試在 c233e0b 全過 | 本機：`tests`、`llmxx-server/tests`、`llmebm/tests`、`ebm-rag/tests` 0 failed（`tests` 1 個 skip：沒有 DISPLAY 時 e2e 模組跳過）；浮窗兩個測試檔在 `ROOTMEDICALS_REQUIRE_QT=1 QT_QPA_PLATFORM=offscreen` 下 0 skipped。瀏覽器 e2e 本次沒有在本機跑，以 CI 的 Chrome job 為準 | 指令見第 13 項；Python 3.12、PySide6 6.12.1，SAI fix agent r1 2026-12-12 | [verified] |
| Track 1 E 組在 c233e0b 重跑 | 數字和 2d28e9c、Round 2 相同（第 9 項） | `python ebm-rag/tools/run_track1_eval.py --out /tmp/rm_track1_saifix.json --min-light-accuracy 1.0` | [verified] |
| Round 3 review b（全新獨立審查者） | 審 9e1ed21，**60/100**（原始 70，因有 Critical 封頂 60），C-1、H-1、H-2、M-1、M-2、L-1～L-4 | repo 外 `/mnt/project-files/root-phases/reviews/rootmedicals-r3b.md` | [reported：審查報告] |
| SAI 稽核 r2（全新獨立、唯讀） | 審 9e1ed21，**80/100**（原始 85，因有 High 封頂 80），H-1、M-1、M-2、L-1～L-7 | repo 外 `/mnt/project-files/root-phases/reviews/sai-rootmedicals-r2.md` | [reported：稽核報告「分數」節] |
| Fix 5（修 review b 與 SAI 稽核 r2） | 逐項狀態見下面兩張表 | commit 33e8f1b～41d5084 與文件 commit；CI 見第 7 項 | [verified]；未經下一位審查者審 |
| SAI 候選與本文件 | v0.1.0-proposed 由 SAI agent 產生（當時在它的本地分支），協調者搬到本 repo 成為 fc888ba；v0.1.1-proposed 是 0750bae | `git log -- docs/SAI.md` | [verified] |

**SAI 稽核 r1 的發現與狀態**（SAI fix agent r1；檔案行號是修完後的位置）：

| 發現 | 狀態 | 改了什麼 | 證據 |
|---|---|---|---|
| H-1 PROJECT_STATE 落後 | fixed | 本文件第 2、3、4、5、6、7、10、11、14 項（r3a 審查者、HEAD、分數、C/H/M/L、報告位置、每個發現的狀態、未修項、下一步、寫入權）；SAI 第 15 節有 r3a 各列 | 本 commit |
| H-2 INV-M1 寫得不夠、Fix 4 規則沒進 SAI | fixed（SAI 文字 proposed） | SAI 修訂 A-01（INV-M1 (a)～(f)，附 file::test）、A-02（第 7 節 AZ-01 病例依 client 隔離）、A-03（共用檔清單加 `contraindication_rules.py`）；新測試 `ebm-rag/tests/test_sai_r1_contraindication_invariant.py` | 7825776、0750bae；紅燈證據見第 7 項 |
| H-3 桌面浮窗驗收比後端寬鬆 | fixed（Windows 實機的部分 pending，見 D18） | 浮窗 v0.9（純文字標籤、縮放後不超出螢幕、鍵盤可開詳情、每個控制項有名字）；驗收項 W1～W7 與測試 `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py`；CI 新的必要 job「desktop widget (PySide6 offscreen, py3.12)」有 skip 就失敗；UX_TASKS T9；SAI 第 9、11 節（A-04） | cc80865、e69fed6；CI run 48971637899、48972148212 |
| M-1 新家寫成已決定與未決定 | fixed | SAI 開頭（Fix 4 已改）；本文件 B1、P1 標已解決並指 OD-14 | 本 commit |
| M-2 SHA 與 CI 指向舊家 | fixed | 第 2、7、14 項改用新家 SHA 與 run id；舊家只在第 13 項對照表與歷史列 | 本 commit |
| M-3 灰燈語意 | fixed（記錄依據；擁有者仍可改） | SAI OC-03 關閉：依據是已啟用的 F8（同一件事全站同一種說法）與 G6（r3a M2 是要求）；INV-M9 改引用有測試的函式；P6 改成「擁有者可推翻」 | 0750bae |
| M-4 只有 ebm-rag 有完整路由清單測試 | fixed | `llmxx-server/tests/test_sai_r1_route_inventory.py::RouteInventoryTests`、`llmebm/tests/test_sai_r1_route_inventory.py` | bd633a3 |
| M-5 PB-01 的測試不測它 | fixed（PB-01 仍 proposed，等 Owner Gate） | `llmxx-server/tests/test_sai_r1_route_inventory.py::NoClinicalDecisionWritePathTests` | bd633a3、0750bae |
| M-6 Master Checklist 註記先選了一邊 | fixed | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md:1` 改成關係待擁有者決定、兩者都不得放寬；SAI 第 15 節列 P0～P8 | c233e0b |
| M-7 刪 LAVA 分支沒寫誰做 | fixed | 第 2、5、8 項與 SAI 第 12 節、PB-09：擁有者在 GitHub 刪，agent 不得寫入 LAVA-Cowork | 本 commit、0750bae |
| M-8 README 病歷說法 | fixed | `README.md:40` 寫實際保存範圍與期限 | c233e0b |
| M-9 r3a 沒進待辦與否決做法 | fixed | 第 11 項 RJ-11；B-16 重新評估；B-19 新增 | 本 commit |
| L-1 統計數字錯 | fixed | SAI 第 15 節統計改成可重算的指令與數字 | 0750bae |
| L-2 ICD 主檔懸空引用 | fixed | 第 8 項 P10 | 本 commit |
| L-3 規格 SHA 是指令 | fixed | SAI 第 14 節第 8 點；本文件第 1 項 | 0750bae |
| L-4 SAI 用舊家 SHA | fixed | SAI 第 3 節寫 cb22dba（＝舊 2d28e9c） | 0750bae |
| L-5 擁有者決定只有摘要 | fixed | 第 8 項照抄 OD-01～OD-14 表（編號、日期、原話） | 本 commit |
| L-6 沒有 8 類定義、沒有 Implemented and verified | fixed | 第 10 項開頭列 8 類定義；B-09、B-18 狀態更新（仍沒有一項 Implemented and verified，因為 review b 還沒審） | 本 commit |

**Round 3 review b 的發現與狀態**（Fix 5 agent；行號是修完後的位置）：

| 發現 | 狀態 | 改了什麼（file:line） | 測試 | commit |
|---|---|---|---|---|
| C-1 禁忌閘門讀截短的 S／O／A／P | fixed | `llmxx-server/server_app/core/clinical_mapper.py` v0.3（FIELD_LIMITS、用全文掃禁忌、記 `truncated_fields`）；`clinical_safety.py` 讀 `_gate_text`；`rag_client.py` v0.4（`clinician_source` 帶全文、`request_for_storage` 只存雜湊）；`response_builder.py` v0.7（截短不給綠燈、reason `clinical_text_truncated`）；ebm-rag `gate_context.py`、`core5_api/router.py`、`traffic_light.py`（`clinician_text_truncated`）；醫師頁「已截斷：只顯示前段」；浮窗 v0.10 | `llmxx-server/tests/test_fix5_full_text_gate.py`、`ebm-rag/tests/test_fix5_truncated_clinician_source.py`、`tests/test_fix5_full_text_cross_service.py`、浮窗 `test_w9_*`、e2e test_20 | 5c0ffca |
| H-1 Medpilot 問題沒過病人端閘門 | fixed | `llmebm/main_ebm.py` `_post_medpilot_query` 送 `case_context.medpilot_question`；`llmebm/app/medpilot.py` v1.5 `safety_review`、禁忌警示排第一；`panels_split.js` `strengthLight` 先看 `safety_review` | `llmebm/tests/test_fix5_medpilot_patient_gate.py`、`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py::MedpilotQuestionTests`、e2e test_21 | 197f5b8、41d5084 |
| H-2 出血詞表缺口、字根、外觀相同字母、看不見字元 | fixed（範圍見 D19） | 兩份 `contraindication_rules.py`（`contraindication-rules/1.1`：`HARD_STEMS`、`_fold`、`_LOOKALIKES`）；片語表 `tests/fixtures/hard_gate_bleeding_phrases.tsv`（89 列）與只增不減的基準 `.baseline.sha256`；SAI A-08 提議成 INV-M1 (g) | `tests/test_fix5_hard_gate_phrase_table.py`、`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py`、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py` | 33e8f1b |
| M-1 文件說的範圍比程式大 | fixed | SAI 第 2 節第 3 點、第 5 節、INV-M1 (e) 註記與 (g)～(k)＋「不在範圍」（A-08）；REPORT Fix 4 列與 Fix 5 段；UX_TASKS T1、T4 | — | 文件 commit |
| M-2 重新整理後忘了已記錄的決定 | fixed | `llmxx-server/static/js/app.js` v1.2 `latestFeedback`、`showRecorded`、「改變決定」；`demo_latest.html` `#feedbackButtons`、`#fbChange` | e2e test_22 | 7caa6b2 |
| L-1 巢狀 `labs.active_bleeding` 被忽略 | fixed | `contraindication_rules.find_hard_flag`；`traffic_light.py` 與 `clinical_safety.py` 用它 | `ebm-rag/tests/test_fix5_hard_gate_vocabulary.py::NestedFlagTests`、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py::StructuredFlagTests` | 33e8f1b |
| L-2 LAVA 連不到時 `/api/health` 是 not_ready | 不是 LAVA 造成；補測試釘住範圍 | `main.py:295-300` 只看伺服器端 OCR 套件（easyocr、cv2）；審查環境沒裝 OCR，所以是 not_ready。行為沒改 | `llmxx-server/tests/test_fix5_health_scope.py` | c291d6b |
| L-3 管理端 RAG Operations 頁英文、原始 JSON | backlog（D13、B-14） | 要翻譯整頁並重排 JSON 區塊，不是一兩行的改動 | — | — |
| L-4 72 小時刪除沒測 | 已有測試 | `llmxx-server/tests/test_m5_session_retention.py::SessionRetentionTests::test_expired_sessions_and_events_are_deleted_on_next_intake`（M5-9，在 CI 的 llmxx-server job 跑） | 同左 | — |

**SAI 稽核 r2 的發現與狀態**（Fix 5 agent）：

| 發現 | 狀態 | 改了什麼 | commit |
|---|---|---|---|
| H-1 詞表缺陷沒列在現況；沒有可量測條件 | fixed | 程式見上表 H-2；第 6 項 D19；SAI A-08 提議 INV-M1 (g)「片語表只增不減、每列兩個服務都橘燈」 | 33e8f1b、文件 commit |
| M-1 9e1ed21 沒有修訂紀錄；SHA 與 HEAD 說法過期 | fixed | SAI A-07、版本 v0.1.2-proposed、第 0 節每版固定 SHA；本文件第 1、2、7、14 項；run 48972749705、48976875096 補上 | 文件 commit |
| M-2 OD-15 沒進決定表與待決清單 | fixed | 第 8 項 OD-15（原話照錄）與 P12；SAI 第 12 節（A-09） | 文件 commit |
| L-1 「照上面的接手順序」 | fixed | SAI 第 14 節與本文件第 13 項改成指向第 13 項的接手順序 | 文件 commit |
| L-2 HANDOFF 第 1 行寫 v0.1.0-proposed | fixed | `docs/commercial-grade/HANDOFF.md:1` 不寫版本號，指向 SAI 第 0 節 | 文件 commit |
| L-3 開發繞過的值 | fixed | SAI 第 7 節寫實際值（A-09） | 文件 commit |
| L-4 AZ-01 與 `/api/demo/latest` 不符；主金鑰回饋沒測 | fixed | SAI AZ-01 改寫（A-09）；`test_other_client_cannot_post_feedback` 加主金鑰 | c291d6b、文件 commit |
| L-5 稽核 fail-closed 可被關掉沒寫 | fixed（提議） | SAI INV-M7 註記、第 11 節第 5 點提議正式環境不得設 `ROOTMEDICALS_AUDIT_FAIL_CLOSED=0`（A-09） | 文件 commit |
| L-6 `clinical_safety.py` 註解引用不存在的測試檔 | fixed | 改成 `tests/test_r3_fix4_contraindication_cross_service.py` | 33e8f1b |
| L-7 否決做法的基準 [unknown] | 部分 fixed | 第 11 項 RJ-02、04、07、08、10 補上可重跑的回歸指令（量的是現行做法）；被否決做法當時的數字仍 [unknown]，RJ-06 沒有專門的測試（backlog B-22） | 文件 commit |

## 4. 目前工作、負責 agent、寫入權

- 現在沒有 agent 在改程式。Fix 5 agent 已完成並交回協調者。[verified：本次]
- Round 3 評分：review a 60/100、review b 60/100 已完成（兩次都有 Critical）；review c 還沒開始。舊分數（Round 1、Round 2）在 Round 3 評分規則下作廢，「連續兩位全新審查者各 >90、沒有 Critical／High」從 Round 3 從頭算，目前 0 次。[verified：`ACCEPTANCE_CRITERIA.md` Round 3「評分」、OD-08]
- 寫入權 [reported：各 agent 的規則檔（repo 外 `/mnt/project-files/root-phases/`）]：

| 誰 | 可以改 | 在哪裡 | 狀態 |
|---|---|---|---|
| fix agent（Round 3 Fix-3） | 程式碼、UX 文件 | 舊家 clone `/home/claude/rootmedicals` | 已結束（歷史） |
| SAI agent（v0.1.0） | `docs/SAI.md`、本文件等 | 本地 worktree，由協調者搬到本 repo | 已結束（歷史） |
| Fix 4 agent | 程式碼、測試、UX_TASKS、本文件、REPORT／HANDOFF 的 Rootmedicals 段、SAI 的事實更正 | clone `/home/claude/rm-private` | 已結束 |
| SAI fix agent r1 | 程式碼、測試、CI、`docs/SAI.md`（只加 proposed 修訂，不啟用）、本文件、UX_TASKS、README、Master Checklist 註記 | clone `/home/claude/rm-private` | 已結束 |
| Round 3 review b、SAI 稽核 r2 | 唯讀 | 全新 agent | 已結束（第 7 項） |
| Fix 5 agent（本次） | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-07～A-09，不啟用）、本文件、UX_TASKS、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211` 到 SpadesZ/rootmedicals-a | 已結束，交回協調者 |
| Round 3 review c、SAI 稽核 r3 | 唯讀 | 全新 agent | 下一步，等協調者開 |
| 協調者 | 開 agent、搬 commit、轉擁有者決定 | — | — |
| 擁有者 | SAI 啟用、待決事項、刪 LAVA-Cowork 分支 | GitHub | — |

## 5. 待辦與優先順序（下一個被授權的工作）

1. ~~擁有者決定新家~~：**已決定**，OD-14。[verified：第 8 項原話]
2. ~~搬到新家並確認 CI~~：**已完成**，c5a9670 的 CI run 48957740031 success。[reported：Fix 4 agent]
3. ~~Fix 4~~、~~SAI fix r1~~、~~Round 3 review b、SAI 稽核 r2~~、~~Fix 5~~：已完成（第 3 項）。
4. **下一個被授權的工作：Round 3 review c（全新獨立審查者）審本分支 HEAD，以及 SAI 稽核 r3（全新獨立稽核者）。** 兩者都是唯讀、互相獨立；不得在審查前改規格。Round 3 目前是第 2 輪審查已結束（review a、b），每個 repo 最多 5 輪。[verified：OD-07、OD-08、Round 3 規則]
5. 依審查結果修；低於 90 或有 Critical／High 就修。[verified：OD-08]
6. **SAI 稽核通過後、請擁有者啟用前：先向擁有者報告 SAI 寫的系統定位，讓擁有者確認有沒有偏離原本目標（OD-15 (b)，第 8 項 P12）。** 協調者做，不是 agent 自己做。[verified：第 8 項 OD-15 原話]
7. 擁有者：在 Owner Gate 決定是否啟用 SAI v0.1.2-proposed（含 A-01～A-09、PB-01、PB-11），以及第 8 項待決。[proposed]
8. 擁有者：在 GitHub 上刪 LAVA-Cowork/rootmedicals 的工作分支（OD-13 已同意；OD-15 (a) 說先不管 LAVA 的新分支）。**agent 不做**，這台機器也不能刪。[reported：OWNER_DECISIONS]

## 6. 已知缺陷、未解風險、外部阻礙

| # | 項目 | 標記 |
|---|---|---|
| D1 | `roothinx/` 只是 8 行註解，沒有 `app`；根目錄 `docker-compose.yml` 會建它，啟動指令 `paper_generator:app` 會失敗；`roothinx/Dockerfile` 仍是 python:3.10-slim | [reported：SAI agent 讀檔] |
| D2 | Python 3.12 Docker 映像沒有實際建過（proxy 擋 torch 下載）；llmxx-server 保留 torch 2.6.0+cpu | [reported：fix3 報告第 7 節] |
| D3 | `llmebm/requirements-scan.txt` 的 orjson 3.13.0 有 PYSEC-2026-4403～4406，沒有修好的版本（r3a L6） | [verified：CI run 48972148212 的 pip-audit job failure]；細節 [reported] |
| D4 | 本機 WebKitGTK 只能在頁面載入後收集 JS 錯誤；載入時的錯誤只有 CI 的 Chrome 收得到 | [reported] |
| D5 | 上傳五個階段沒有在 e2e 跑完（沒有 OCR／版面模型），沒有處理中截圖；390 寬的上傳頁文獻清單會截斷檔名與日期 | [reported] |
| D6 | UX 未完成：橘燈替代方案、不採用 2 次點擊、Medpilot 回饋、採用率報表、證據不足時的搜尋範圍、管理端 JSON 欄位、審核用證據表、p50／p95、醫師實測計時 | [reported：`UX_BENCHMARK.md` 第 3、4 節] |
| D7 | ~~gray 在網頁與浮窗意思不同~~：Fix 4（0bf1cd6）統一成「無法判讀」，處理中另用 pending；SAI OC-03 依 F8＋G6 關閉，擁有者仍可推翻（P6） | [verified：CI desktop widget job 跑 `test_r3_fix4_desktop_widget.py` 與 `test_sai_r1_desktop_widget_acceptance.py::...::test_w6_light_is_icon_word_and_colour_and_gray_matches_the_web_page`] |
| D8 | 沒有掃描整個 repo 確認只有合成資料的測試（SAI INV-M8、B-08） | [reported：SAI agent grep] |
| D9 | session 撤銷表只在行程記憶體；雜湊鏈擋不住整份重寫；Windows 稽核鎖只在同一行程；PowerShell LiveSynthetic 模式 ebm-rag 側 fail closed | [reported：REPORT 第 5 節第 22、25、26、27 項] |
| D10 | PowerShell 腳本與 Windows 控制台沒有在 Windows 實跑 | [reported] |
| D11 | Fix 5 的修正還沒有獨立審查者審（等 review c、SAI 稽核 r3）。Fix 4 的修正 review b 審過：C1 的否定範圍修好了，但同一類傷害（閘門被繞過）在 C-1、H-1、H-2 還在，Fix 5 修 | [verified：review b 報告 G6 列 reported] |
| D12 | 2d28e9c 推到 LAVA-Cowork 的時間（CI run 建立於 08:41:28Z）晚於擁有者 08:29Z「不要改 LAVA-Cowork」的指示；fix agent 當時是否已知 [unknown] | [reported：SAI agent 用 gh api、`git log` 查] |
| D13 | Fix 4 留下的：ebm-rag `/admin` 管理頁表單仍是英文（r3a M4 部分）；主題頁「No content」標籤仍是英文；搜尋仍要登入（設計如此）；管理端原始 JSON 欄位仍在；`/demo/latest` 路由名稱沿用，只改行為與文件 | [reported：Fix 4 agent 看截圖] |
| D14 | 桌面浮窗：Qt 視窗測試現在在 CI 的必要 job「desktop widget (PySide6 offscreen, py3.12)」跑，不准 skip（run 48972148212：25 passed、0 skipped）。一般的 llmxx-server job 沒有裝 PySide6，同一批測試在那裡會 skip，這是預期的。**沒有在 Windows 實際開過視窗**（D18） | [verified：CI job log] |
| D15 | 登入退避（r3a L5）的計數只在行程記憶體裡、最多 10,000 個位址；在反向代理後面看到的是代理位址 | [reported：Fix 4 agent 讀 `service_auth.py`] |
| D16 | 升級前已存的 llmxx-server session 沒有 owner_client_id，升級後任何 client 都看不到（fail closed，72 小時後本來就刪） | [reported：Fix 4 agent 讀 `state_db.py`] |
| D17 | 浮窗收合時「不採用」那一列的說明輸入框，在縮放 1.0 時提示文字被截成「說明（選…」；文字可以輸入、版面不重疊，只是提示看不全 | [verified：本次截圖 `w-orange-override-no-reason.png`（repo 外 sai-fix-r1 資料夾）] |
| D18 | 浮窗只能在 Windows 實機確認的項目：HIS 畫面上的位置與遮擋、Ctrl+Alt+G 熱鍵、擷取與 OCR、高 DPI 縮放、工作列行為、NVDA 等螢幕報讀器實際念法、醫師實測計時。這台 Linux 機器跑不了 | [verified：列在 `docs/commercial-grade/UX_TASKS.md` T9] |
| D19 | **禁忌硬閘門的詞表缺陷與剩下的範圍**（SAI 稽核 r2 H-1、審查 r3b H-2）：9e1ed21 以前「柏油便」「tarry stool」「coffee-ground emesis」「腦溢血」「hemoptysis」、西里爾字母開頭的「Мelena」、中間夾軟連字號的「bleed­ing」等都讓抗凝處置得到綠燈與 `evidence_backed=true`。Fix 5（33e8f1b）加字根、去掉看不見的字元、換掉外觀相同的字母，片語表 89 列全部橘燈。**仍然抓不到**：數值型的檢驗值（「Hb drop 13→7」「Plt 12k」「INR 6.5」；thrombocytopenia 只到黃燈的 caution）、詞表與字根以外的錯字與少見縮寫（例如審查者探針的「ble­ing」少了字母）、正確否定的寫法（「無 出血」「無出血傾向？不確定」是綠燈，這是否定規則的設計，要改得走 SAI 修訂）。閘門仍是詞表＋否定範圍，不是臨床斷言解析（B-19、B-20） | [verified：`/tmp/r3b_probe/neg.py` 的探針字串在 Fix 5 後重跑（repo 外）；片語表測試] |
| D20 | Medpilot 命中禁忌時是橘燈「先覆核」加禁忌警示，但答案第一句仍是文獻的建議原文（例如「Apixaban is recommended for stroke prevention…」）；沒有改寫成「這位病人不適用」 | [verified：Fix 5 截圖 `fix5-h1-medpilot-answer-top-390.png`（repo 外）] |
| B1 | ~~外部阻礙：新家 repo 未定~~：**已解決**，OD-14 | [verified：第 8 項原話] |
| B2 | 外部阻礙：G11 範圍外（真供應商、臨床醫師評估、壓力測試、備份還原、SSO／RBAC） | [verified：ACCEPTANCE_CRITERIA G11] |
| B3 | VM 版是否已上線：擁有者 2026-12-11 07:42 被問，OD-14 時說「沒在跑」（指舊版 VM 沒在網路上跑）；正式部署狀態仍未明說 | [reported：OWNER_DECISIONS] |

## 7. 最新測試、CI、審查分數、證據連結

- CI（新家，SpadesZ/rootmedicals-a）[verified：`gh api "repos/SpadesZ/rootmedicals-a/actions/runs?branch=claude/commercial-grade-20261211"` 與 `.../runs/<id>/jobs`，Fix 5 agent]：
  - Fix 5：run **48983927312**（2a6d9d5，最後一個改程式或 SAI 的 commit）success，job 同下；run 48983048562（62eb1f7，SAI 與文件）failure：只有 browser e2e test_05（網址多了主題頁自己加的 `#slot=...`，測試的時間差），2a6d9d5 修；run **48982531342**（41d5084）success：desktop widget、browser e2e（Chrome）、四組單元測試 × py3.11／3.12 全部 success，pip-audit 只有 orjson 那個照舊 failure（D3、P7）；run **48982160651**（c291d6b）**failure**：llmebm py3.11／py3.12 的新測試 `test_fix5_medpilot_patient_gate.py::...::test_question_text_is_sent_as_case_context` import `main_ebm` 需要 jinja2，CI 沒裝（本機有裝所以沒看到）；41d5084 改成用 AST 取出函式，斷言沒改；其他 job 成功（pip-audit orjson 照舊）。run **48981190686**（5c0ffca）success。
  - run **48976875096**（9e1ed21，review b 與 SAI 稽核 r2 審的）success；run **48972749705**（d66cb58）success（SAI 稽核 r2 M-1：前一版沒列這兩個）。
  - run **48972148212**（c233e0b，本次最後一個程式與文件 commit）：整體 success。desktop widget（PySide6 offscreen, py3.12）、browser e2e（Chrome, py3.12）、ebm-rag／llmxx-server／llmebm／repo-deployment 各 py3.11 與 py3.12、5 個 pip-audit 成功；`pip-audit llmebm/requirements-scan.txt` failure（orjson，只報告，D3、P7）。
  - run **48971637899**（e69fed6）：同上，desktop widget job 第一次跑，25 passed、0 skipped。
  - run 48965391646（fe19b18，Fix 4 最後 HEAD）：success。
  - 之前（reported：Fix 4 agent 與審查報告）：48965188037（8a62021）success；48964658297（528625f）browser e2e test_05 偶發一次，8a62021 修測試的等待（斷言沒改）；48963131633（0bf1cd6，SAI 稽核 r1 用的）success；48957740031（c5a9670，r3a 用的）success。舊家的 run 只當歷史：48953597696（2d28e9c）success。
- 本機（Fix 5，41d5084）：四組 0 failed（`tests` 1 個 skip：沒有 DISPLAY 時 e2e 模組跳過）；浮窗兩個測試檔 0 skipped；瀏覽器 e2e 全部在 xvfb＋WebKitGTK 跑過（埠 18400～18499）。測試數不抄，看 CI job log。指令見第 13 項。[verified]
- 先紅後綠的證據（Fix 5，新測試對修正前的程式跑；細節在各 commit 訊息）[verified：本機實跑]：
  - H-2：`tests/test_fix5_hard_gate_phrase_table.py` 在 9e1ed21 的規則檔上 61 failed、3 passed；`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py` 62 failed、2 passed；`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py` 65 failed、4 passed（都是 `'green' != 'orange'` 這類燈號錯誤）。
  - C-1：`llmxx-server/tests/test_fix5_full_text_gate.py` 11 failed、5 passed；`ebm-rag/tests/test_fix5_truncated_clinician_source.py` 3 failed、2 passed；`tests/test_fix5_full_text_cross_service.py` 4 failed、3 passed；浮窗 `test_w9_truncated_chart_text_is_marked_in_the_widget` failed；e2e test_20 `green != orange`。
  - H-1：`llmebm/tests/test_fix5_medpilot_patient_gate.py` 6 failed、2 passed（問題不在 `case_context` 裡、沒有 `safety_review`）；e2e test_21 `assert 'green' == 'orange'`，畫面是「✓可參考 Apixaban is recommended…」。
  - M-2：e2e test_22 failed：「#feedbackStatus never contained '已記錄：不採用（病人狀況不同）'」，重新整理後又問採用／不採用。
  - L-2、SAI r2 L-4：補的是缺少的測試，行為本來就對，沒有紅燈（commit 訊息有寫）。
- 截圖（Fix 5）：repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix5/`，1280 與 390 各一張：截短病歷的橘燈與「已截斷」、重新整理後的「已記錄：不採用（病人狀況不同）· 改變決定」、按「改變決定」後、Medpilot 問有出血病人時的橘燈「先覆核」。axe-core 4.14.1 在這四個狀態、兩種寬度都是 0 個違規，沒有橫向捲動（`fix5-axe-report.json`）。[verified：本次產生並看過]
- 先紅後綠的證據（本次新測試，SAI fix agent r1）[verified：本機實跑]：
  - `llmxx-server/tests/test_sai_r1_route_inventory.py`：在 main.py 暫時加一個公開路由與一個 `POST /api/his/orders` → 6 failed；還原後全過。
  - `llmebm/tests/test_sai_r1_route_inventory.py`：暫時拿掉 `update_system_settings` 的 `_require_hierarchy_admin_token` → 2 failed；還原後全過。
  - `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py`：在修之前的浮窗（bd633a3）上 W1、W2、W3、W4 失敗（共 24 個子項失敗，W5～W7 通過）；修完全過。
  - `ebm-rag/tests/test_sai_r1_contraindication_invariant.py`：暫時把「排除」加進否定觸發詞 → 2 個子項失敗；還原後全過。
- 測試數：看 CI run 的 job log，不抄在這裡。
- 截圖：本次的桌面浮窗截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/sai-fix-r1/`（9 張：綠、黃、橘、鍵盤開詳情、不採用沒填原因、灰＝無法判讀、處理中、錯誤、最大字級展開）；Fix 4 的在 `.../fix4/`；更早的在上一層。重產：`QT_QPA_PLATFORM=offscreen python tests/e2e/capture_widget_screens.py <資料夾>`、`xvfb-run -a python tests/e2e/capture_screens.py <資料夾>`。[verified：本次產生並看過]
- 審查分數（Round 1、Round 2 的分數在 Round 3 規則下作廢，只當歷史）：

| 輪 | 審查者 | HEAD | 分數 | C/H/M/L | 主要發現 | 紀錄 |
|---|---|---|---|---|---|---|
| 獨立 audit（2026-12-11） | 獨立 | 41e7eab（舊家） | 沒有打分；Phase 0 PASS、Phase 4 FAIL | F1 Critical、F2～F5 High、F6～F11 Medium、F12 Low | demo 模式矛盾主張綠燈等 | `root-review/audit-work/rootmedicals.md`（repo 外） |
| Round 2 Review 1 | 全新 | bb1af00（舊家） | 60 | 1/2/1/4 | N1 模型輸出可跳過驗證器 | `root-phases/reviews/rootmedicals-r1.md`（repo 外） |
| Round 2 Review 2 | 全新 | fe5cf78（舊家） | 60 | 1/1/1/4 | NEW-1 LLM 改寫病史藏住出血；NEW-2 引用不等於支持 | `root-phases/reviews/rootmedicals-r2.md`（repo 外） |
| **Round 3 review a** | 全新 | c5a9670 | **60**（原始 63，Critical 封頂） | 1/1/6/9 | C1 禁忌換句話（子句、中文、縮寫）繞過硬閘門→綠燈；H1 別的工作站讀得到病例 | `root-phases/reviews/rootmedicals-r3a.md`（repo 外）；狀態見第 3 項 |
| **Round 3 review b** | 全新 | 9e1ed21 | **60**（原始 70，Critical 封頂） | 1/2/2/4 | C-1 禁忌閘門讀截短的欄位；H-1 Medpilot 問題沒過病人端閘門；H-2 出血詞表缺口 | `root-phases/reviews/rootmedicals-r3b.md`（repo 外）；狀態見第 3 項 |
| Round 3 review c | — | — | 未開始 | — | — | — |

- 治理稽核分數（不算進 OD-08 的產品評分）：

| 輪 | 稽核者 | HEAD | 分數 | C/H/M/L | 主要發現 | 紀錄 |
|---|---|---|---|---|---|---|
| **SAI 稽核 r1** | 全新、唯讀 | 0bf1cd6 | **68** | 0/3/9/6 | H-1 本文件落後；H-2 INV-M1 不足；H-3 浮窗驗收較鬆 | `root-phases/reviews/sai-rootmedicals-r1.md`（repo 外）；狀態見第 3 項 |
| **SAI 稽核 r2** | 全新、唯讀 | 9e1ed21 | **80**（原始 85，High 封頂） | 0/1/2/7 | H-1 詞表缺陷沒列為已知缺陷；M-1 9e1ed21 沒走修訂程序；M-2 OD-15 沒進決定表 | `root-phases/reviews/sai-rootmedicals-r2.md`（repo 外）；狀態見第 3 項 |
| SAI 稽核 r3 | — | — | 未開始 | — | — | — |

所有分數 [reported：審查報告]。

## 8. 擁有者決定（已核准與待決）

已核准。下表照抄 repo 外 `/mnt/project-files/root-phases/sai/OWNER_DECISIONS.md`（OD-01～OD-14 照 2026-12-12 08:30Z 版；OD-15 由 Fix 5 agent 2026-12-12 照抄同一檔案第 22 行）；引號內是擁有者原話，日期是 UTC。[reported：協調者從擁有者訊息整理；SAI fix agent r1 照抄並核對過檔案內容]

| ID | 日期 | 決定 | 擁有者原話 |
|---|---|---|---|
| OD-01 | 2026-12-11 07:52 | 做到商用等級品質；授權與上市之後擁有者提了再說 | 「先不管商不商用 我只是要商用等級 那個之後要商用才說」 |
| OD-02 | 2026-12-11 07:43–07:52 | 定位：類腦分工的 AI 平台，賣可驗證的 AI；Rootmedicals 是醫療旗艦 | 「目前這樣的定位是對的」 |
| OD-03 | 2026-12-11 07:41 | Rootmedicals 放最後 | 「Rootmedicals放最後」 |
| OD-04 | 2026-12-11 07:52 | 分 phase、先訂驗收條件；下一個 phase 連同前面一起再審 | 「要分phase，做完自審一次，這個phase審完通過才接續下一個，下一個做完要連同前面的一起再審一次，驗收條件要訂好」 |
| OD-05 | 2026-12-11 07:52 | 報告與 handoff 放 GitHub；不合併，擁有者先 audit | 「做完要給一份報告與handoff放在GitHub先不合併我來audit一次」 |
| OD-06 | 2026-12-11 07:54 | 雲端工作機可以裝 repo 列出的套件 | 「可以裝」 |
| OD-07 | 2026-12-11 11:37–11:38 | 審查要用全新獨立 agent，不能是做事的那個 | 「如果是用同一個審一定會出現自己同意自己的問題」「開新任務審」 |
| OD-08 | 2026-12-11 12:24 | 打分循環：全新審查者打 100 分制，低於 90 繼續修，超過 90 換另一位全新審查者再審。協調者據此訂的操作規則：完成＝連續兩位不同的全新審查者各 >90 且沒有 Critical／High；每個 repo 最多 5 輪 | 「先這邊修完我再送gpt，子代理審完要打分若分數不夠就繼續修，第一個子代理審完超過90分就換下一個子代理繼續審。以此類推」 |
| OD-09 | 2026-12-11 14:33 | 產品從使用者角度驗收：真畫面、直覺、方便、完整，上網參考類似系統 | 「商品類的你要記得要從使用者的角度來看畫面驗收還要看操作模式是否夠直覺夠符合人類夠方便夠全面，類似的參考你自己上網去看哪些系統可以參考哪些資訊」 |
| OD-10 | 2026-12-11 14:33 | 前端驗收和後端一樣重要 | 「不能只有驗收後端功能 前端一樣重要」 |
| OD-11 | 2026-12-11 16:13–16:14 | （ASR，與本 repo 無關）ASR 改到擁有者私人 repo | 「ASR不要改LAVA cowork的 要改我私人的那個」「你到時候自己同步過去 不要保留」 |
| OD-12 | 2026-12-12 07:54 | SAI 單一權威、一份 PROJECT_STATE、改進待辦、否決做法、接手順序、Owner Gate | 全文在 repo 外 `governance-sai-owner-text.md` |
| OD-13 | 2026-12-12 08:29 | 不改任何 LAVA-Cowork repo，只在擁有者私人 SpadesZ repo 工作；搬完後刪 LAVA-Cowork/rootmedicals 的工作分支（main 不動）。**由擁有者在 GitHub 上刪；agent 不得對任何 LAVA-Cowork repo 寫入** | 「都不要改到LAVA cowork群組的都只改我私人那邊」「刪掉」 |
| OD-14 | 2026-12-12 09:09–09:12 | 新家是 SpadesZ/rootmedicals-a，維持公開；擁有者說沒有敏感資料、舊版沒有在網路上跑 | 「先改私人再搬」「先維持公開反正沒有敏感資料」「沒在跑，照樣推」 |
| OD-15 | 2026-12-12 12:30 | (a) Stop raising the LAVA-Cowork work branches. (b) When the SAI work passes, first report each system's positioning as written in its SAI, so the owner can check for drift from the original goal (OD-02), before asking for activation. (c) After the owner approves activation, every implementing and reviewing subagent aligns to the active SAI and must not drift.（(c) 只在啟用後生效，SAI 第 14 節 A-07） | 「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」 |

待決：

| # | 問題 | 誰在等 | 標記 |
|---|---|---|---|
| P1 | ~~新家~~：**已決定**，OD-14 | — | [verified：上表原話] |
| P2 | 是否啟用 SAI v0.1.2-proposed（含修訂 A-01～A-09），以及 PB-01（只是決策輔助、不寫回 HIS、不開醫囑）、PB-11（DynaMed）是否一起核准 | 所有後續工作 | [verified：未啟用] |
| P3 | 正式部署（VM 版）是否已上線：OD-14 說舊版「沒在跑」，正式部署未明說 | 部署 | [reported] |
| P4 | REPORT 第 5 節第 9～38 項的臨床與營運行為改變，逐項確認（綠燈更嚴、稽核寫不進去就不給結果、Medpilot 低等級證據照顯示並標示等）。**新增（A-01）**：禁忌規則改成「看不懂的否定與不確定語氣都算有」，所以「排除出血」「需排除顱內出血」「bleeding ruled out」這類寫法現在會變橘燈，比以前更常出現橘燈。**新增（A-08，Fix 5）**：病歷欄位超過畫面長度（S、O、P 360 字，A 260 字）被截短時不再給綠燈（至少黃燈「需確認」）；Medpilot 問題描述有禁忌的病人時是橘燈；詞表加字根後，「hemorrhagic」「hematoma」等字串在任何位置出現都算（例如「nonhemorrhagic stroke」也會變橘燈，往安全的方向錯） | 臨床 | [reported：REPORT 第 5 節；A-01 行為 verified：`ebm-rag/tests/test_sai_r1_contraindication_invariant.py::FailTowardOrangeTests`] |
| P5 | llmebm Master Checklist 的「唯一完成定義」和 ACCEPTANCE_CRITERIA 的關係（SAI OC-05）；在那之前兩者都不得放寬 | — | [proposed] |
| P6 | 燈號 gray 的意思：程式已統一成「無法判讀」，處理中另用 pending；依據是 F8 與 G6（r3a M2），SAI OC-03 已關閉。擁有者如果要別的意思可以推翻 | UX | [proposed] |
| P7 | 是否接受 orjson 漏洞暫時無解（只在掃描用需求檔；r3a L6 延後） | — | [proposed] |
| P8 | confused deputy（REPORT 第 5 節第 24 項）：主題閱讀頁要不要登入 | — | [reported] |
| P9 | UX 速度目標 p50／p95 的數值 | UX | [reported：UX_BENCHMARK 第 4 節] |
| P10 | ICD-10 正式主檔的來源與授權（SAI 第 5 節引用這裡）；目前缺 ICD 時醫師頁說要補什麼（r3a M1），但主檔本身沒有定 | 臨床、資料 | [reported：SAI 第 5 節] |
| P11 | 在 GitHub 上刪 LAVA-Cowork/rootmedicals 的工作分支（OD-13 已同意；agent 不做、這台機器不能做） | 擁有者自己 | [reported：OWNER_DECISIONS] |
| P12 | **啟用前**：向擁有者報告每個系統在 SAI 寫的定位，讓擁有者檢查有沒有偏離原本目標（report each system's positioning to the owner so the owner can check for drift (OD-15 b)）。Rootmedicals 的定位在 SAI 第 1 節（OD-02 醫療旗艦、EBM 臨床決策輔助） | 擁有者（協調者報告）；P2 的前置步驟 | [verified：OD-15 原話] |
| P13 | 出血片語表（`tests/fixtures/hard_gate_bleeding_phrases.tsv`）與「不在範圍」的項目（數值檢驗值、正確否定的寫法）要不要由臨床醫師審閱與補充（G11 類，B-12、B-21） | 臨床 | [proposed] |

## 9. 研究結果（含負面結果）

- **Track 1 E 組（合成資料，不是臨床驗證；experimental）**：c233e0b 重跑，16 題：燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167；和 2d28e9c、Round 2 的數字相同，Fix 4 的禁忌規則改動沒有改變這組題目的結果。[verified：`run_track1_eval.py --out /tmp/rm_track1_saifix.json --min-light-accuracy 1.0`，SAI fix agent r1]
- 負面：舊程式碼（Round 2 前）在同一組題目上燈號正確率只有 0.75。[reported：REPORT 第 3 節]
- 負面：Round 1 自評「M4-1～M4-7 全部達成」與「每項先紅後綠」不正確；M4-3 未達成，先紅後綠只對 M0-3 真的證明。[reported：REPORT 第 3 節更正]
- 負面：四次獨立審查都找到 Critical（F1、N1、NEW-1、r3a C1）。前三次的共同根因是「模型輸出被當成可信的控制狀態或安全閘門的輸入」；r3a C1 的根因不同：醫師**原文**本身用換句話、中文或縮寫就能繞過關鍵字＋否定詞的做法（RJ-11）。[reported：審查報告]
- 負面：Round 3 的 Fix 4 之前，桌面浮窗在最大字級會超出螢幕、標籤會把 HIS 帶來的文字當 HTML、幾個按鈕沒有可念的名字、詳情不能用鍵盤打開；這些在 CI 從沒跑過（視窗測試全部 skip）。[verified：第 7 項的先紅後綠證據]
- 剩下的根本限制：被注入的**驗證器**仍可能說「supported」，這是 LLM 驗證本身的限制；確定性閘門不能依賴它。禁忌關鍵字表無論多大都可能漏掉沒收錄的同義詞（B-19）。[reported：審查 r2 第 3 節、r3a C1]

## 10. 改進待辦與未解假說

分類（擁有者治理規則第 5 節的 8 類）：
- **Hypothesis**：還沒有證據的想法。
- **Proposed**：寫成具體提案，還沒評估。
- **Under evaluation**：正在做實驗或審查。
- **Validated**：有證據支持，但還沒核准實作。
- **Rejected**：評估後否決，記錄在第 11 項。
- **Deferred**：先不做，寫明等什麼。
- **Approved for implementation**：擁有者或已啟用的條件要求做。
- **Implemented and verified**：已實作，而且經過獨立審查確認。實作了但還沒經過全新審查者確認的，寫「已實作，待審」，不算這一類。

改進提案不會自動改 SAI；影響醫療安全、證據規則、安全邊界、範圍或發布條件的，要走 SAI 第 14 節修訂。

| ID | 提案 | 分類 | 來源 |
|---|---|---|---|
| B-01 | Docker 與 CI 換 Python 3.12、Pillow>=13 | Under evaluation（已實作、CI 驗證；映像未建） | NEW-3；87f1b55（舊家） |
| B-02 | 定期把稽核鏈最後的 record_hash 匯出到別的系統 | Proposed | REPORT 第 5 節第 25 項 |
| B-03 | 橘燈的替代方案由 server 依證據產生並帶引用 | Proposed | UX_BENCHMARK 第 4 節 |
| B-04 | 不採用改 2 次點擊、Medpilot 回饋、各燈號採用率報表 | Proposed | UX_BENCHMARK 第 4 節 |
| B-05 | 證據不足時說明搜尋範圍與篇數 | Proposed | UX_BENCHMARK 第 4 節 |
| B-06 | p50／p95 量測與目標 | Proposed（目標值待擁有者，P9） | UX_BENCHMARK 第 4 節 |
| B-07 | 2～3 位醫師用真畫面計時 | Deferred（需要擁有者安排醫師，G11 類） | UX_BENCHMARK 第 4 節 |
| B-08 | 整庫合成資料掃描測試 | Proposed | SAI INV-M8 |
| B-09 | 統一 gray 燈號語意（網頁與桌面浮窗） | Approved for implementation（F8、G6）→ 已實作（0bf1cd6），測試在 CI desktop widget job 跑；待 review b | SAI OC-03；r3a M2 |
| B-10 | session 撤銷表跨行程（多 worker） | Proposed | REPORT 第 5 節第 22 項 |
| B-11 | 修 confused deputy（主題頁要不要登入） | Deferred（擁有者決定，P8） | REPORT 第 5 節第 24 項 |
| B-12 | 臨床醫師參與的真實評估 | Deferred（G11） | ACCEPTANCE_CRITERIA G11 |
| B-13 | roothinx：做出來或從 compose 移除 | Proposed | 第 6 項 D1 |
| B-14 | 頁面 `lang` 與實際語言一致 | Approved for implementation（U5）→ 部分實作（上傳頁 zh-Hant；/admin 表單仍英文，D13） | UX_BENCHMARK 做法 20；r3a M4 |
| B-15 | Medpilot 只有低等級證據時改成拒答 | Hypothesis（擁有者決定） | REPORT 第 5 節第 33 項 |
| B-16 | 安全閘門**只**讀原文、LLM 改寫只給檢索用（比現在的聯集更嚴） | Proposed。**重新評估（SAI fix r1，因 r3a C1）**：C1 的繞過發生在原文本身，不是改寫，所以 B-16 擋不到 C1；它擋的是另一種風險（改寫把原文沒有的否定帶進來），仍值得做，優先序不變 | 審查 r2 NEW-1「Better」；r3a C1 |
| B-17 | 在 Rootmedicals 做 NOUS Track 1 的 A／B 組（不只 E 組基準） | Deferred（OD-03；先在 Roothinks 做 EXP-PTSC-T1-001） | product blueprint、OWNER_DECISIONS |
| B-18 | 原始病歷安全閘門（NEW-1）與支持規則（NEW-2）的修正 | Approved for implementation → 已實作；r3a 審過找到 C1，Fix 4 修；review b 又找到 C-1（截短）、H-1（Medpilot）、H-2（詞表），Fix 5 修；待 review c 才算 Implemented and verified | 審查 r2；fix3 報告；r3a |
| B-20 | 數值型檢驗值的硬閘門（Hb 急降、血小板很低、INR 過高）與 Medpilot 命中禁忌時改寫答案第一句（D19、D20） | Proposed（臨床門檻要擁有者與醫師定，G11；只能把燈號往嚴改） | 審查 r3b 探針（Fix 5 重跑仍綠燈）；Fix 5 截圖 |
| B-21 | 出血片語表交給臨床醫師審閱與補充；表只增不減 | Deferred（需要醫師，G11；P13） | 審查 r3b H-2、SAI 稽核 r2 H-1 |
| B-22 | 未修的審查發現（Fix 5 backlog）：r3b L-3 管理端 RAG Operations 頁英文與原始 JSON（UX，屬 D13／B-14，整頁翻譯與重排不是小改動）；SAI r2 L-7 的 RJ-06 沒有專門的回歸指令（測試債），其他 RJ 被否決做法當時的數字仍 [unknown]（歷史資料不存在） | Deferred（理由寫在各項） | 審查 r3b L-3、SAI 稽核 r2 L-7 |
| B-19 | 禁忌判斷改用 NegEx／ConText 式的斷言分析（觸發詞、終止詞、範圍），或讓 HIS 傳結構化的病史與禁忌欄位，取代關鍵字表 | Proposed（不會讓閘門變鬆：A-01 規定只能把燈號往橘改） | r3a C1「Better」；RJ-11 |

## 11. 被否決的做法與理由

每一筆都依擁有者規則列出：測試版本與環境、原假說、評估條件、基準比較、觀察結果、否決理由、剩下的不確定、重新評估的條件。未記錄的欄位寫 [unknown]，不補造。

**RJ-01 把生成模型回的 JSON 物件直接當流程狀態**
- 版本與環境：bb1af00；Python 3.12、假 LLM、`ROOTMEDICALS_ENV=vm`。
- 原假說：模型輸出 dict 可以順便放流程旗標（例如 `_production_gates_done`）。
- 評估條件：審查 r1 的 `probe_inject.py`（模型輸出多寫控制欄位）。
- 基準：68bdbcd 同一探針是黃燈。
- 結果：與唯一來源矛盾的主張變綠燈、`evidence_backed=True`，驗證器沒被呼叫（N1，Critical）。
- 否決理由：模型（或文件裡的提示注入）能控制安全閘門。改成白名單＋區域變數（12d7c60）。
- 不確定：被注入的驗證器仍可能說 supported。
- 重新評估條件：無；除非輸出改成無法帶任意 key 的嚴格 schema，且仍不讀回控制狀態。
[reported：審查 r1、REPORT 第 3 節]

**RJ-02 demo 驗證器的字詞重疊退路**
- 版本與環境：Round 1（audit 審的 41e7eab）；demo 模式、驗證器停機。
- 原假說：字詞重疊可以在驗證器不能用時近似「有支持」。
- 評估條件：獨立 audit F1（來源「建議」、主張「不建議」）。
- 基準：被否決做法當時的數字 [unknown]（沒有留下紀錄）。可重跑的回歸指令（量的是現行做法，重新評估時當比較對象；Fix 5，SAI 稽核 r2 L-7）：`ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q ebm-rag/tests/test_demo_claim_verifier.py`。
- 結果：矛盾主張綠燈並標 evidence_backed。
- 否決理由：Critical；9b1553a 拿掉，驗證器不能用就不給綠燈。
- 不確定：無。
- 重新評估條件：只有在否定語句測試集上證明正確的驗證方法出現時，而且仍不能當綠燈的唯一路徑。
[reported：audit F1、REPORT 第 3 節]

**RJ-03 「引用一個高等級 chunk 就讓整個答案綠燈」，以及「只要引用不必支持」**
- 版本與環境：Round 1 M4-2（audit 審的 41e7eab）；之後 Round 2 的 M5-3（fe5cf78）。
- 原假說：引用到高等級證據就代表主張有高等級支持。
- 評估條件：audit F7；審查 r2 `probe_grade.py`（Level_1 與 Level_4 混引）。
- 基準：每主張各自驗證的版本。
- 結果：只有病例系列支持的主張與標題拿到綠燈與 `evidence_backed=True`（NEW-2，High）。
- 否決理由：引用不等於支持；改成 supporting ∩ 高等級不為空（cddf1ae）。
- 不確定：Round 3 review a 在 c5a9670 檢查過「模型自報的證據等級不能提高燈號」「只有摘要、或驗證器用同一個模型都不給綠燈」，沒有新發現；仍待 review b。
- 重新評估條件：無。
[reported：審查 r2、fix3 報告、r3a 第 4 節「Checked and held」]

**RJ-04 拒答只用正規表達式**
- 版本與環境：Round 1。
- 原假說：regex 可以抓到模型的拒答句。
- 評估條件：audit F6 的 7 種改寫。
- 基準：被否決做法當時的數字 [unknown]（沒有留下紀錄）。可重跑的回歸指令（量的是現行做法，重新評估時當比較對象；Fix 5，SAI 稽核 r2 L-7）：`ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q ebm-rag/tests/test_m5_refusal_detection.py`。
- 結果：常見改寫會漏。
- 否決理由：改成以模型結構化欄位 `evidence_sufficiency` 為主，regex 只當備援（febb55c）。
- 不確定：備援 regex 更嚴，可能讓更多答案變黃燈（REPORT 第 5 節第 15、32 項）。
- 重新評估條件：模型不支援結構化輸出時。
[reported：REPORT 第 3 節]

**RJ-05 安全閘門只讀 LLM 改寫後的病歷**
- 版本與環境：fe5cf78；假 LLM。
- 原假說：SOAP 整理後的文字和原文一樣可靠。
- 評估條件：審查 r2 `probe_hx_e2e.py`（AF＋活動性出血，改寫成「無特殊病史」）。
- 基準：確定性 hx 是橘燈。
- 結果：改寫後綠燈、`evidence_backed=True`（NEW-1，Critical）。
- 否決理由：模型輸出不能移除硬閘門；改成讀原文並與改寫取聯集（199b6c3）。
- 不確定：Round 3 review a 找到同一類傷害的新繞過法，但發生在原文本身（RJ-11），Fix 4 已修；B-16 更嚴的做法仍未做（重新評估見第 10 項 B-16）。
- 重新評估條件：無。
[reported：審查 r2、fix3 報告]

**RJ-06 缺分數時用模型自己給的燈號反推分數**
- 版本與環境：原始 main（aa28f18）`pipeline.py:91-96`。
- 原假說：模型自評可以補缺的分數。
- 評估條件：code review 2026-12-11。
- 基準：[unknown]。
- 結果：綠燈依賴模型自評。
- 否決理由：M4-2 拿掉；分數對應只能降燈。
- 不確定：無。
- 重新評估條件：無。
[reported：code-review、REPORT 第 3 節]

**RJ-07 每個服務一把共用靜態金鑰，瀏覽器把金鑰放在 JS 讀得到的地方**
- 版本與環境：Round 1。
- 原假說：一把服務金鑰夠用。
- 評估條件：audit F5。
- 基準：被否決做法當時的數字 [unknown]（沒有留下紀錄）。可重跑的回歸指令（量的是現行做法，重新評估時當比較對象；Fix 5，SAI 稽核 r2 L-7）：`ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q ebm-rag/tests/test_service_auth.py`（具名 key、cookie 交換）。
- 結果：沒有使用者身分、不能撤銷、XSS 可偷金鑰。
- 否決理由：改成具名可撤銷 client key＋HttpOnly session cookie（f2549b2）。
- 不確定：仍不是使用者帳號（SSO／RBAC 是 G11）。
- 重新評估條件：無。
[reported：REPORT 第 3 節]

**RJ-08 所有服務共用同一個 cookie 名稱 `rm_session`**
- 版本與環境：fe5cf78 之後、53b90d6 之前；瀏覽器 e2e（WebKitGTK 與 Chrome）。
- 原假說：每個服務的 session cookie 可以同名。
- 評估條件：e2e test_04、test_10（同主機不同 port）。
- 基準：被否決做法當時的數字 [unknown]（沒有留下紀錄）。可重跑的回歸指令（量的是現行做法，重新評估時當比較對象；Fix 5，SAI 稽核 r2 L-7）：`ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q tests/test_r3_session_cookie_per_service.py`。
- 結果：登入一個服務會把另一個登出（瀏覽器 cookie 不分 port）。
- 否決理由：改成 `rm_session_<服務>`（53b90d6）。
- 不確定：無。
- 重新評估條件：服務改成不同網域時仍要保持分開。
[reported：fix3 報告]

**RJ-09 保留 Python 3.10 映像、不升級 Pillow／filelock**
- 版本與環境：Round 2 Fix-2（fe5cf78），Dockerfile python:3.10-slim。
- 原假說：升級會讓映像建不起來，所以先不升。
- 評估條件：CI pip-audit（run 48792130920、48801304184）。
- 基準：Python 3.12 解析無已知漏洞（orjson 除外）。
- 結果：OCR 路徑的 Pillow 有已知漏洞（NEW-3）。
- 否決理由：87f1b55 升級。
- 不確定：3.12 映像沒實建（D2）。
- 重新評估條件：無。
[reported：REPORT 第 5 節第 38 項、fix3 報告]

**RJ-10 compose 用 `${VAR:?}` 擋沒有 Qdrant key**
- 版本與環境：Round 2 Fix-2。
- 原假說：compose 插值可以擋空的 key。
- 評估條件：[unknown]。
- 基準：被否決做法當時的數字 [unknown]（沒有留下紀錄）。可重跑的回歸指令（量的是現行做法，重新評估時當比較對象；Fix 5，SAI 稽核 r2 L-7）：`ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q tests/test_r2_qdrant_compose_key_guard.py`。
- 結果：compose 插值不讀 env_file，所以擋不到。
- 否決理由：改成 entrypoint 守門（ad9e6c2），之後再擋佔位值（379d828）。
- 不確定：沒有真的起 Qdrant 容器（REPORT 第 7 節）。
- 重新評估條件：compose 行為改變時。
[reported：REPORT 第 3 節 N5]

**RJ-11 禁忌關鍵字前面一段距離內有否定詞，就把整句當成「沒有」**
- 版本與環境：c5a9670（新家；同樣的行為在原始 main ca4cefa 就有）；`ebm-rag/rag_core/core4_ragging/traffic_light.py` 與 `llmxx-server/server_app/core/clinical_safety.py` 各一份，英文關鍵字、往前看 80 字元內最多 4 個字有否定詞就算否定；Python 3.12、假 LLM。
- 原假說：「no／denies／否認」等否定詞出現在關鍵字前不遠處，就表示病人沒有這個禁忌；英文關鍵字表就夠用。
- 評估條件：Round 3 review a 的探針（審查者的 `probe_gate.py` 與對 llmxx-server `POST /api/intake` 的端對端請求），抗凝血計畫＋高等級支持文獻，病史用下列 7 個字串：「Denies chest pain and reports active gastrointestinal bleeding」「No fever and active bleeding from gastric ulcer」「Not on aspirin now major bleeding last week」「目前活動性腸胃道出血」「上週顱內出血」「active UGIB」「s/p ICH」。
- 基準：對照組「Active GI bleeding…」是橘燈、`evidence_backed=false`、reason_codes 有 contraindication。
- 結果：7 個字串全部**綠燈**、`evidence_backed=true`、reason_codes 空白；醫師頁顯示「可參考 有高等級證據支持」。這正是 Round 2 NEW-1 的傷害（活動性出血仍讓抗凝血藥綠燈）。
- 否決理由：否定範圍跨過子句與連接詞（and、but、逗號、句號）；沒有中文關鍵字與常見縮寫；看不懂時沒有往安全的方向判。Fix 4（d3a7462）改成兩個服務共用一份 `contraindication_rules.py`：否定只到子句邊界、只跨允許的修飾詞；加中文與縮寫；「排除」「r/o」「疑似」「未控制的」等不算否定、看不懂就算有（往橘燈判）。SAI 修訂 A-01 把這些寫進 INV-M1（proposed）。
- 剩下的不確定：關鍵字表沒有收錄的同義詞、錯字、少見縮寫仍可能漏；往橘燈判會讓醫師看到更多橘燈（P4）。
- 重新評估條件：不再用「關鍵字＋往前找否定詞」當唯一的禁忌判斷；改用 B-19 的斷言分析或 HIS 結構化欄位時，要拿這 7 個字串與 `ebm-rag/tests/test_r3_fix4_contraindication_scope.py`、`tests/test_r3_fix4_contraindication_cross_service.py` 的案例當回歸測試，而且只能把燈號往橘改。
[reported：審查 r3a C1 的探針與結果表；修正與測試 verified：`git show --stat d3a7462`、CI run 48972148212]

## 12. 重新評估被否決做法的條件

- 只有在**新的假說或條件改變**時才重做（模型能力、相依套件、硬體、價格、證據改變）；不能沒有新理由就重跑失敗實驗。
- 各筆的具體條件在第 11 項每筆的「重新評估條件」。
- 歷史否決不代表技術永遠較差。

## 13. 交接資訊（新 agent 從這裡開始）


**對齊有效 SAI（提議，2026-12-12，等 Owner Gate；SAI 修訂 A-07，依據 OD-15 (c)）**：擁有者核准啟用本 SAI 之後，每一個做實作或審查的代理（含子代理、修正者、審查者）都要先照本項下面的接手順序讀**有效的** SAI，再開始工作，工作內容要對齊它。發現程式、文件、測試或任務說明和有效 SAI 不一致時，只能二選一：當成缺陷修正（附先紅的測試），或寫成提議的 SAI 修訂交給擁有者；**不得默默改變行為或規格**，也不得放寬條件。啟用前，這條規則和本 SAI 一樣只是提議。擁有者原話（2026-12-12 12:30）：「我同意啟用後其他子代理要對齊sai不要跑偏」。

接手順序（擁有者規則第 6 節）：
1. 讀 `docs/SAI.md`（v0.1.2-proposed，候選，未啟用）與它引用的 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`。
2. 讀本文件。
3. 確認分支與 SHA：`git fetch origin && git rev-parse origin/claude/commercial-grade-20261211`，和第 2 項的記錄比對（最後一個改程式或 SAI 的 commit，加上列出的只改文件的 commit）；不同就回報並用證據更新本文件。查 SAI 的 SHA 要完整歷史（第 1 項）。`git remote -v` 要指向 SpadesZ/rootmedicals-a。
4. 看第 8 項待決事項與第 4 項寫入權。
5. 看程式、測試、證據（下面的指令）。
6. 找出下一個被授權的工作（第 5 項）。不能把對話摘要當規格。

怎麼跑（Python 3.11 或 3.12，`pip install -r requirements-ci.txt`；四組分開跑，因為測試檔名會撞）：
```
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider llmxx-server/tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider llmebm/tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider ebm-rag/tests
# 桌面浮窗（要 PySide6，不准 skip）：
pip install -r requirements-widget.txt
ROOTMEDICALS_AUTH_DEV_BYPASS="" ROOTMEDICALS_REQUIRE_QT=1 QT_QPA_PLATFORM=offscreen python -m pytest -q -rA -p no:cacheprovider \
  llmxx-server/tests/test_r3_fix4_desktop_widget.py llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py
pip install -r requirements-e2e.txt && xvfb-run -a python -m pytest -q tests/e2e      # 瀏覽器 e2e；CI 用 Chrome 與 ROOTMEDICALS_REQUIRE_E2E=1
python ebm-rag/tools/run_track1_eval.py --out <file> --min-light-accuracy 1.0       # 合成基準
python ebm-rag/rag_core/common/audit_chain.py verify <audit.jsonl>                  # 稽核雜湊鏈
```
- CI：`.github/workflows/ci.yml`（單元測試 3.11／3.12、桌面浮窗 PySide6 offscreen、browser e2e、pip-audit）。查結果：`gh run list --repo SpadesZ/rootmedicals-a --branch claude/commercial-grade-20261211`，再 `gh run view <id> --repo SpadesZ/rootmedicals-a --json conclusion,headSha,jobs`。
- 證據在哪：CI run（第 7 項）；審查與 fix 報告在 repo 外 `/mnt/project-files/root-phases/`；截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/`；條件與 UX 文件在 `docs/commercial-grade/`（桌面浮窗是 `UX_TASKS.md` T9 與 W1～W7）。
- 環境變數與部署：`env-profiles/README.md`、`docs/commercial-grade/HANDOFF.md` 第 4 節。
- 規則提醒：不合併、不推 main、不開 PR、不 force push；不對任何 LAVA-Cowork repo 寫入（OD-13）；不放病歷、金鑰；新模型欄位要加白名單與測試；共用檔案（service_auth、auth_fetch、body_limit、audit_chain、contraindication_rules，清單在 SAI 第 3 節）要一起改；SAI 只能加 proposed 修訂，啟用只有擁有者能做。

### 舊 SHA 與本 repo SHA 對照（2026-12-12 搬移）

舊文件、審查紀錄和 CI 連結裡的 SHA 是 LAVA-Cowork/rootmedicals 的。搬到本 repo 後內容相同、SHA 不同：

| 舊 repo | 本 repo | 意思 |
|---|---|---|
| aa28f18 | ca4cefa | 原 main（同步 commit，樹相同，外加 docs/assets） |
| 68bdbcd | ef554b4 | Round 2 凍結點 |
| bb1af00 | 7744e10 | Fix-2 凍結點 |
| fe5cf78 | ba2120f | Fix-3 起點 |
| 2d28e9c | cb22dba | Fix-3 最後一個程式 commit |
| 84e2999 | fc888ba | SAI v0.1.0-proposed |
| 01e5685 | 66d961f | 權威說明 |

[verified：`git ls-tree` 比對，兩邊樹相同（docs/assets 除外）]

## 14. 最後驗證時間

- **2026-12-12 14:05Z 左右（UTC）**，Fix 5 agent，在 `claude/commercial-grade-20261211`（SpadesZ/rootmedicals-a），最後一個改程式或 SAI 的 commit 2a6d9d5（CI run 48983927312 success）。驗證內容：本機四組測試、浮窗兩個測試檔（0 skipped）、瀏覽器 e2e（xvfb＋WebKitGTK）、新測試的先紅後綠、沒有 jinja2 時的 llmebm 測試（模擬 CI）、審查者探針重跑、CI run 48976875096、48972749705、48981190686、48982160651、48982531342、48983048562、48983927312（`gh api`）、Fix 5 截圖與 axe-core 4.14.1、OD-15 照抄、SAI 引用的 file::test 全部存在（自寫檢查腳本）。瀏覽器 e2e 在本機跑了兩次全部（第二次在 test_05 修正後）。[verified]
- 2026-12-12 12:10Z 左右（UTC），SAI fix agent r1（歷史），程式與文件 HEAD c233e0b；9e1ed21（12:56Z）之後到 Fix 5 之前沒有驗證紀錄（SAI 稽核 r2 M-1）。[reported]
- 2026-12-12，Round 3 Fix 4 agent（歷史）：本機四組測試與瀏覽器 e2e（WebKitGTK）、CI run 48965188037、Fix 4 截圖。[reported]
- 2026-12-12 09:20Z 左右，SAI agent（歷史，v0.1.0；當時在它自己的本地分支，基於舊家 2d28e9c）：本機四組測試、Track 1 重跑、舊家 CI run 48953597696。[reported]
