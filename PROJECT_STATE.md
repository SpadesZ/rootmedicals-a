# Rootmedicals PROJECT_STATE（現況唯一入口）

> 本 repo 唯一的動態現況文件（擁有者治理規則第 4 節）。每次實質實作、研究、審查、整合或擁有者決定之後都要更新。
> 標記：**[verified]** 我這次親自檢查過（附指令或證據）；**[reported]** 開發者或 agent 報告說的（附來源）；**[assumed]** 假設；**[proposed]** 提案；**[unknown]** 不知道。
> 沒有證據就不寫 PASS。測試數以 CI 紀錄或報告為準，這裡只放連結，不手抄。
> 「repo 外」的路徑在協調用的雲端資料夾 `/mnt/project-files/`，新 agent 不一定讀得到；有約束力的內容都已帶進 repo。

## 1. 現行 SAI 版本、啟用狀態、規格 SHA

- SAI 候選：`docs/SAI.md` **v0.1.0-proposed**，狀態 **PROPOSED，尚未啟用，等 Owner Gate**。[verified：`docs/SAI.md` 第 0 節]
- 現行啟用的 SAI：**無**。在擁有者核准前，有約束力的是 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Round 1～3）與擁有者決定（本文件第 8 項）。[verified]
- 規格 SHA：`git log -1 --format=%h -- docs/SAI.md`（cherry-pick 或搬 repo 後會變，請用指令查）。[proposed]

## 2. 目前階段、里程碑、分支、實作 SHA

- 階段：**Round 3**（前端與 UX 驗收，U1～U7、F1～F8）。Round 3 review a done; findings addressed in Fix 4; next: fresh review b。[verified：Fix 4 agent 2026-12-12，commit 見第 3 項]
- 分支：`claude/commercial-grade-20261211`（SpadesZ/rootmedicals-a）。實作 SHA：看該分支的 `git log -1`；最後記錄：**8a62021**（Fix 4 最後一個程式與測試 commit，CI run 48965188037 success；之後只多一個把本行填上的記錄 commit，它的 CI 看分支最新 run）。Round 3 review a 審的是 **c5a9670**（CI run 48957740031 success）。舊家最後的 2d28e9c（CI run 48953597696）是歷史，SHA 對照看第 13 項。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs?branch=claude/commercial-grade-20261211`，Fix 4 agent 2026-12-12]
- 程式碼的家：**SpadesZ/rootmedicals-a**（擁有者私人帳號下，**公開** repo），分支 `claude/commercial-grade-20261211`。擁有者 2026-12-12 09:09Z 選「搬到 rootmedicals-a」，09:11Z 說「先維持公開反正沒有敏感資料」，09:12Z 回「沒在跑，照樣推」（舊版 VM 沒有在網路上跑）。[verified：協調者轉述擁有者原話]
- 搬移方式：在 rootmedicals-a 的 main (408b4fe) 上做一個同步 commit，讓樹等於舊 repo 的 main aa28f18（保留本 repo 的 docs/assets），再依序套用全部 59 個 commit（到 SAI commit）。套用後的樹和舊工作分支完全相同（docs/assets 除外）。舊 SHA 和本 repo SHA 不同，對照看第 13 項。[verified：`git ls-tree` 比對]
- 舊家 LAVA-Cowork/rootmedicals：擁有者 2026-12-12 08:29Z 起不准再改；它的工作分支在新家測試與 CI 通過後刪除（擁有者已同意「刪掉」）。
- SAI 文件已隨搬移一起推到新家的工作分支。[verified]
- 比較基準：原始 `main` @ aa28f18；凍結點 68bdbcd（Round 2）、bb1af00（Fix-2）、fe5cf78（Fix-3）。[verified：`git log`]

## 3. 已完成的工作與已驗證的交付

| 範圍 | 內容 | 證據 | 標記 |
|---|---|---|---|
| Phase 0（M0-1～M0-4） | 端點 fail closed、上傳路徑、金鑰讀取、VM 綁 127.0.0.1 | `PHASE_RESULTS.md`；CI run 48742754353 | [reported] |
| Phase 4（M4-1～M4-7） | rootmedicals-a 修正移植、燈號看被引用證據、claim_verify 進正式流程、稽核、Track 1 E 組、llmebm 端點驗證 | `PHASE_RESULTS.md`；REPORT 第 3 節（含審查後的更正：M4-3 當時未達成，M4-1、M4-4 部分） | [reported] |
| Round 2（M5、G6～G11） | demo 閘門、摘要驗證、每主張高等級證據、具名 key、雜湊鏈稽核、retrieval_logs 隱私 | REPORT 第 3 節 Round 2 表；審查 r2 第 2 節 | [reported] |
| Round 2 Fix-2（N1～N8） | 模型輸出白名單、llmxx 獨立檢查、Medpilot 等級取檢索 metadata | REPORT 第 3 節 Fix-2 表 | [reported] |
| Round 3 Fix-3（NEW-1～NEW-7、UX、e2e） | 原文 Hx 閘門、支持而非引用、Python 3.12、稽核原因碼、共用 UI kit、CSP、醫師結果頁、Medpilot／首頁／管理 UX、瀏覽器 e2e 必要 CI job、每服務 cookie | REPORT 第 3 節 Fix-3 段；`fix3-rootmedicals-report.md`（repo 外） | [reported]，未經獨立審查 |
| Round 3 Fix 4（審查 r3a C1、H1、M1～M6、L1～L5、L7～L9） | C1 共用禁忌規則（否定只到子句、中文與縮寫）；H1 病例依 client 隔離；M1 缺 ICD 說要補什麼；M2 桌面浮窗回饋、來源連結、只有橘燈置頂、gray＝無法判讀；M3 科別樹讀主題索引、拿掉 buyer demo 橫幅；M4 上傳頁中文（部分）；M5 管理端查詢結果白話、390 不撐破；M6 假驗證器可說不支持；L1～L3 Medpilot 鍵盤與訊息、不用 innerHTML；L4 稽核拒絕重複 key；L5 登入錯誤退避；L7 e2e viewport 重試；L8 UX_TASKS；L9 回饋記錄 client。L6（orjson）延後 | commit d3a7462～291fddf 與之後的文件 commit；REPORT 第 3 節 Fix 4 表；截圖 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix4/` | [verified：本機測試與 CI]，未經獨立審查（等 review b） |
| 四組單元測試在 Fix 4 HEAD 全過 | `tests`、`llmxx-server/tests`、`llmebm/tests`、`ebm-rag/tests`，0 failed；瀏覽器 e2e（WebKitGTK）全過。本機 `tests` 有 1 個 skip（沒有 DISPLAY 時 e2e 模組跳過）；CI 的 `tests` job 顯示 2 個 skipped（審查 r3a 在 c5a9670 看到），llmxx-server 的 Qt 視窗測試在沒有 PySide6 的 CI 也會 skip；數字看 CI job log | `ROOTMEDICALS_AUTH_DEV_BYPASS="" /home/claude/venvs/rm/bin/python -m pytest -q -p no:cacheprovider <suite>`、`xvfb-run -a python -m pytest -q tests/e2e`，Python 3.12.3，Fix 4 agent 2026-12-12 | [verified] |
| CI 在 2d28e9c 成功（舊家，歷史） | 整體 success；e2e、8 個單元測試 job、5 個 pip-audit 成功；`pip-audit llmebm/requirements-scan.txt` failure（只報告） | `gh api .../actions/runs/48953597696/jobs` | [verified] |
| Track 1 E 組在 2d28e9c 重跑 | 數字和 Round 2 相同（第 9 項） | `python ebm-rag/tools/run_track1_eval.py --out /tmp/rm_track1_sai.json` | [verified] |
| SAI 與本文件 | `docs/SAI.md`、`PROJECT_STATE.md`、Round 2／3 條件帶進 `ACCEPTANCE_CRITERIA.md`、文件權威註記、HANDOFF／REPORT 過時句更正 | 本地分支 `sai/rm-candidate` | [verified] |

## 4. 目前工作、負責 agent、寫入權

- Round 3 Fix-3：fix agent 報告**已完成**（HEAD 2d28e9c、CI 綠）。SAI agent 規則寫的是「進行中」；以報告與 CI 為準，見 SAI OC-06。[reported＋verified CI]
- Round 3 評分：Round 3 review a done; findings addressed in Fix 4; next: fresh review b。舊分數（Round 1、Round 2）在 Round 3 評分規則下作廢，連續兩位 >90 要從頭算。[verified：`ACCEPTANCE_CRITERIA.md` Round 3「評分」]
- 寫入權（2026-12-12，依 SAI agent 規則）[reported：`sai-agent-rules.md`（repo 外）]：

| 誰 | 可以改 | 在哪裡 |
|---|---|---|
| fix agent（Round 3 Fix-3，歷史） | 程式碼、`docs/commercial-grade/UX_TASKS.md`、`UX_BENCHMARK.md` | 舊 clone `/home/claude/rootmedicals`（舊家）；已結束 |
| Fix 4 agent（2026-12-12） | 程式碼、測試、UX_TASKS、本文件、REPORT／HANDOFF 的 Rootmedicals 段、SAI 狀態與衝突段的事實更正（不改啟用狀態） | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211` 到 SpadesZ/rootmedicals-a；完成後交回協調者 |
| SAI agent | `docs/SAI.md`、`PROJECT_STATE.md`、ACCEPTANCE_CRITERIA 的 Round 2／3 帶入、文件權威註記、HANDOFF／REPORT 的更正 | worktree `/tmp/sai-rm`，分支 `sai/rm-candidate`，不推送 |
| 協調者 | 把兩邊的 commit 搬到新家、更新本文件的 SHA | — |
| 擁有者 | SAI 啟用、待決事項 | — |

## 5. 待辦與優先順序（下一個被授權的工作）

1. ~~擁有者決定 Rootmedicals 的新家~~：**已決定**，SpadesZ/rootmedicals-a（公開）。[verified：擁有者 2026-12-12 09:09Z～09:12Z]
2. ~~協調者把分支與 SAI commit 搬到新家並確認 CI~~：**已完成**，新家 c5a9670 的 CI run 48957740031 success。[verified：gh api]
3. 搬完後刪掉 LAVA-Cowork/rootmedicals 的工作分支（擁有者已同意「刪掉」）。[reported]
4. Round 3 review a done; findings addressed in Fix 4; next: fresh review b。**下一個被授權的工作：Round 3 第二位全新獨立審查者（review b）** 審 Fix 4 的 HEAD（第 2 項）；不得在審查前改規格。[verified：OD-08、Round 3 規則]
5. 擁有者在 Owner Gate 決定是否啟用 SAI v0.1.0-proposed，並決定 SAI 第 17 節的衝突。[proposed]
6. 依審查結果修；低於 90 就修，最多 5 輪。[verified：規則]

## 6. 已知缺陷、未解風險、外部阻礙

| # | 項目 | 標記 |
|---|---|---|
| D1 | `roothinx/` 只是 8 行註解，沒有 `app`；根目錄 `docker-compose.yml` 會建它，啟動指令 `paper_generator:app` 會失敗；`roothinx/Dockerfile` 仍是 python:3.10-slim | [verified：讀檔、`grep ^FROM`] |
| D2 | Python 3.12 Docker 映像沒有實際建過（proxy 擋 torch 下載）；llmxx-server 保留 torch 2.6.0+cpu | [reported：fix3 報告第 7 節] |
| D3 | `llmebm/requirements-scan.txt` 的 orjson 3.13.0 有 PYSEC-2026-4403～4406，沒有修好的版本 | [verified：CI job failure]；細節 [reported] |
| D4 | 本機 WebKitGTK 只能在頁面載入後收集 JS 錯誤；載入時的錯誤只有 CI 的 Chrome 收得到 | [reported] |
| D5 | 上傳五個階段沒有在 e2e 跑完（沒有 OCR／版面模型），沒有處理中截圖；390 寬的上傳頁文獻清單會截斷檔名與日期 | [reported] |
| D6 | UX 未完成：橘燈替代方案、不採用 2 次點擊、Medpilot 回饋、採用率報表、證據不足時的搜尋範圍、管理端 JSON 欄位、審核用證據表、p50／p95、頁面 lang、醫師實測計時 | [reported：`UX_BENCHMARK.md` 第 3、4 節] |
| D7 | ~~燈號 `gray` 在網頁是「無法判讀」，在桌面浮窗是「處理中」~~：Fix 4（0bf1cd6）已統一成「無法判讀」，處理中另用 pending（SAI OC-03 已註記；擁有者仍可推翻） | [verified：`llmxx-server/tests/test_r3_fix4_desktop_widget.py`] |
| D8 | 沒有掃描整個 repo 確認只有合成資料的測試（SAI INV-M8） | [verified：grep 測試] |
| D9 | session 撤銷表只在行程記憶體；雜湊鏈擋不住整份重寫；Windows 稽核鎖只在同一行程；PowerShell LiveSynthetic 模式 ebm-rag 側 fail closed | [reported：REPORT 第 5 節第 22、25、26、27 項] |
| D10 | PowerShell 腳本與 Windows 控制台沒有在 Windows 實跑 | [reported] |
| D11 | Round 3 review a done; findings addressed in Fix 4; next: fresh review b。Fix 4 的修正還沒有獨立審查 | [verified] |
| D12 | 2d28e9c 推到 LAVA-Cowork 的時間（CI run 建立於 08:41:28Z；fc29416 以後的 commit 時間 08:30Z 起）晚於擁有者 08:29Z「不要改 LAVA-Cowork」的指示；fix agent 當時是否已知 [unknown] | [verified：gh api、`git log`] |
| B1 | ~~外部阻礙：新家 repo 未定~~：**已解決**，SpadesZ/rootmedicals-a（第 2 項） | [verified] |
| D13 | Fix 4 留下的：ebm-rag 管理頁表單仍是英文（M4 部分）；主題頁「No content」標籤仍是英文；搜尋仍要登入（設計如此）；管理端原始 JSON 欄位仍在；`/demo/latest` 路由名稱沿用，只改行為與文件 | [verified：讀畫面截圖] |
| D14 | 桌面浮窗（M2）只用 Qt offscreen 與 Linux 本機 PySide6 6.12.1 測過；沒有在 Windows 或 CI 實際開過視窗（CI 沒裝 PySide6，Qt 視窗測試會 skip，純函式測試照跑） | [verified] |
| D15 | 登入退避（L5）的計數只在行程記憶體裡、最多 10,000 個位址；在反向代理後面看到的是代理位址 | [verified：讀 `service_auth.py`] |
| D16 | 升級前已存的 llmxx-server session 沒有 owner_client_id，升級後任何 client 都看不到（fail closed，72 小時後本來就刪） | [verified：讀 `state_db.py`] |
| B2 | 外部阻礙：G11 範圍外（真供應商、臨床醫師評估、壓力測試、備份還原、SSO／RBAC） | [verified：ACCEPTANCE_CRITERIA G11] |
| B3 | VM 版是否已上線：擁有者 2026-12-11 07:42 被問，還沒回答 | [reported：OWNER_DECISIONS] |

## 7. 最新測試、CI、審查分數、證據連結

- 本機（Fix 4 HEAD，Fix 4 agent 2026-12-12）：四組全過，0 failed；瀏覽器 e2e 全過。[verified，指令見第 3 項]
- CI：Fix 4 最後一個程式 commit run **48965188037**（8a62021）：整體 success；browser e2e（Chrome）、8 個單元測試 job（4 組 × py3.11／3.12）、5 個 pip-audit 成功；`pip-audit llmebm/requirements-scan.txt` failure（orjson，只報告，沒有修好的版本，審查 r3a L6）。之前 run 48964456393（810d9fe）同樣 success；run 48964658297（528625f，只改文件）的 browser e2e test_05 偶發一次點了 AF 連結沒換頁，8a62021 讓測試等連結停住再點，並在失敗時回報點到什麼（斷言沒改）。新家 c5a9670 run 48957740031 success。[verified：gh api] 舊家：run 48953597696（2d28e9c）success；之前：48952650030（fc29416）與 48952204374（63c9192）failure，原因是 test_11 的預期 503，2d28e9c 已修 [reported：fix3 報告第 5 節]。
- 測試數：看 CI run 的 job log 與 fix3 報告第 4 節，不抄在這裡。
- 截圖：Fix 4 之後的在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix4/`（1280 與 390 網頁，外加 5 張桌面浮窗）；之前的在上一層資料夾。重產網頁截圖：`xvfb-run -a python tests/e2e/capture_screens.py <資料夾>`。[verified：Fix 4 agent 產生並看過]
- 審查分數（歷史，Round 3 規則下作廢）：

| 輪 | 審查者 | HEAD | 分數 | C/H/M/L | 主要發現 | 紀錄 |
|---|---|---|---|---|---|---|
| 獨立 audit（2026-12-11） | 獨立 | 41e7eab | 沒有打分；Phase 0 PASS、Phase 4 FAIL | F1 Critical、F2～F5 High、F6～F11 Medium、F12 Low | demo 模式矛盾主張綠燈等 | `root-review/audit-work/rootmedicals.md`（repo 外） |
| Round 2 Review 1 | 全新 | bb1af00 | 60 | 1/2/1/4 | N1 模型輸出可跳過驗證器 | `root-phases/reviews/rootmedicals-r1.md`（repo 外） |
| Round 2 Review 2 | 全新 | fe5cf78 | 60 | 1/1/1/4 | NEW-1 LLM 改寫病史藏住出血；NEW-2 引用不等於支持 | `root-phases/reviews/rootmedicals-r2.md`（repo 外） |
| Round 3 review a | 全新 | c5a9670 | — | — | Round 3 review a done; findings addressed in Fix 4; next: fresh review b | repo 外 |
| Round 3 review b | — | — | 未開始 | — | — | — |

所有分數 [reported：審查報告]，在 Round 3 評分規則下不算入「連續兩位 >90」。

## 8. 擁有者決定（已核准與待決）

已核准（原話在 repo 外 `OWNER_DECISIONS.md`；SAI 第 12 節照錄要點）[reported]：
OD-01 商用等級、授權之後再說；OD-02 定位（醫療旗艦）；OD-03 Rootmedicals 放最後；OD-04 分 phase、先訂條件、累積重審；OD-05 報告與 handoff 放 GitHub、不合併；OD-06 可裝 repo 列出的套件；OD-07 獨立審查；OD-08 打分循環；OD-09、OD-10 使用者角度驗收、前端一樣重要；OD-12 SAI 治理。
另外（協調者轉述，2026-12-12 08:29Z）[reported]：
- 不要改任何 LAVA-Cowork repo，只在擁有者私人 SpadesZ repo 工作。
- 搬移後刪掉 LAVA-Cowork/rootmedicals 的工作分支：擁有者回「刪掉」（已核准，**還沒執行**，要等搬完）。

待決：

| # | 問題 | 誰在等 | 標記 |
|---|---|---|---|
| P1 | ~~Rootmedicals 的新家~~：**已決定** SpadesZ/rootmedicals-a（公開），第 2 項 | — | [verified] |
| P2 | SAI v0.1.0-proposed 是否啟用（Owner Gate） | — | [verified：未啟用] |
| P3 | VM 版是否已上線（2026-12-11 07:42 問，未答） | 部署 | [reported] |
| P4 | REPORT 第 5 節第 9～38 項的臨床與營運行為改變，逐項確認（例如綠燈更嚴、稽核寫不進去就不給結果、Medpilot 低等級證據照顯示並標示） | — | [reported：REPORT 第 5 節] |
| P5 | llmebm Master Checklist 的「唯一完成定義」是否仍有約束力（SAI OC-05） | — | [proposed] |
| P6 | 燈號 gray 的意思統一成哪一種（SAI OC-03）。Fix 4 照網頁統一成「無法判讀」，處理中另用 pending；擁有者可推翻 | UX | [proposed] |
| P7 | 是否接受 orjson 漏洞暫時無解（只在掃描用需求檔） | — | [proposed] |
| P8 | confused deputy（REPORT 第 5 節第 24 項）：主題閱讀頁要不要登入 | — | [reported] |
| P9 | UX 速度目標 p50／p95 的數值 | UX | [reported：UX_BENCHMARK 第 4 節] |

## 9. 研究結果（含負面結果）

- **Track 1 E 組（合成資料，不是臨床驗證；experimental）**：2d28e9c 重跑，16 題：燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167；和 Round 2 數字相同。[verified：`run_track1_eval.py --out /tmp/rm_track1_sai.json`]
- 負面：舊程式碼（Round 2 前）在同一組題目上燈號正確率只有 0.75。[reported：REPORT 第 3 節]
- 負面：Round 1 自評「M4-1～M4-7 全部達成」與「每項先紅後綠」不正確；M4-3 未達成，先紅後綠只對 M0-3 真的證明。[reported：REPORT 第 3 節更正]
- 負面：三次獨立審查都找到 Critical（F1、N1、NEW-1），共同根因是「模型輸出被當成可信的控制狀態或安全閘門的輸入」。[reported：審查報告]
- 剩下的根本限制：被注入的**驗證器**仍可能說「supported」，這是 LLM 驗證本身的限制；確定性閘門不能依賴它。[reported：審查 r2 第 3 節]

## 10. 改進待辦與未解假說

| ID | 提案 | 分類 | 來源 |
|---|---|---|---|
| B-01 | Docker 與 CI 換 Python 3.12、Pillow>=13 | Under evaluation（已實作、CI 驗證；映像未建） | NEW-3；87f1b55 |
| B-02 | 定期把稽核鏈最後的 record_hash 匯出到別的系統 | Proposed | REPORT 第 5 節第 25 項 |
| B-03 | 橘燈的替代方案由 server 依證據產生並帶引用 | Proposed | UX_BENCHMARK 第 4 節 |
| B-04 | 不採用改 2 次點擊、Medpilot 回饋、各燈號採用率報表 | Proposed | UX_BENCHMARK 第 4 節 |
| B-05 | 證據不足時說明搜尋範圍與篇數 | Proposed | UX_BENCHMARK 第 4 節 |
| B-06 | p50／p95 量測與目標 | Proposed（目標值待擁有者） | UX_BENCHMARK 第 4 節 |
| B-07 | 2～3 位醫師用真畫面計時 | Deferred（需要擁有者安排醫師，G11 類） | UX_BENCHMARK 第 4 節 |
| B-08 | 整庫合成資料掃描測試 | Proposed | SAI INV-M8 |
| B-09 | 統一 gray 燈號語意（網頁與桌面浮窗） | 已實作（Fix 4，0bf1cd6），待 review b 才算 Implemented and verified | SAI OC-03；審查 r3a M2 |
| B-10 | session 撤銷表跨行程（多 worker） | Proposed | REPORT 第 5 節第 22 項 |
| B-11 | 修 confused deputy（主題頁要不要登入） | Deferred（擁有者決定） | REPORT 第 5 節第 24 項 |
| B-12 | 臨床醫師參與的真實評估 | Deferred（G11） | ACCEPTANCE_CRITERIA G11 |
| B-13 | roothinx：做出來或從 compose 移除 | Proposed | 第 6 項 D1 |
| B-14 | 頁面 `lang` 與實際語言一致 | 部分實作（Fix 4：上傳頁 zh-Hant；管理頁表單仍英文） | UX_BENCHMARK 做法 20 |
| B-15 | Medpilot 只有低等級證據時改成拒答 | Hypothesis（擁有者決定） | REPORT 第 5 節第 33 項 |
| B-16 | 安全閘門**只**讀原文、LLM 改寫只給檢索用（比現在的聯集更嚴） | Proposed | 審查 r2 NEW-1「Better」 |
| B-17 | 在 Rootmedicals 做 NOUS Track 1 的 A／B 組（不只 E 組基準） | Deferred（OD-03；先在 Roothinks 做 EXP-PTSC-T1-001） | product blueprint、OWNER_DECISIONS |
| B-18 | 原始病歷安全閘門（NEW-1）與支持規則（NEW-2）的修正 | Approved for implementation → 已實作，待 Round 3 審查才算 Implemented and verified | 審查 r2；fix3 報告 |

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
- 基準：[unknown]。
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
- 不確定：等 Round 3 審查。
- 重新評估條件：無。
[reported：審查 r2、fix3 報告]

**RJ-04 拒答只用正規表達式**
- 版本與環境：Round 1。
- 原假說：regex 可以抓到模型的拒答句。
- 評估條件：audit F6 的 7 種改寫。
- 基準：[unknown]。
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
- 不確定：等 Round 3 審查；B-16 更嚴的做法未做。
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
- 基準：[unknown]。
- 結果：沒有使用者身分、不能撤銷、XSS 可偷金鑰。
- 否決理由：改成具名可撤銷 client key＋HttpOnly session cookie（f2549b2）。
- 不確定：仍不是使用者帳號（SSO／RBAC 是 G11）。
- 重新評估條件：無。
[reported：REPORT 第 3 節]

**RJ-08 所有服務共用同一個 cookie 名稱 `rm_session`**
- 版本與環境：fe5cf78 之後、53b90d6 之前；瀏覽器 e2e（WebKitGTK 與 Chrome）。
- 原假說：每個服務的 session cookie 可以同名。
- 評估條件：e2e test_04、test_10（同主機不同 port）。
- 基準：[unknown]。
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
- 基準：[unknown]。
- 結果：compose 插值不讀 env_file，所以擋不到。
- 否決理由：改成 entrypoint 守門（ad9e6c2），之後再擋佔位值（379d828）。
- 不確定：沒有真的起 Qdrant 容器（REPORT 第 7 節）。
- 重新評估條件：compose 行為改變時。
[reported：REPORT 第 3 節 N5]

## 12. 重新評估被否決做法的條件

- 只有在**新的假說或條件改變**時才重做（模型能力、相依套件、硬體、價格、證據改變）；不能沒有新理由就重跑失敗實驗。
- 各筆的具體條件在第 11 項每筆的「重新評估條件」。
- 歷史否決不代表技術永遠較差。

## 13. 交接資訊（新 agent 從這裡開始）

接手順序（擁有者規則第 6 節）：
1. 讀 `docs/SAI.md`（候選，未啟用）與它引用的 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`。
2. 讀本文件。
3. 確認分支與 SHA：`git fetch origin && git rev-parse origin/claude/commercial-grade-20261211`，和第 2 項的最後記錄比對；不同就回報並用證據更新本文件。（新家是 SpadesZ/rootmedicals-a，看第 2 項。）
4. 看第 8 項待決事項與第 4 項寫入權。
5. 看程式、測試、證據（下面的指令）。
6. 找出下一個被授權的工作（第 5 項）。不能把對話摘要當規格。

怎麼跑（Python 3.11 或 3.12，`pip install -r requirements-ci.txt`；四組分開跑，因為測試檔名會撞）：
```
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider llmxx-server/tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider llmebm/tests
ROOTMEDICALS_AUTH_DEV_BYPASS="" python -m pytest -q -p no:cacheprovider ebm-rag/tests
pip install -r requirements-e2e.txt && xvfb-run -a python -m pytest -q tests/e2e      # 瀏覽器 e2e；CI 用 Chrome 與 ROOTMEDICALS_REQUIRE_E2E=1
python ebm-rag/tools/run_track1_eval.py --out <file> --min-light-accuracy 1.0       # 合成基準
python ebm-rag/rag_core/common/audit_chain.py verify <audit.jsonl>                  # 稽核雜湊鏈
```
- CI：`.github/workflows/ci.yml`（單元測試 3.11／3.12、browser e2e、pip-audit）。查結果：`gh api repos/<owner>/<repo>/actions/runs?branch=claude/commercial-grade-20261211`。
- 證據在哪：CI run（第 7 項）；審查與 fix 報告在 repo 外 `/mnt/project-files/root-phases/`；截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/`；條件與 UX 文件在 `docs/commercial-grade/`。
- 環境變數與部署：`env-profiles/README.md`、`docs/commercial-grade/HANDOFF.md` 第 4 節。
- 規則提醒：不合併、不推 main、不開 PR；不改 LAVA-Cowork repo；不放病歷、金鑰；新模型欄位要加白名單與測試；共用檔案（service_auth、auth_fetch、body_limit、audit_chain）要一起改。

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

- **2026-12-12**，Round 3 Fix 4 agent，在 `claude/commercial-grade-20261211`（SpadesZ/rootmedicals-a）。驗證內容：本機四組測試與瀏覽器 e2e（WebKitGTK）、CI run 48965188037（gh api）、Fix 4 截圖。Track 1 沒有重跑。[verified]

- **2026-12-12 09:20Z 左右**，SAI agent，在 `sai/rm-candidate`（基於 2d28e9c）。驗證內容：本機四組測試、Track 1 重跑、CI run 48953597696 與分支 head（gh api）、程式結構（讀檔）。[verified]
