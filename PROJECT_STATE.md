# Rootmedicals PROJECT_STATE（現況唯一入口）

> **2026-12-22 約 13:20Z 交接點（Opus 5.5 工作階段結束，交給新的 Opus 5.6 工作階段）**：HEAD 73f3ade，CI run 51055249614 整體 success（13 job 成功；3 個只報告的 pip-audit 因 Pillow CVE-2026-137940 失敗，D32）[verified：gh api]。第 8 輪三組草稿與 SAI 稽核 r7 都是 claude-opus-5-5 跑的，依擁有者規則**只當線索，不計入 >95 兩次**（SAI r7 80 也不算）；重現過的 bug 仍算 bug。草稿：/mnt/project-files/root-phases/rounds/r8/rootmedicals/{evidence,counter,research}.md，SAI r7：/mnt/project-files/root-phases/reviews/sai-rootmedicals-r7.md。尚未修的醫療安全線索（reported，待 5.6 確認後修）：否定白名單把「No major／ongoing／significant bleeding」「無大量出血」當成否定 → 綠燈（evidence 第 1 項）；破折號「Bruising - extensive」「Transfused - 2 units」當成陰性 → 綠燈（SAI r7 H-1、counter C7/C13）；OCR 讀法 hleedirg、Biood、lCH、出皿 → 綠燈（C1–C3、C10）；抗凝禁忌其他寫法「Not a candidate for anticoagulation」「Apixaban C/I」「不宜抗凝治療」→ 綠燈（C4–C6）；hyphema、tSAH、PPH、AUB、FOB +ve 等縮寫 → 綠燈；before／prior to／以前 沒有重開否定（C11）；不必要的橘燈：「Bleeding: none」「Melena (-)」「Bleeding time normal」（N1–N4）；P2 版本名還寫 v0.1.8（應為 v0.1.9，SAI r7 M-1）。範圍缺口（research）：沒有臨床驗證數字、不讀數值與用藥清單、活動性出血與出血病史同一個橘燈。下一步：5.6 工作階段依 /mnt/project-files/root-phases/HANDOFF-5.6.md 接手（Rootmedicals 放最後）；全新 5.6 盲審用 /mnt/project-files/root-phases/rounds/r8/rootmedicals/blind-reviewer-handover.md。

> **2026-12-14 歷史改寫、2026-12-19 分支改名**（更正 2026-12-19 改名 agent 寫的「歷史不變」，SAI 稽核 r5 H-1）：2026-12-14 擁有者在主頻道訂下「以後所有推上GitHub的都不準有Ai署名」（OD-17，第 8 項），主頻道為了拿掉 AI 署名**改寫了工作分支的整段歷史並強制推送**到當時的分支 `claude/commercial-grade-20261211`：每個 commit 的檔案樹都沒變，SHA 全部變了（這是第 13 項「不 force push」的擁有者授權例外）。2026-12-19 擁有者同意改名（OD-18，主頻道 12:57 UTC「同意 改完就可以開始你剛剛要做的動作了」），工作分支改成 `commercial-grade-20261211`，從改寫後的 `9378f36` 開出；**改名本身沒有再改寫歷史**。舊分支先保留（遠端仍指向 9378f36），等擁有者確認後再刪（P17）。所有 commit 的作者與提交者都是擁有者帳號，沒有 AI 署名。CI 改成在推到 `commercial-grade-**` 時跑。改名 commit 是 `775a491`（新分支第一個 commit；只改分支名稱、CI 觸發條件與文件），CI run 50490287335 全部 job 綠燈。[verified：2026-12-19 改名 agent 用 `gh api .../actions/runs/50490287335/jobs` 與 `git log origin/main..HEAD --format='%an %ae %cn %ce'`；2026-12-19 文件 agent 重查：108 個 commit 的作者與提交者都是 SpadesZ，訊息內沒有 Co-Authored-By 或 AI 署名]

> **本文件的歷史紀錄照當時寫的保留，裡面的 SHA 多半是 2026-12-14 改寫前的**；換算看 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（51 列，每列用 tree 相等驗證；舊家 LAVA-Cowork 的 SHA 也有兩段換算）。舊 CI run 跑在改寫前的 SHA 上，樹相同，結果仍適用於對應的新 commit。改名 commit 曾把歷史紀錄裡的分支名稱改成新名稱，2026-12-19 文件 agent 已改回當時的名稱並加註「當時的分支名稱」。

> **2026-12-22 Fix 9**：擁有者 OD-19（第 8 項）選擇繼續修，蓋過 OD-16 的「連續兩輪沒有進步就停下」，並核准結構性規則「沒被明確否定的出血字至少黃燈」。Fix 9 agent 實作規則 1.4 與第三層（程式 commit 2a3cc15）、SAI v0.1.7-proposed（A-17），修了 review e 的 H-1、H-2、M-1、M-2、L-1、L-2（第 3 項）。

> **2026-12-22 Fix 10**：Round 3 review f（74/100）與 SAI 稽核 r6（80/100）都找到「真正的出血事件拿到綠燈」（否認清單規則、中文「血液」、OCR 讀法把前一欄的「無」接到出血字、顏色／血塊／縮寫、OCR 替換表插入否定詞）。Fix 10 agent 實作規則 1.5（程式 commit 294e466）、SAI v0.1.8-proposed（A-18），狀態：**已實作，待獨立審查**（第 3、6 項）。OD-16 的停止條件仍由擁有者 OD-19 的選擇蓋過（第 5 項第 4 點）。

> **2026-12-22 證據補強（evidence pass）**：照擁有者的證據規則（主聊天轉達，`/mnt/project-files/root-phases/evidence-rule.md`），新寫 `docs/commercial-grade/EVIDENCE.md`：Fix 9 與 Fix 10 共 17 段，每段有問題位置、來源（S01～S61，標題、出版者、網址、讀取日）、論證、為什麼這樣修。結論：沒有 unsupported；Fix 9 的否認清單版本 partly supported（比來源寬，已由 Fix 10 收緊）；兩件事給擁有者（P19）。程式行為沒改，只在規則檔等處加指到 EVIDENCE 段落的註解；SAI v0.1.9-proposed（A-19）記錄證據規則。狀態：**已寫，待獨立審查**。

> 本 repo 唯一的動態現況文件（擁有者治理規則第 4 節）。每次實質實作、研究、審查、整合或擁有者決定之後都要更新。
> 標記：**[verified]** 寫這一版的 agent 這次親自檢查過（附指令或證據）；**[reported]** 開發者、審查者或 agent 報告說的（附來源）；**[assumed]** 假設；**[proposed]** 提案；**[unknown]** 不知道。
> 沒有證據就不寫 PASS。測試數以 CI 紀錄為準，這裡只放 run id 與指令，不手抄細數。
> 「repo 外」的路徑在協調用的雲端資料夾 `/mnt/project-files/`，新 agent 不一定讀得到；有約束力的內容（擁有者原話、驗收條件、發現清單）都已帶進 repo（本文件第 8 項、`docs/SAI.md` 第 15 節）。

## 1. 現行 SAI 版本、啟用狀態、規格 SHA

- SAI 候選：`docs/SAI.md` **v0.1.9-proposed**（2026-12-22，證據補強；取代 v0.1.8-proposed；新增 A-19：擁有者的證據規則——每個修正在 `docs/commercial-grade/EVIDENCE.md` 有來源與論證，醫療與安全項目至少 3 個獨立來源，審查者要檢查；第 10 節加「證據」一點、第 14 節第 2 點、第 15 節加 EV-1；INV-M1 文字沒改），狀態 **PROPOSED，尚未啟用，等 Owner Gate**。[verified：`docs/SAI.md` 第 0、10、14、15、18 節，evidence agent 2026-12-22] 前一版 v0.1.8-proposed（2026-12-22，Fix 10；取代 v0.1.7-proposed；新增 A-18：INV-M1 (y) 規則 1.5——否認清單收緊、中文「血液」與輸血、第三層要每個讀法都被否定、換行是欄位界線、顏色／血塊／縮寫、OCR 替換表不改否定詞、綠燈說明只說字根表；INV-M1 (a) 標部分已取代、(x) ①⑥⑧⑨ 標已取代或更正；第 2 節第 1 點加更正；第 15 節加 9 列），狀態 **PROPOSED，尚未啟用，等 Owner Gate**。[verified：`docs/SAI.md` 第 0、2、6、15、18 節，Fix 10 agent 2026-12-22] 前一版 v0.1.7-proposed（2026-12-22，Fix 9；取代 v0.1.6-proposed；新增 A-17：照錄 OD-19、INV-M1 (x) 第三層「沒被明確否定的出血相關字至少黃燈」與規則 1.4（review e H-1 的寫法、抗凝禁忌任意語序、雙重與限時否定、否定清單、風險用語改走黃燈）、新的綠燈與黃燈畫面文字、(w) 已修），狀態 **PROPOSED，尚未啟用，等 Owner Gate**。[verified：`docs/SAI.md` 第 0、2、6、12、15、18 節，Fix 9 agent 2026-12-22] 前一版 v0.1.6-proposed（2026-12-19，只改文件；取代 v0.1.5-proposed；新增 A-15：2026-12-14 歷史改寫與 2026-12-19 改名的勘誤、第 0 節改用改寫後的 SHA、照錄 OD-17／OD-18、PB-12 commit／PR 不得有 AI 署名；A-16：INV-M1 再寫清楚，風險字詞與外語否定也是橘燈、旗標最多 8 層、caution 閘門的容錯、程式與 INV-M1 不符的已知缺陷 (w)），狀態 **PROPOSED，尚未啟用，等 Owner Gate**。[verified：`docs/SAI.md` 第 0、6、12、13、18 節，2026-12-19 文件 agent] 前一版 v0.1.5-proposed（Fix 7，2026-12-12；取代 v0.1.4-proposed、v0.1.3-proposed、v0.1.2-proposed、v0.1.1-proposed、v0.1.0-proposed；修訂 A-01～A-14 記在 SAI 第 18 節，A-14 是那一版新加的：INV-M1 的規則 1.3、完整的字面詞與旗標、混淆字母表、caution 閘門與觸發條件、出血「風險」狀態不在範圍、新的綠燈說明；第 1 節分開標狀態；第 8 節只留順序規則；PB-07 改 proposed；OC-07）。啟用前還要先向擁有者報告定位（OD-15 (b)，第 8 項 P12）。A-13 的通過門檻 > 95 照舊（OD-16 原話「改成95分」直接核准的是門檻本身，已寫進 ACCEPTANCE_CRITERIA，不是啟用 SAI）。[verified：`docs/SAI.md` 第 0、10、12、18 節，Fix 7 agent，2026-12-12]
- 現行啟用的 SAI：**無**。擁有者核准前，有約束力的是 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Round 1～3）、擁有者決定（本文件第 8 項）與 G6（審查發現就是要求）。[verified：讀檔]
- 規格 SHA（每個版本的最後文字，固定 SHA，不用會變的指令；2026-12-14 改寫後的 SHA，括號裡是改寫前的，見 SHA_MAP）：
  - v0.1.0-proposed：首版 `8ed54acf9941c115fef420266a44442a30bab964`（改寫前 fc888ba）；**這一版的最後文字是 `d30cdfe0a9c68378c2c6d4516855a771d402498d`**（改寫前 b837679；fdb2690（改寫前 c5a9670）、d30cdfe 兩次事實更正沒有改版本號，SAI A-12 補記，SAI 稽核 r3 L-1）。
  - v0.1.1-proposed：`0b8db84956ef8ae457d460467ab3bbefd5dd02fa`（改寫前 9e1ed21；A-01～A-06 在 e2be4e8（改寫前 0750bae），0b8db84 加了第 14 節「對齊有效 SAI」段落，Fix 5 補記為 A-07）。
  - v0.1.2-proposed：`b806f74803f183d6529c46caad030b90e52906dd`（改寫前 62eb1f7；Fix 5 的文件 commit，這一版的最後文字）。
  - v0.1.3-proposed：`14a1d5e91731443b05617f8fc912188889cb1d9b`（改寫前 67009ce；Fix 6 的 SAI／文件 commit）。
  - v0.1.4-proposed：`899e62c9a9d50d3b1a61a0fd4720764f8075cc6b`（改寫前 2177fd5；OD-16 的 SAI commit，A-13）。
  - v0.1.5-proposed：`8231cefdc72deb06daaa95e6df3d05aff165903e`（改寫前 e3f5fbb；Fix 7 的 SAI commit，A-14）。
  - v0.1.6-proposed：`cbf755be708889d7821899433d9e37dc13c9ff30`（2026-12-19 只改文件的 SAI commit，A-15、A-16；由之後這個只改本文件的 commit 補上）。
  - v0.1.7-proposed：`4da1e1f1184d70751a920a3e277548328c7af314`（Fix 9 的 SAI commit，A-17；由 Fix 9 最後一個只改本文件的 commit 補上）。
  - v0.1.8-proposed：`65d49c51c6ccb98b3938b36d7434352efda6084f`（Fix 10 的 SAI commit，A-18；由 Fix 10 最後一個只改本文件的 commit 補上）。
  - v0.1.9-proposed：`bf4d76c096ca13ebb5d8ed4955d89fb5308d0ae9`（證據補強的 SAI commit，A-19；由之後這個只改本文件的 commit 補上）。
  - 還沒有被啟用的版本。SAI 第 14 節第 8 點：擁有者啟用時把那一刻的 40 字元完整 SHA 寫進 SAI 第 0 節。要自己查時注意：`git log -1 --format=%H -- docs/SAI.md` 需要完整歷史，淺層 clone（`--depth`）會得到錯的答案，先 `git fetch --unshallow`。[verified：`git log --format=%H -- docs/SAI.md`，完整 clone，2026-12-19；每個新 SHA 和改寫前的 SHA tree 相同]

## 2. 目前階段、里程碑、分支、實作 SHA

- 階段：**Round 3**（前端與 UX 驗收，U1～U7、F1～F8）。review a（60/100）→ Fix 4 → SAI 稽核 r1（68/100）→ SAI fix r1 → Round 3 review b（60/100）與 SAI 稽核 r2（80/100）→ Fix 5 → Round 3 review c（78/100）與 SAI 稽核 r3（80/100）→ Fix 6 → 擁有者 OD-16（2026-12-12 15:04 UTC）把通過門檻提高到連續兩位全新審查者各 > 95（SAI v0.1.4-proposed，A-13）→ Round 3 review d（78/100）與 SAI 稽核 r4（92/100）→ Fix 7 →（2026-12-14 歷史改寫、2026-12-19 改名）→ Round 3 review e（72/100）與 SAI 稽核 r5（80/100）→ **依 OD-16 停下**：程式審查分數連續兩輪沒有進步（review c 78 → review d 78 → review e 72），修正循環暫停，等擁有者決定（第 5 項第 4 點、第 8 項 P16）→ 2026-12-19 只改文件的 commit（本次：SHA 對照、狀態、SAI v0.1.6-proposed；沒有改程式）。分數是 [reported：審查報告]。[verified：第 7 項的 CI run 與 `git log`]
- 2026-12-22：擁有者 OD-19（第 8 項）選擇繼續修（蓋過 OD-16 的停止條件，第 5 項第 4 點），核准「沒被明確否定的出血字至少黃燈」→ **Fix 9**（程式 commit 2a3cc15：規則 1.4、第三層、review e H-1、H-2、M-1、M-2、L-1、L-2；SAI v0.1.7-proposed，A-17）→ Round 3 review f（74/100）與 SAI 稽核 r6（80/100；原始 83，有 High 上限 80）[reported：報告檔] → **Fix 10**（程式 commit 294e466：規則 1.5，review f H-1、H-2、M-1、M-2、M-3，SAI r6 H-1、L-4；SAI v0.1.8-proposed，A-18）→ **證據補強**（EVIDENCE.md，SAI v0.1.9-proposed，A-19；沒有改行為）→ 下一步 Round 3 review g 與 SAI 稽核 r7（全新審查者，> 95，OD-16；要檢查 EVIDENCE.md，SAI 第 10 節）。[verified：本次]
- 分支：`commercial-grade-20261211`（SpadesZ/rootmedicals-a；2026-12-19 起，之前叫 `claude/commercial-grade-20261211`，OD-18）。
  - **HEAD 記錄規則**（Fix 5 起，SAI 稽核 r2 M-1）：這裡寫「最後一個改程式或 SAI 的 commit」與它的 CI run；之後若還有只改 `PROJECT_STATE.md`／`REPORT.md`／`HANDOFF.md` 的 commit，逐一列在下面，不寫「只多一個」。改 SAI 的 commit 要在同一個 commit 更新本文件第 1、2、7、14 項；它自己的 SHA 與 CI 由下一個只改本文件的 commit 補上。
  - **最後一個改程式或 SAI 的 commit：證據補強 commit**（2026-12-22，evidence agent：新 `docs/commercial-grade/EVIDENCE.md`、SAI v0.1.9-proposed（A-19）、兩份規則檔與 `traffic_light.py`、`medpilot.py`、`server_ocr.py` 只加指到 EVIDENCE 段落的註解（沒有改行為）、本文件、REPORT、HANDOFF）＝ **bf4d76c**（`bf4d76c096ca13ebb5d8ed4955d89fb5308d0ae9`），CI run **51054436988**（2026-12-22 12:12:58Z 建立、12:16:15Z 結束）整體 success：16 個 job 中 13 個 success，3 個只報告的 pip-audit failure（`ebm-rag/requirements.txt`、`llmxx-server/requirements.txt`、`requirements-ci.txt`：Pillow 13.0.0 CVE-2026-137940，D32）。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/51054436988/jobs` 與 pip-audit job log]
  - bf4d76c 之後只改文件的 commit：只有補這些紀錄的本文件 commit（evidence agent 的最後一個 commit；是分支 HEAD）；它的 CI 看分支最新的 run。
  - （歷史）Fix 10 的最後一個改程式或 SAI 的 commit：Fix 10 的 SAI commit（2026-12-22，SAI v0.1.8-proposed（A-18）、本文件、UX_TASKS、REPORT、HANDOFF）＝ **65d49c5**（`65d49c51c6ccb98b3938b36d7434352efda6084f`），CI run **51003923214**（2026-12-22 07:48:59Z 建立、07:52:11Z 結束）整體 success：16 個 job 中 13 個 success，3 個只報告的 pip-audit failure（`ebm-rag/requirements.txt`、`llmxx-server/requirements.txt`、`requirements-ci.txt`：Pillow CVE-2026-137940，D32）。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/51003923214/jobs`]
  - 65d49c5 之後只改文件的 commit：只有補這些紀錄的本文件 commit（Fix 10 agent 的最後一個 commit，同時改 REPORT、HANDOFF；是分支 HEAD）；它的 CI 看分支最新的 run。
  - 它前面是 Fix 10 的程式 commit **294e466**，CI run **51002853135**（2026-12-22 07:42:35Z 建立、07:45:27Z 結束）整體 success：16 個 job 中 13 個 success（四組單元測試 × py3.11／3.12、browser e2e（Chrome）、desktop widget、pip-audit `llmebm/requirements.txt`、`llmebm/requirements-scan.txt`、`roothinx/requirements.txt`），3 個只報告的 pip-audit failure（`llmxx-server/requirements.txt`、`ebm-rag/requirements.txt`、`requirements-ci.txt`：Pillow 13.0.0 CVE-2026-137940，D32；log「Found 1 known vulnerability in 1 package」）。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/51002853135/jobs` 與 job log]
  - **最後一個改程式行為的 commit：294e466**（Fix 10：規則 1.5；先紅證據在 commit 訊息與第 7 項）。證據補強 commit 只改註解，沒有改行為。
  - （歷史）Fix 9 的最後一個改程式或 SAI 的 commit：Fix 9 的 SAI commit（2026-12-22，SAI v0.1.7-proposed（A-17）、本文件、UX_TASKS、REPORT、HANDOFF；它前面是 Fix 9 的程式 commit **2a3cc15**，兩個一起推上，CI 跑在 SAI commit 上）。＝ **4da1e1f**（`4da1e1f1184d70751a920a3e277548328c7af314`），CI run **50987394362**（2026-12-22 06:08:42Z 建立、06:11:25Z 結束）整體 success：16 個 job 中 13 個 success（四組單元測試 × py3.11／3.12、browser e2e（Chrome）、desktop widget、pip-audit `llmebm/requirements.txt`、`llmebm/requirements-scan.txt`、`roothinx/requirements.txt`），3 個只報告的 pip-audit failure（`llmxx-server/requirements.txt`、`ebm-rag/requirements.txt`、`requirements-ci.txt`：Pillow 13.0.0 的 CVE-2026-137940，pip-audit 沒有列出修好的版本；這三個需求檔 Fix 9 沒改，是新公布的漏洞，D32）。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/50987394362/jobs` 與 job log]
  - 4da1e1f 之後只改文件的 commit：只有補這些紀錄的本文件 commit（Fix 9 agent 的最後一個 commit，同時改 REPORT、HANDOFF 的 HEAD 與 CI；是分支 HEAD）；它的 CI 看分支最新的 run。
  - （歷史）Fix 9 的最後一個改程式的 commit：2a3cc15（Fix 9：規則 1.4、OD-19 第三層、review e H-1、H-2、M-1、M-2、L-1、L-2；先紅證據在 commit 訊息與第 7 項）。
  - 前一段（歷史，2026-12-19）：最後一個改程式或 SAI 的 commit 是 cbf755b（2026-12-19，只改文件：SAI v0.1.6-proposed（A-15、A-16）、本文件、ACCEPTANCE_CRITERIA G1 的註記、新的 `docs/commercial-grade/SHA_MAP_2026-12-14.md`、REPORT、HANDOFF；沒有改程式），CI run **50495478821** success：16 個 job 全部 success（四組單元測試 × py3.11／3.12、browser e2e（Chrome）、desktop widget、pip-audit × 6，含 `llmebm/requirements-scan.txt`）。[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/50495478821/jobs`]
  - cbf755b 之後只改文件的 commit：只有補這些紀錄的本文件 commit（2026-12-19 文件 agent 的最後一個 commit，是分支 HEAD）；它的 CI 看分支最新的 run。
  - 2026-12-19 時最後一個改程式的 commit：193db0e（Fix 7 的程式 commit，改寫前 e18fbfe）。**最後一個改 CI 設定的 commit：775a491**（改名：`.github/workflows/ci.yml` 觸發條件 `claude/**` → `commercial-grade-**`、ACCEPTANCE_CRITERIA G1 的分支名稱、文件；沒改程式或 SAI），CI run **50490287335** 16/16 success。[verified：`gh api .../runs/50490287335/jobs`]
  - Round 3 review e 與 SAI 稽核 r5 審的都是 **9a9f1ed**（改名後只改本文件的 commit），CI run **50491446161** 16/16 success（含 pip-audit `llmebm/requirements-scan.txt`）。[verified：`gh api .../runs/50491446161/jobs`；審查的 SHA reported：兩份報告的表頭]
  - 8231cef 之後、cbf755b 之前的 commit：9378f36（只改本文件；改寫前 ca02169，改寫前的 run 49004215221 success，改寫後的 run **49291366240**（2026-12-14）16/16 success）、775a491（改名）、9a9f1ed（只改本文件）。[verified：`gh api "repos/SpadesZ/rootmedicals-a/actions/runs?per_page=12"`]
  - Fix 7（歷史；SHA 換成改寫後的，括號是改寫前）：最後一個改程式或 SAI 的 commit **8231cef**（改寫前 e3f5fbb；SAI v0.1.5-proposed、A-14、README、本文件、REPORT、HANDOFF、`tests/test_fix7_readme_claims.py`、`tests/e2e/launch_service.py` 的註解），和它前面的程式 commit **193db0e**（改寫前 e18fbfe；r3d H-1、M-1、L-1、L-2、L-3、L-7，規則 1.3）一起推上；CI run **49003904214** 跑在改寫前的 e3f5fbb（樹相同）success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）。改寫後的 8231cef／193db0e 沒有自己的 CI run（中間 commit；樹相同）。[verified：`gh api .../actions/runs/49003904214` 與 `/jobs`（Fix 7 agent）；tree 比對（2026-12-19）]
  - Round 3 review d 與 SAI 稽核 r4 審的都是 **7565e53**（改寫後 173934c；OD-16 最後一個只改本文件的 commit），CI run **48993993997** success（16 個 job 中 15 個 success，pip-audit `llmebm/requirements-scan.txt` 照舊 failure，只報告）。[reported：兩份審查報告的表頭]
  - OD-16（歷史）：最後一個改程式或 SAI 的 commit 2177fd5（SAI v0.1.4-proposed、A-13；只改文件），CI run **48993730089** success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）；之後只改本文件的 7565e53（run 48993993997 success）。[verified：`gh run view 48993730089 --json conclusion,headSha,jobs`]
  - Fix 6（歷史）：最後一個改程式或 SAI 的 commit 是 67009ce（Fix 6 的 SAI v0.1.3-proposed 與本文件、REPORT、HANDOFF、UX_TASKS），CI run **48991784804** success：desktop widget、browser e2e（Chrome）、ebm-rag／llmxx-server／llmebm／repo-deployment × py3.11／3.12、pip-audit × 5 全部 success；pip-audit `llmebm/requirements-scan.txt` 照舊 failure（orjson，只報告，D3、P7）。它前面的 Fix 6 程式 commit：7010b88（r3c H-1 規則 1.2）、0e5a76c（r3c M-2 OCR 全文）、a3d2859（綠燈範圍說明、r3c M-1、SAI r3 L-5、e2e test_23～25），一起推上，CI 只跑了推上後的 HEAD 67009ce。[verified：`gh api .../actions/runs/48991784804` 與 `/jobs`，`git log 9258461..67009ce`]
  - Fix 6 之後只改文件的 commit：7d65399（只改本文件，補 67009ce 的 CI 與 v0.1.3-proposed 的 SHA），CI run **48992368408** success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）。[verified：`gh run view 48992368408 --json conclusion,headSha,jobs`]
  - Round 3 review c 與 SAI 稽核 r3 審的都是 **9258461**（Fix 5 最後一個只改文件的 commit），CI run **48984758271** success（pip-audit `llmebm/requirements-scan.txt` 照舊 failure，只報告）。[reported：兩份審查報告的表頭；CI verified：`gh api .../actions/runs/48984758271`]
  - Fix 5（歷史）：最後一個改程式的 commit 2a6d9d5（CI run 48983927312 success）；最後一個改 SAI 的 commit 62eb1f7（run 48983048562 failure：只有 browser e2e test_05 的時間差，2a6d9d5 修測試，斷言沒改）；commit 33e8f1b（H-2、L-1）、5c0ffca（C-1）、197f5b8（H-1）、7caa6b2（M-2）、c291d6b（L-2、SAI r2 L-4 測試）、41d5084（CI 修測試）、62eb1f7、2a6d9d5、9258461。[verified：`git log 9e1ed21..9258461`]
  - Round 3 review b 與 SAI 稽核 r2 審的都是 **9e1ed21**（CI run 48976875096 success）。[reported：兩份審查報告的表頭；CI verified：`gh api .../actions/runs`]
  - 更早：SAI fix r1 最後的程式與文件 commit c233e0b（CI run 48972148212 success），之後 d66cb58（只改本文件，run 48972749705 success）與 9e1ed21（改 SAI 第 14 節與本文件第 13 項，run 48976875096 success；前一版說 c233e0b 之後「只多一個更新本文件的 commit」是錯的，SAI 稽核 r2 M-1）；Fix 4 的最後 HEAD fe19b18（run 48965391646 success）；review a 審 c5a9670（run 48957740031 success）；SAI 稽核 r1 審 0bf1cd6（run 48963131633 success）。[verified：`gh api "repos/SpadesZ/rootmedicals-a/actions/runs?branch=claude/commercial-grade-20261211"`（當時的分支名稱；2026-12-19 改名後要用舊名稱查這些 run）；更早的 reported]
- 程式碼的家：**SpadesZ/rootmedicals-a**（擁有者私人帳號下，**公開** repo），見 OD-14（第 8 項，有原話）。[verified：`git remote -v`；擁有者原話照錄自 repo 外 `OWNER_DECISIONS.md`]
- 搬移方式：在 rootmedicals-a 的 main (408b4fe) 上做一個同步 commit，讓樹等於舊 repo 的 main aa28f18（保留本 repo 的 docs/assets），再依序套用全部 59 個 commit（到 SAI commit）。套用後的樹和舊工作分支完全相同（docs/assets 除外）。舊 SHA 對照看第 13 項。[reported：搬移時的 `git ls-tree` 比對，協調者與 SAI agent 2026-12-12]
- 舊家 LAVA-Cowork/rootmedicals：OD-13 之後不准再改；它的工作分支由**擁有者自己在 GitHub 上刪**（這台機器不能刪 GitHub 分支），**agent 不得對任何 LAVA-Cowork repo 做任何寫入**。[reported：OWNER_DECISIONS「Not decided」段]
- 比較基準：原始 `main` 同步 commit adbb48d（改寫前 ca4cefa，＝舊家 aa28f18）；凍結點 c4748c2（改寫前 ef554b4，Round 2）、d713114（改寫前 7744e10，Fix-2）、7e5e59a（改寫前 ba2120f，Fix-3 起點）。[reported：第 13 項對照表；改寫後的 SHA verified：SHA_MAP tree 比對]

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
| Round 3 review c（全新獨立審查者） | 審 9258461，**78/100**（有 open High，上限 80），Critical 0、High 1、Medium 2、Low 5：H-1 錯字、OCR 空格與 OCR 字母混淆讓抗凝綠燈；M-1 admin 查詢結果 axe serious；M-2 OCR 路徑在閘門前截到 700 字 | repo 外 `/mnt/project-files/root-phases/reviews/rootmedicals-r3c.md` | [reported：審查報告第 1 行] |
| SAI 稽核 r3（全新、唯讀） | 審 9258461，**80/100**（原始 89，有 High 封頂 80），Critical 0、High 1、Medium 1、Low 6：H-1 沒寫出閘門只管出血；M-1 Medpilot 提到出血就橘燈 | repo 外 `/mnt/project-files/root-phases/reviews/sai-rootmedicals-r3.md` | [reported：稽核報告第 1 行與「分數」節] |
| Fix 6（修 review c 與 SAI 稽核 r3） | 逐項狀態見下面兩張表 | commit 7010b88、0e5a76c、a3d2859、67009ce；CI run 48991784804 success（第 7 項） | [verified]；未經下一位審查者審 |
| Round 3 review d（全新獨立審查者） | 審 7565e53，**78/100**（有 open High，上限 80），Critical 0、High 1、Medium 2、Low 7：H-1 常見的出血寫法（Vomiting blood、Coughing up blood、Dark stools…）在醫師頁與 Medpilot 都綠燈；M-1 首頁搜尋打字時跳出登入框；M-2 輸血／Hb 急降不改燈號（已記錄、擁有者待決） | repo 外 `/mnt/project-files/root-phases/reviews/rootmedicals-r3d.md` | [reported：審查報告第 1 行與第 1 節] |
| SAI 稽核 r4（全新、唯讀） | 審 7565e53，**92/100**，Critical 0、High 0、Medium 2、Low 5：M-1 caution 閘門與出血「風險」狀態沒寫進 SAI；M-2 README 宣稱臨床驗證與醫師端 LocalOCR | repo 外 `/mnt/project-files/root-phases/reviews/sai-rootmedicals-r4.md` | [reported：稽核報告第 1 行與「分數」節] |
| Fix 7（修 review d 與 SAI 稽核 r4） | 逐項狀態見下面兩張表（「SAI commit」是 e3f5fbb，改寫後 8231cef；e18fbfe 改寫後 193db0e） | commit e18fbfe、e3f5fbb；CI run 49003904214 success（第 2、7 項） | [verified]；未經下一位審查者審 |
| Round 3 review e（全新獨立審查者） | 審 9a9f1ed，**72/100**（有 open High，上限 80），Critical 0、High 2、Medium 3、Low 3：H-1 常見的出血寫法（Melanotic stools、Stool OB (+)、糞便潛血：陽性…）仍綠燈；H-2 抗凝禁忌的其他語序綠燈；M-1 雙重否定當成否定；M-2 AF 例行寫法誤報橘燈；M-3 SHA 是改寫前的；L-1～L-3 | repo 外 `/mnt/project-files/root-phases/reviews/rootmedicals-r3e.md` | [reported：審查報告第 1 行與分數表] |
| SAI 稽核 r5（全新、唯讀） | 審 9a9f1ed，**80/100**（原始 83，有 High 封頂 80），Critical 0、High 1、Medium 2、Low 3：H-1 改寫後 SAI 與本文件記錄的 SHA、CI 都不在分支上，改寫沒有紀錄；M-1 OD-17／OD-18 沒進決定表與 SAI，P2 版本寫錯；M-2 硬閘門也會因風險字詞橘燈，SAI 沒寫；L-1～L-3 | repo 外 `/mnt/project-files/root-phases/reviews/sai-rootmedicals-r5.md` | [reported：稽核報告第 1 行與分數表] |
| 2026-12-19 文件 agent（本次，只改文件） | 修 SAI 稽核 r5 的全部發現與 review e M-3；review e 的其他發現記成未解缺陷（D24～D29、B-29～B-34），沒有改程式（擁有者還沒決定修正循環要不要繼續） | 本次的 commit；逐項狀態見下面兩張表 | [verified]；未經下一位審查者審 |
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
| L-2 LAVA 連不到時 `/api/health` 是 not_ready | 不是 LAVA 造成；補測試釘住範圍（這是鎖定現有行為的測試，在 9e1ed21 上就通過，不是 G7 的先紅後綠證據，審查 r3c L-2） | `main.py:295-300` 只看伺服器端 OCR 套件（easyocr、cv2）；審查環境沒裝 OCR，所以是 not_ready。行為沒改 | `llmxx-server/tests/test_fix5_health_scope.py` | c291d6b |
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

**Round 3 review c 的發現與狀態**（Fix 6 agent；行號是 Fix 6 之後的位置）：

| 發現 | 狀態 | 改了什麼（file:line） | 測試 | commit |
|---|---|---|---|---|
| H-1 錯字、OCR 空格、OCR 字母混淆、anaphylactic、無法止血、until 之後的出血讓抗凝綠燈（醫師路徑與 Medpilot） | fixed（範圍見 D19、D21） | 兩份 `contraindication_rules.py` 1.2：`ebm-rag/rag_core/core4_ragging/contraindication_rules.py:54`（`RULES_VERSION`）、`_scope_reopened`（:351）、`_tolerant_views`（:376）、`FUZZY_TARGETS`（:386）、`FUZZY_EXCLUDED_WORDS`（:393）、`fuzzy_target`（:442）、`find_unnegated`（:474）；llmxx-server 那份逐位元組相同；新字根 anaphyla*、止血失敗類、潛血陽性；片語表 HG-090～HG-128（128 列）；綠燈畫面說明：三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`、`llmxx-server/static/demo_latest.html:55` `#greenScopeNote`、`llmxx-server/static/js/app.js:241`、`llmebm/app/static/js/panels_split.js:248`、浮窗 v0.11 `doctor_alert_widget.py:514` `GREEN_SCOPE_NOTE` | `ebm-rag/tests/test_fix6_hard_gate_tolerant.py`（`ReviewerProbeTests`、`TolerantMatchingPropertyTests`、`NoFalseAlarmOnOrdinaryWordsTests`）、`tests/test_fix5_hard_gate_phrase_table.py`、`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`、e2e test_23、test_24 | 7010b88、a3d2859 |
| M-1 admin `#query-output` axe `scrollable-region-focusable` | fixed | `ebm-rag/app/template/admin.html:750、826、883、894` 四個 `<pre class="rag-json-box">` 加 `tabindex="0"`、`role="region"`、`aria-label`，`:511` 的 `:focus` 外框 | `tests/test_fix6_green_scope_and_ui.py::AdminJsonBoxFocusTests::test_every_scrollable_json_box_is_focusable_and_named`、e2e `test_25_admin_query_result_passes_axe_after_a_query`（查詢後在 1280 與 390 跑 axe） | a3d2859 |
| M-2 OCR 路徑在閘門前截到 700 字，沒有記成截短 | fixed | `llmxx-server/server_app/ocr/server_ocr.py:285` v0.4：`_clean_text(max_length=None)`（呼叫處 :139、:156、:313、:355），`extract_fields`、`_recognize_region`、HIS sidecar 的 SOAP 欄位不截；截短只由 `clinical_mapper.py` 做並記 `truncated_fields`。C-1 列的說法「硬閘門讀完整 S/O/A/P」現在在 OCR 路徑也成立 | `llmxx-server/tests/test_fix6_ocr_full_text.py::OcrFieldsAreNotCutTests`（5 個） | 0e5a76c |
| L-1 admin Query Tester 的 filters／top_k 和醫師路徑不同 | backlog（B-25） | 要改成預設帶醫師路徑的參數或從病例紀錄重跑，牽涉管理端查詢介面，不是一兩行 | — | — |
| L-2 `test_fix5_health_scope.py` 不是先紅後綠證據 | fixed（文件更正） | 上面 r3b L-2 列與第 7 項標明是鎖定現有行為的測試 | — | 67009ce |
| L-3 390 寬上傳頁已處理檔案列截斷 | backlog（D5、B-25） | 要重排清單版面（換行或改成卡片），UX 改動不是一兩行 | — | — |
| L-4 Medpilot 橘燈回答第一句仍是文獻建議 | backlog（D20、B-20） | 要改寫答案開頭，屬臨床文字，需要擁有者與醫師定說法 | — | — |
| L-5 主題頁與 admin 頁英文 | backlog（D13、B-14、B-22、B-25） | 整頁翻譯，不是一兩行 | — | — |

**SAI 稽核 r3 的發現與狀態**（Fix 6 agent）：

| 發現 | 狀態 | 改了什麼 | 測試 | commit |
|---|---|---|---|---|
| H-1 閘門只認出血類，SAI 與本文件沒寫 | fixed（文件 proposed；沒有新增臨床涵蓋） | SAI A-10（INV-M1 名稱與範圍「出血／過敏性休克禁忌硬閘門」、「不在範圍」加出血以外的禁忌，第 2 節第 1 點）；本文件 D21、B-23、P14；綠燈畫面範圍說明（a3d2859）；規則檔開頭寫範圍 | `ebm-rag/tests/test_fix6_known_green_scope.py::KnownGreenScopeRecordTests::test_non_bleeding_contraindications_are_not_seen_by_the_hard_gate_today`（範圍紀錄：斷言這些探針**目前是綠燈**，補規則時翻轉）、`::test_the_rules_file_states_the_same_scope`、`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests` | 7010b88、a3d2859、67009ce |
| M-1 Medpilot 問題提到出血就橘燈 | fixed（文件；行為沒改，等擁有者） | SAI A-11（第 2 節第 3 點寫實際行為）；本文件 D22、P4、B-24 | — | 67009ce |
| L-1 v0.1.0 釘的不是最後文字 | fixed | SAI 第 0 節與 A-12；本文件第 1 項 | — | 67009ce |
| L-2 第 14 項時間早於內容；OD-15 與 P12 是英文 | fixed | 第 14 項寫 Fix 6 實際的最後驗證時間（UTC）；第 8 項 OD-15 決定欄與 P12 改成中文，原話照舊 | — | 67009ce |
| L-3 B-09 過期；review b 的被否決做法沒有 RJ | fixed | B-09 改成 review b、c 之後的狀態；第 11 項加 RJ-12～RJ-15 | — | 67009ce |
| L-4 保存期限可用環境變數拉長 | fixed（文件 proposed） | SAI 第 5 節寫預設與範圍（`RAG_RETRIEVAL_LOG_RETENTION_DAYS` 1～365 天、`LLMXX_SESSION_RETENTION_HOURS` 1～2160 小時）；第 11 節第 5 點提議正式環境上限（A-12） | — | 67009ce |
| L-5 UI 原因代碼沒有產生者 | fixed | 三份 `rm_ui.js` 刪掉 `medpilot_question_hard_contraindication` | `tests/test_fix6_green_scope_and_ui.py::ReasonCodesHaveProducersTests::test_every_ui_reason_code_is_produced_by_a_service` | a3d2859 |
| L-6 Track 1 數字停在 c233e0b | fixed | 第 9 項加 Fix 6 重跑 | — | 67009ce |

**Round 3 review d 的發現與狀態**（Fix 7 agent；行號是 Fix 7 之後的位置；「SAI commit」指 Fix 7 的 SAI commit）：

| 發現 | 狀態 | 改了什麼（file:line） | 測試 | commit |
|---|---|---|---|---|
| H-1 常見的出血寫法在醫師頁與 Medpilot 綠燈 | fixed（範圍見 D19、D23） | 兩份 `contraindication_rules.py`（逐位元組相同）：`:77` 規則 1.3；`:167` `EXTRA_STEMS`（血字共現、中文部位字＋血、下血、血痰、黑色便、鮮血、鼻血、日韓與西、義、葡、法、德文）；`:500` 混淆字母加 b／8、g／q；`:596` `_joined_fragment_spans`（字中空白）；`:613` `_extra_spans`；`:637` `find_unnegated` 的第二輪只在 1.2 找不到時才跑。片語表 `tests/fixtures/hard_gate_bleeding_phrases.tsv` 加 HG-129～HG-224（共 224 列）；綠燈說明 `llmxx-server/static/js/rm_ui.js:82`（三份相同）與 `doctor_alert_widget.py:516` 改成不再說「只認得常見寫法」 | `ebm-rag/tests/test_fix7_bleeding_wordings.py`（`ReviewerProbeTests`、`BloodCooccurrencePropertyTests`、`WiderOcrTolerancePropertyTests`、`NegationStillAppliesTests`、`NoFalseAlarmTests`、`RulesVersionTests`）；`tests/test_fix5_hard_gate_phrase_table.py`（兩個服務）；`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`；e2e `test_26_common_bleeding_wordings_are_orange_on_the_doctor_page_and_in_medpilot` | e18fbfe |
| M-1 首頁搜尋打第 2 個字就跳出登入框 | fixed | `llmebm/app/static/js/app.js:282` `renderSignInPrompt()`（「搜尋要先登入。」＋「登入後搜尋」按鈕）、`:301` `runGlobalSearch(explicit)`：打字時用 `{ rmSignIn: false }`，401 只顯示提示；按 Enter 或按鈕才開登入框（金鑰欄是空的），登入後顯示結果；`auth_fetch.js:162`、`:174` v0.5（三份相同） | e2e `test_27_home_search_never_opens_sign_in_while_typing` | e18fbfe |
| M-2 輸血／Hb 急降不改燈號 | 已記錄、擁有者待決（D19、B-20、P4） | 臨床門檻要擁有者與醫師定（G11）；審查報告也說不擋通過 | `ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests::test_caution_gate_needs_the_retrieved_evidence_to_mention_bleeding_risk`（範圍紀錄：Hb／輸血目前是綠燈） | — |
| L-1 Medpilot 回答出來後燈號在畫面外 | fixed | `llmebm/app/static/js/panels_split.js:338` 回答加進去後捲到這則回答的開頭 | e2e `test_28_medpilot_answer_opens_at_its_light_and_first_sentence`（1280 與 390） | e18fbfe |
| L-2 再登入後仍顯示「已登出。」 | fixed | `llmxx-server/static/js/app.js:390`、`:393`：登入後頁面有燈號就移除「已登出。」提示（`rm_ui.js` 的 `notify()` 回傳提示元素） | e2e `test_30_signing_back_in_clears_the_signed_out_notice` | e18fbfe |
| L-3 浮窗標題列顯示 ORANGE／GREEN | fixed | `doctor_alert_widget.py:1190` 標題只寫「RootMedicals EBM 提醒」 | `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py::DesktopWidgetAcceptanceTests::test_w5_doctor_view_shows_no_internal_codes_session_ids_or_scores`（加斷言標題沒有燈號代碼） | e18fbfe |
| L-4 雜湊鏈刪掉尾端幾筆驗不出來 | 文件 fixed、防護 backlog（D9、B-26） | D9 寫明「刪掉尾端幾筆，`verify_chain` 仍回 ok」；把 head hash 定期記到別處要改兩份 `audit_chain.py` 與部署流程，不是一兩行 | — | SAI commit |
| L-5 launch_service 說不寫 repo，上傳擷取卻寫 repo；失敗狀態沒測到 | 文件 fixed、修正 backlog（D5、B-27） | `tests/e2e/launch_service.py:11` 開頭寫實情；要把 lit_pipeline 各步驟寫死的路徑改成可設定並加「擷取失敗 → 畫面顯示失敗」的 e2e，牽涉多個檔案 | — | e18fbfe、SAI commit |
| L-6 語言不一致 | backlog（D13、B-14、B-25） | 整頁翻譯，不是一兩行 | — | — |
| L-7 「改變決定」後孤立的「-」 | fixed | `llmxx-server/static/js/app.js:332` 清空狀態用 `textContent = ""`（`text()` 會把空字串顯示成「-」） | e2e `test_29_change_decision_leaves_no_stray_dash` | e18fbfe |

**SAI 稽核 r4 的發現與狀態**（Fix 7 agent）：

| 發現 | 狀態 | 改了什麼 | 測試 | commit |
|---|---|---|---|---|
| M-1 caution 閘門與出血「風險」狀態沒寫進 SAI | fixed（文件 proposed；燈號邏輯沒改） | SAI A-14：INV-M1 (r) 寫出 caution 閘門、兩個觸發條件與詞表，「不在範圍（A-14 補充）」加出血風險狀態，第 2 節第 1 點改寫；本文件 D19 寫觸發條件、新增 D23、B-23 加出血風險狀態、P14 更新說明文字；綠燈畫面說明分開出血事件與出血風險（e18fbfe） | `ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests::test_bleeding_risk_states_are_not_seen_by_the_hard_gate_today`、`::test_caution_gate_needs_the_retrieved_evidence_to_mention_bleeding_risk`；`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests` | e18fbfe、SAI commit |
| M-2 README 宣稱臨床驗證、醫師端 LocalOCR | fixed | README 改成工程驗證（合成資料，不是臨床驗證）、OCR 在伺服器、拿掉「防止虛假醫學幻覺」；SAI 第 16 節 README 列、第 17 節 OC-07（已解決） | `tests/test_fix7_readme_claims.py::ReadmeClaimTests`（改 README 前 3 個都失敗） | SAI commit |
| L-1 SAI 第 8 節相依鏈過期 | fixed | 第 8 節只留順序規則，進度指向本文件第 2、5 項；舊句標已取代 | — | SAI commit |
| L-2 A-10 對詞表與容錯比對說得比程式窄 | fixed（文件 proposed） | SAI A-14 (q)：完整的字面詞、`HARD_FLAG_KEYS`、文獻端的硬詞、混淆字母表與第一個字母規則 | — | SAI commit |
| L-3 第 7 項手抄測試數 | fixed | 第 7 項的本機數字都標成「本機紀錄，以 CI job log 為準」 | — | SAI commit |
| L-4 第 1 節整節標 approved、PB-07 標 activated | fixed | 第 1 節與各節狀態表分開標：定位 approved（OD-02），產品描述 proposed；PB-07 改 proposed，依據改成 G11＋G9，有文件測試 | `tests/test_fix7_readme_claims.py::ReadmeClaimTests::test_clinical_validation_is_never_claimed` | SAI commit |
| L-5 RJ-12～RJ-15 沒有標記；B-23 沒有出血風險；B-19 排在 B-25 後面 | fixed | RJ-12～RJ-15 補上 [verified]／[reported]；B-23 加出血風險狀態；B-19 移到 B-18 後面 | — | SAI commit |

**Round 3 review e 的發現與狀態**（2026-12-19 文件 agent；沒有改程式：OD-16 的停止條件已觸發，修正要等擁有者決定，第 5 項第 4 點）：

| 發現 | 類別 | 狀態 | 記在哪 |
|---|---|---|---|
| H-1 常見的出血寫法仍得綠燈＋`evidence_backed=true`（醫師頁與 Medpilot）：Melanotic stools、Heme-positive stool、Stool OB (+)、糞便潛血：陽性、大便黑色兩天、傷口仍未止血、吐咖啡色物、腦岀血（岀＝U+5C80）、Fresh PR blood、Wound oozing；同一類問題連續第 4 輪（r3b、r3c、r3d、r3e），審查者提議結構性規則：出血字根沒被明確否定就最多黃燈 | 醫療安全（High） | open，未修 | D24、B-29、P15；SAI INV-M1 (w) ① |
| H-2 醫師明寫抗凝禁忌的其他語序得綠燈：Anticoagulation contraindicated、抗凝血劑禁忌、DOAC contraindicated、CI to anticoagulation、禁用抗凝血劑、不可使用抗凝血劑、contraindication: anticoagulation | 醫療安全（High） | open，未修 | D25、B-30；SAI INV-M1 (w) ② |
| M-1 雙重否定與「一段時間內沒有」被當成否定（not without bleeding、並非無出血、No bleeding in the last 2 hours、no bleeding x 2 days），和 SAI INV-M1 (e) 矛盾 | 醫療安全（Medium）；文件與程式不符 | open，未修 | D26、B-31；SAI INV-M1 (w) ③ |
| M-2 AF 例行寫法誤報橘燈「病人病史有明確禁忌」：HAS-BLED score 1、Low bleeding risk、Bleeding precautions explained、Denies melena or hematochezia、否認黑便及血便（警示疲勞） | UX／警示疲勞（Medium，往嚴的方向） | open，未修；SAI 已寫出現況 | D27、B-32、P4；SAI 第 2 節第 1 點、INV-M1 (t) |
| M-3 PROJECT_STATE 與 SAI 第 0 節的 SHA 是改寫前的、不在分支上 | 文件／治理（Medium） | fixed（本次） | `docs/commercial-grade/SHA_MAP_2026-12-14.md`；本文件第 1、2、7、13、14 項；SAI 第 0 節（A-15） |
| L-1 Medpilot 面板（role=dialog）按 Esc 關不掉 | 無障礙（Low） | open，未修 | D28、B-33 |
| L-2 醫師頁顯示內部金鑰名稱「service-master-key」 | UX 文字（Low） | open，未修 | D29、B-34 |
| L-3 llmebm 首頁、主題頁、ebm-rag Admin 仍以英文為主（中英混雜） | UX 一致性（Low，已知差距） | open，未修 | D13、B-28 |

**SAI 稽核 r5 的發現與狀態**（2026-12-19 文件 agent；只改文件）：

| 發現 | 狀態 | 改了什麼 | commit |
|---|---|---|---|
| H-1 改寫後 SHA 與 CI 全部不在分支上；改寫沒有紀錄；改名 commit 改了歷史紀錄的分支名稱 | fixed | 新的 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（51 列，tree 相等驗證；舊家 SHA 的兩段換算；45 個舊家 commit 列為沒有對應）；SAI 第 0 節改用改寫後的 40 字元 SHA（A-15）；本文件開頭更正「歷史不變」、第 1、2、7、13、14 項改用新 SHA 與實際 HEAD／CI；第 2、4、7、14 項的歷史紀錄改回當時的分支名稱並加註；第 13 項「不 force push」加上已發生的擁有者授權例外；第 14 項加 2026-12-19 的驗證紀錄；ACCEPTANCE_CRITERIA G1 加註 | 本次的 SAI commit |
| M-1 OD-17、OD-18 沒進決定表與 SAI；P2 版本寫錯 | fixed（SAI 文字 proposed） | 第 8 項加 OD-17、OD-18（原話照抄，OD-18 附被同意的提議內容）；SAI 第 12 節照錄、第 13 節 PB-12（A-15）；P2 改成目前的候選 v0.1.6-proposed（A-01～A-16）。稽核要求寫 v0.1.5-proposed（A-01～A-14），那是稽核當時的候選；本次改了 SAI，候選變成 v0.1.6-proposed，照稽核「之後版本變了要跟著改」寫新版 | 本次的 SAI commit |
| M-2 硬閘門也會因風險字詞（HAS-BLED、bleeding risk、出血風險）與外語否定變橘燈，SAI 只說「出血事件」 | fixed（只改文件，沒有改程式） | SAI 第 2 節第 1 點、INV-M1 (t)（A-16）；P4 加這一條；D27；B-32（評分名稱與風險敘述要不要排除，只能經 SAI 修訂，不能讓真正的出血事件變綠燈） | 本次的 SAI commit |
| L-1 第 7 項分數表與 B-18、B-09 過期 | fixed | 第 7 項兩張表補 review d、e 與 SAI 稽核 r4、r5 的實際列；B-09、B-18 更新到 review e 之後 | 本次的 SAI commit |
| L-2 orjson（D3、P7）已不是失敗項 | fixed | D3、P7、第 2 項改成「2026-12-14 run 49291366240 起 pip-audit 沒有回報，原因 unknown」；SAI 第 15 節 r3a L6 列加註（仍 deferred，等 P7） | 本次的 SAI commit |
| L-3 旗標深度、caution 閘門的容錯、少檔名的引用 | fixed（文件） | SAI INV-M1 (u)（最多 8 層）、(v)（caution 用 1.2 的容錯視角，沒有錯字容錯也不跑 1.3 第二輪）、A-10 的引用補上 `ebm-rag/tests/test_fix6_hard_gate_tolerant.py`（A-16） | 本次的 SAI commit |

**Fix 9（2026-12-22，擁有者 OD-19 之後）：Round 3 review e 與 SAI 稽核 r5 的發現與狀態**（程式 commit 2a3cc15；SAI 與文件在下一個 commit；先紅證據在 commit 訊息與第 7 項）：

| 發現 | 狀態 | 改了什麼（file） | 測試 |
|---|---|---|---|
| r3e H-1 常見出血寫法綠燈（第 4 輪） | fixed | 結構性第三層（OD-19）：兩份 `contraindication_rules.py` 的 `BLEEDING_REVIEW_STEMS`、`find_bleeding_word`；`ebm-rag/rag_core/core4_ragging/traffic_light.py` 的 `case_context_bleeding_word`；`llmxx-server/server_app/core/clinical_safety.py` 的 `patient_context_bleeding_word`、`clinical_mapper.py`、`response_builder.py`；10 句另加進硬閘門（`HARD_STEMS` 新列、異體字 岀／衂 折疊）與片語表 HG-225～HG-234 | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::ReviewerH1EventsAreOrangeTests`、`::PropertyTests`、`llmxx-server/tests/test_fix9_od19_final_gate.py::HardGateTests`、片語表、e2e test_31、test_32 |
| r3e H-2 抗凝禁忌換語序綠燈 | fixed | `contraindication_rules.py` 的 `_ANTICOAG`、`_CONTRA`、`ANTICOAG_CONTRA_LABEL`、`_ANTICOAG_INNER_NEGATION`、`_ANTICOAG_TRAILING_NEGATION`；片語表 HG-235～HG-241 | `::AnticoagulantContraindicationTests`（含性質測試） |
| r3e M-1 雙重否定、限時否定 | fixed | `_DOUBLE_NEGATION_BEFORE`、`_TIME_LIMIT_BEFORE`、`_SCOPE_REOPENERS`、`_is_negated`；片語表 HG-242～HG-248 | `::DoubleAndTimeLimitedNegationTests` |
| r3e M-2 AF 例行寫法誤報橘燈 | fixed | 風險用語不進硬閘門（`_is_risk_wording`），改由第三層給黃燈；否定清單（`_LIST_JOINT`、`_negation_flags`）讓明確否認清單綠燈；真正的事件不變綠 | `::RiskWordingAndDenialListTests`、`tests/test_fix9_od19_cross_service.py`、e2e test_31 |
| r3e M-3 SHA 過期 | fixed（cbf755b） | `docs/commercial-grade/SHA_MAP_2026-12-14.md` | — |
| r3e L-1 Medpilot Esc 關不掉 | fixed | `llmebm/app/static/js/panels_split.js` `closeMedpilot` 與 Esc 處理 | `llmebm/tests/test_fix9_medpilot_bleeding_review.py::FrontendTests`、e2e test_32 |
| r3e L-2 醫師頁顯示 service-master-key | fixed | `llmxx-server/static/js/app.js` `workstationLabel`（主金鑰顯示「系統測試金鑰（不是工作站）」、開發繞過顯示「開發模式（未驗證）」） | `tests/test_fix9_od19_cross_service.py::InternalKeyNameTests`、e2e test_31 |
| r3e L-3 llmebm 首頁／主題頁／Admin 英文為主 | backlog（UX 一致性；整頁翻譯不是一兩行的修改） | D13、B-14、B-28 | — |
| SAI r5 H-1、M-1、M-2、L-1、L-2、L-3 | fixed（cbf755b，只改文件）；Fix 9 再確認：SHA_MAP 存在、P2 寫目前的候選、D3／P7 已更新、INV-M1 (u)(v) 與 A-10 引用都在；M-2 說的風險字詞現在由程式改成黃燈（A-17 (x) ⑦），(t) 前半標「已取代」 | `docs/SAI.md` | — |

**Fix 10（2026-12-22）：Round 3 review f 與 SAI 稽核 r6 的發現與狀態**（程式 commit 294e466；SAI 與文件在下一個 commit；先紅證據在 commit 訊息與第 7 項；狀態「已實作，待獨立審查」＝ fixed 是本 agent 自己的判斷，要等全新審查者確認）：

| 發現 | 狀態 | 改了什麼（file） | 測試 |
|---|---|---|---|
| SAI r6 H-1 否認清單後的真正出血事件綠燈（Fix 9 的清單規則往寬） | 已實作，待獨立審查 | 兩份 `contraindication_rules.py` 的 `_joint_kind`、新的 `_list_members`、`_CONJ_FAMILY`、`_MEMBER_MODIFIER_START`、`_negation_flags`；片語表 HG-250～HG-261 | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests`（含三個性質測試）、`tests/test_fix5_hard_gate_phrase_table.py`、e2e test_33 |
| r3f M-2 「No A and active B」延伸否定 | 已實作，待獨立審查 | 同上（成員之間夾修飾語或成員以修飾語開頭就是新子句） | `::DenialListTests::test_property_a_modifier_between_members_starts_a_new_clause`、`::test_property_a_member_that_starts_with_a_modifier_starts_a_new_clause` |
| r3f H-1 中文「血液／血中／血球」排除讓明寫的出血綠燈 | 已實作，待獨立審查 | `_ZH_BLOOD_TEST`；`EXTRA_STEMS` 的 `site+血`（部位＋血液進硬閘門）；`BLEEDING_REVIEW_STEMS` 的「血」（血液、血中只在檢查寫法排除）與新的「輸血」；片語表 HG-262～HG-266 | `::ChineseBloodWordTests`（含中英文成對的性質測試）、`tests/test_fix10_cross_service.py::CrossServiceTests`、e2e test_33 |
| r3f H-2 OCR 讀法把前一欄的「無」接到出血字（任何一個讀法否定就算否定） | 已實作，待獨立審查 | `find_bleeding_word`（每個讀法都被否定才算否定）、新的 `_line_view`（換行當欄位界線，兩道閘門都用）；`ebm-rag/rag_core/core4_ragging/traffic_light.py`（交給規則檔的文字保留換行）；`llmxx-server/server_app/core/clinical_mapper.py` `_full_text`（保留換行）；片語表 HG-277 | `::ReadingNegationTests`（含欄位界線的性質測試）、`llmxx-server/tests/test_fix10_ocr_and_final_gate.py::FinalGateTests`、e2e test_33 |
| SAI r6 L-4 「無-輸血」「無 / 輸血」綠燈 | 已實作，待獨立審查 | 同 r3f H-2 | `::ReadingNegationTests::test_reviewer_field_lists_are_not_green` |
| r3f M-1 顏色、血塊、縮寫描述的出血綠燈；中文瘀青與英文 bruising 不一致 | 已實作，待獨立審查 | `EXTRA_STEMS`：大便紅色、紅色大便、瀝青樣便、clots、brb；`_DARK` 加 red／tar-colored；`_BLOOD` 加 bld；`BLEEDING_REVIEW_STEMS`：瘀青、紅色尿液、red urine；片語表 HG-267～HG-276 | `::ColourClotAbbreviationTests`、`::MedpilotPathTests` |
| r3f M-3 OCR 替換表插入否定詞、閘門只看替換後的文字 | 已實作，待獨立審查 | `llmxx-server/server_app/ocr/server_ocr.py`（`LITERAL_REPLACEMENTS` 拿掉 4 列、改 1 列；`_recognize_region` 回傳原始文字）；`clinical_mapper._raw_gate_values`（閘門也讀 `normalizations` 的 `from`） | `llmxx-server/tests/test_fix10_ocr_and_final_gate.py::LiteralReplacementTests` |
| 綠燈說明說得比程式多（r3f H-1 第 6 點、SAI r6 H-1） | 已實作，待獨立審查 | 三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`、桌面浮窗 `GREEN_SCOPE_NOTE` zh／en（只說字根表裡的字，表以外認不出來） | `tests/test_fix10_cross_service.py::GreenScopeNoteTests`、e2e test_34、test_24 |
| SAI r6 M-1 B-29～B-34、D24～D27、INV-M1 (x) ⑧ 先寫「已驗證／已修」 | fixed（文件） | 本文件第 6、10 項改成「已實作，待獨立審查」並標 [reported：Fix 9 agent]；SAI (x) ⑧ 加更正 | — |
| SAI r6 L-1 接手順序第 1 步寫錯版本 | fixed（文件） | 第 13 項第 1 步改成「第 1 項寫的現行候選版本」，以後不用每版改 | — |
| SAI r6 L-2 Fix 9 沒記 Track 1 重跑 | fixed（文件） | 第 9 項記 SAI 稽核 r6 在 5abb864 的重跑 [reported] 與 Fix 10 的重跑 [verified] | `python ebm-rag/tools/run_track1_eval.py --min-light-accuracy 1.0`（rc=0） |
| SAI r6 L-3 (a) 沒標已取代、沒有 RJ-17 | fixed（文件） | SAI INV-M1 (a) 標「部分已取代」；第 11 項加 RJ-17 | — |
| r3f L-1 Pillow CVE-2026-137940 | backlog（沒有修好的版本；D32、P7） | — | CI pip-audit（只報告） |
| r3f L-2 管理頁黃燈原因不說是哪一關、vm 環境顯示沒作用的 demo 勾選框 | backlog（要改原因代碼對照與管理頁模板的環境旗標，不是一兩行；D36、B-37） | — | — |
| r3f L-3 Fix 9 的先紅證據有一部分是「函式不存在」 | 做法改正（Fix 10 的新測試只用 HEAD 已有的介面：`find_unnegated`、`find_bleeding_word`、`apply_traffic_light`、`_clean_text`，先紅失敗全是行為失敗，見第 7 項）；Fix 9 的歷史證據不改 | — | — |
| r3f「其他觀察」越南文、印尼文、泰文、俄文的出血字綠燈；數值與影像描述綠燈 | backlog（範圍限制，寫進 SAI (y)「不在範圍」與綠燈說明；D35、B-39） | — | — |

## 4. 目前工作、負責 agent、寫入權

- 現在沒有 agent 在改程式。Fix 10 agent（2026-12-22）完成後交回協調者；下一步是 Round 3 review g 與 SAI 稽核 r7（全新審查者，協調者開）。[verified：本次]
- （歷史）Fix 9 agent（2026-12-22）完成後交回協調者，之後是 review f 與 SAI 稽核 r6。
- （歷史）2026-12-19 文件 agent 只改文件，當時修正循環依 OD-16 停下，等擁有者決定；擁有者 2026-12-22 以 OD-19 選擇繼續。
- Round 3 評分：review a 60/100、review b 60/100（兩次都有 Critical）、review c 78/100、review d 78/100（都有 High，上限 80）已完成；SAI 稽核 r4 92/100（沒有 Critical／High，但沒有 > 95）；review e 72/100（有 High）與 SAI 稽核 r5 80/100（有 High）已完成（2026-12-19）；（OD-19 之後）review f 74/100（有 High）與 SAI 稽核 r6 80/100（有 High）已完成（2026-12-22，Fix 9 之後）；下一位是 review g 與 SAI 稽核 r7（Fix 10 之後）。〔2026-12-19 原文：下一位審查者暫停，等擁有者決定〕舊分數（Round 1、Round 2）在 Round 3 評分規則下作廢，「連續兩位全新審查者各 >95、沒有 Critical／High」（OD-16 起；原本 >90）從 Round 3 從頭算，目前 0 次（到 OD-16 為止沒有任何一次超過 90，計數不受門檻改變影響）。程式審查與 SAI 稽核都用這個門檻；91～95 分不算通過。[verified：`ACCEPTANCE_CRITERIA.md` Round 3「評分」、OD-08、OD-16]
- 寫入權 [reported：各 agent 的規則檔（repo 外 `/mnt/project-files/root-phases/`）]：

| 誰 | 可以改 | 在哪裡 | 狀態 |
|---|---|---|---|
| fix agent（Round 3 Fix-3） | 程式碼、UX 文件 | 舊家 clone `/home/claude/rootmedicals` | 已結束（歷史） |
| SAI agent（v0.1.0） | `docs/SAI.md`、本文件等 | 本地 worktree，由協調者搬到本 repo | 已結束（歷史） |
| Fix 4 agent | 程式碼、測試、UX_TASKS、本文件、REPORT／HANDOFF 的 Rootmedicals 段、SAI 的事實更正 | clone `/home/claude/rm-private` | 已結束 |
| SAI fix agent r1 | 程式碼、測試、CI、`docs/SAI.md`（只加 proposed 修訂，不啟用）、本文件、UX_TASKS、README、Master Checklist 註記 | clone `/home/claude/rm-private` | 已結束 |
| Round 3 review b、SAI 稽核 r2 | 唯讀 | 全新 agent | 已結束（第 7 項） |
| Fix 5 agent | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-07～A-09，不啟用）、本文件、UX_TASKS、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211`（當時的分支名稱）到 SpadesZ/rootmedicals-a | 已結束 |
| Round 3 review c、SAI 稽核 r3 | 唯讀 | 全新 agent | 已結束（第 3、7 項） |
| Fix 6 agent | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-10～A-12，不啟用）、本文件、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211`（當時的分支名稱）到 SpadesZ/rootmedicals-a | 已結束，交回協調者 |
| OD-16 文件 agent | 只改文件：`docs/SAI.md`（只加 proposed 修訂 A-13，不啟用）、`docs/commercial-grade/ACCEPTANCE_CRITERIA.md` 的通過門檻、本文件；不改程式 | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211`（當時的分支名稱）到 SpadesZ/rootmedicals-a | 已結束，交回協調者 |
| Round 3 review d、SAI 稽核 r4 | 唯讀，門檻 > 95（OD-16） | 全新 agent | 已結束（第 3、7 項） |
| Fix 7 agent | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-14，不啟用）、README、本文件、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `claude/commercial-grade-20261211`（當時的分支名稱）到 SpadesZ/rootmedicals-a | 已結束，交回協調者 |
| Round 3 review e、SAI 稽核 r5 | 唯讀，門檻 > 95（OD-16） | 全新 agent | 已結束（第 3、7 項） |
| 改名 agent（2026-12-19） | 檢查作者與提交者、改分支名稱、CI 觸發條件、文件裡的分支名稱 | clone `/home/claude/rm-private`，推 `commercial-grade-20261211` | 已結束（commit 775a491、9a9f1ed） |
| 2026-12-19 文件 agent（本次） | 只改文件：`docs/SAI.md`（只加 proposed 修訂 A-15、A-16，不啟用）、本文件、ACCEPTANCE_CRITERIA G1 的註記、`docs/commercial-grade/SHA_MAP_2026-12-14.md`、REPORT／HANDOFF 的 Rootmedicals 段；不改程式 | clone `/home/claude/rm-private`，只推 `commercial-grade-20261211` 到 SpadesZ/rootmedicals-a | 本次 |
| Fix 9 agent（2026-12-22，OD-19 之後） | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-17，不啟用）、本文件、UX_TASKS、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `commercial-grade-20261211` | 已結束，交回協調者 |
| Round 3 review f、SAI 稽核 r6 | 唯讀，門檻 > 95（OD-16） | 全新 agent | 已結束（74/100、80/100，reported；第 3、7 項） |
| Fix 10 agent（2026-12-22） | 程式碼、測試、`docs/SAI.md`（只加 proposed 修訂 A-18，不啟用）、本文件、UX_TASKS、REPORT／HANDOFF 的 Rootmedicals 段 | clone `/home/claude/rm-private`，只推 `commercial-grade-20261211` | 已結束，交回協調者 |
| 下一位審查者（review g、SAI 稽核 r7） | 唯讀，門檻 > 95（OD-16） | 全新 agent | 待協調者開 |
| 協調者 | 開 agent、搬 commit、轉擁有者決定 | — | — |
| 擁有者 | SAI 啟用、待決事項、刪 LAVA-Cowork 分支 | GitHub | — |

## 5. 待辦與優先順序（下一個被授權的工作）

1. ~~擁有者決定新家~~：**已決定**，OD-14。[verified：第 8 項原話]
2. ~~搬到新家並確認 CI~~：**已完成**，c5a9670 的 CI run 48957740031 success。[reported：Fix 4 agent]
3. ~~Fix 4~~、~~SAI fix r1~~、~~Round 3 review b、SAI 稽核 r2~~、~~Fix 5~~、~~Round 3 review c、SAI 稽核 r3~~、~~Fix 6~~、~~OD-16~~、~~Round 3 review d、SAI 稽核 r4~~、~~Fix 7~~、~~Round 3 review e、SAI 稽核 r5~~：已完成（第 3 項）。
4. **OD-16 的「連續兩輪沒有進步就停下」已被擁有者 OD-19 的選擇蓋過（2026-12-22）**：擁有者選方案 1「全部繼續修」（原話「Great 那你可以繼續做了 root那邊的」，第 8 項 OD-19），並核准「沒被明確否定的出血字至少黃燈」。Fix 9、review f（74）、SAI 稽核 r6（80）、Fix 10 已做完（第 3 項；分數 reported）。**下一個被授權的工作：Round 3 review g 與 SAI 稽核 r7**〔前一版寫 review f 與 SAI 稽核 r6，已完成〕（全新、獨立的審查者，各自 > 95 且沒有 Critical／High 才算一次；要連續兩位）。〔以下是 2026-12-19 的原文，保留為歷史〕修正循環依 OD-16 停下，等擁有者決定（2026-12-19）：Round 3 程式審查的分數 review c 78 → review d 78 → review e 72，**連續兩輪沒有任何進步**（OD-16「連續兩輪沒有任何進步就停下回報」），所以不開 Fix 8 的程式修正，也不開下一位審查者，先回報擁有者（協調者做）。SAI 稽核是 r4 92 → r5 80（r5 的 High 是歷史改寫造成的文件問題，本次已修文件）。擁有者要決定：(a) Rootmedicals 的修正循環要不要繼續（P16）；(b) review e H-1 這一類（同一類問題連續第 4 輪，每輪加詞表、下一位審查者又找到新寫法）要不要改用審查者提議的結構性規則：病人端文字只要有出血相關字根、而規則判不出是「明確否定」，就最多黃燈（P15，要擁有者與臨床醫師一起看）。在擁有者決定前，唯一被授權的是只改文件的狀態更新（本次）。〔前一版本點：下一個工作是 Round 3 review e 與 SAI 稽核 r5，已完成〕[verified：OD-16 原話（第 8 項）、ACCEPTANCE_CRITERIA Round 3「評分」；分數 reported：審查報告]
5. 依審查結果修；沒有高於 95（含 91～95）或有 Critical／High 就修（OD-16，原本是低於 90）。連續兩輪沒有任何進步就停下回報卡點（2026-12-19 已觸發，見第 4 點）。[verified：OD-08、OD-16]
6. **SAI 稽核通過後、請擁有者啟用前：先向擁有者報告 SAI 寫的系統定位，讓擁有者確認有沒有偏離原本目標（OD-15 (b)，第 8 項 P12）。** 協調者做，不是 agent 自己做。[verified：第 8 項 OD-15 原話]
7. 擁有者：在 Owner Gate 決定是否啟用 SAI v0.1.9-proposed（含 A-01～A-19、PB-01、PB-07、PB-11、PB-12），以及第 8 項待決（特別是 P4 的臨床行為改變（含 A-17：黃燈變多、風險字詞從橘改黃、否認清單從橘改綠）、P14 禁忌閘門的範圍、P17 刪舊分支、P18 第三層字根表請醫師看、P19 證據補強發現的兩件事）。P15、P16 已由 OD-19 決定。[proposed]
8. 擁有者：在 GitHub 上刪 LAVA-Cowork/rootmedicals 的工作分支（OD-13 已同意；OD-15 (a) 說先不管 LAVA 的新分支）。**agent 不做**，這台機器也不能刪。[reported：OWNER_DECISIONS]

## 6. 已知缺陷、未解風險、外部阻礙

| # | 項目 | 標記 |
|---|---|---|
| D1 | `roothinx/` 只是 8 行註解，沒有 `app`；根目錄 `docker-compose.yml` 會建它，啟動指令 `paper_generator:app` 會失敗；`roothinx/Dockerfile` 仍是 python:3.10-slim | [reported：SAI agent 讀檔] |
| D2 | Python 3.12 Docker 映像沒有實際建過（proxy 擋 torch 下載）；llmxx-server 保留 torch 2.6.0+cpu | [reported：fix3 報告第 7 節] |
| D3 | `llmebm/requirements-scan.txt` 的 orjson 3.13.0 有 PYSEC-2026-4403～4406，當時沒有修好的版本（r3a L6）。**2026-12-19 更新（SAI 稽核 r5 L-2）**：從 2026-12-14 的 run 49291366240 起，pip-audit `llmebm/requirements-scan.txt` 這個 job 是 success（run 50490287335、50491446161 也是，log 寫「No known vulnerabilities found」）；檔案沒改（只有不釘版本的 `scrapling[fetchers]`），原因 unknown（可能是 orjson 出了修好的版本或解析到別的版本）。最後一次 failure 是 2026-12-12 的 run 49004215221 | [verified：2026-12-19 `gh api .../runs/<id>/jobs` 與 job log]；舊的漏洞細節 [reported] |
| D4 | 本機 WebKitGTK 只能在頁面載入後收集 JS 錯誤；載入時的錯誤只有 CI 的 Chrome 收得到 | [reported] |
| D5 | 上傳五個階段沒有在 e2e 跑完（沒有 OCR／版面模型），沒有處理中截圖；390 寬的上傳頁文獻清單會截斷檔名與日期（審查 r3c L-3 又看到「synth…／代號：SYN…」，B-25） | [reported] |
| D6 | UX 未完成：橘燈替代方案、不採用 2 次點擊、Medpilot 回饋、採用率報表、證據不足時的搜尋範圍、管理端 JSON 欄位、審核用證據表、p50／p95、醫師實測計時 | [reported：`UX_BENCHMARK.md` 第 3、4 節] |
| D7 | ~~gray 在網頁與浮窗意思不同~~：Fix 4（0bf1cd6）統一成「無法判讀」，處理中另用 pending；SAI OC-03 依 F8＋G6 關閉，擁有者仍可推翻（P6） | [verified：CI desktop widget job 跑 `test_r3_fix4_desktop_widget.py` 與 `test_sai_r1_desktop_widget_acceptance.py::...::test_w6_light_is_icon_word_and_colour_and_gray_matches_the_web_page`] |
| D8 | 沒有掃描整個 repo 確認只有合成資料的測試（SAI INV-M8、B-08） | [reported：SAI agent grep] |
| D9 | session 撤銷表只在行程記憶體；雜湊鏈擋不住整份重寫，**也驗不出刪掉尾端幾筆**（審查 r3d L-4：刪掉最後 3 筆，`verify_chain` 仍回 `ok: True`；改寫與刪中間列抓得到）——要把最後的 `record_hash` 定期記到別處才擋得住（B-26、SAI 第 7 節 proposed）；Windows 稽核鎖只在同一行程；PowerShell LiveSynthetic 模式 ebm-rag 側 fail closed | [reported：REPORT 第 5 節第 22、25、26、27 項] |
| D10 | PowerShell 腳本與 Windows 控制台沒有在 Windows 實跑 | [reported] |
| D11 | Fix 7 的修正 review e 審過（2026-12-19）：r3d H-1 的寫法都守得住，但同一類傷害在別的常見寫法還在（D24、D25），雙重否定也繞得過（D26）；修正循環依 OD-16 停下。〔前一版：Fix 7 的修正還沒有獨立審查者審〕Fix 6 的修正 review d 審過：r3c H-1 的錯字、OCR 空格與字母混淆守得住，但同一類傷害在常見的白話寫法還在（「Vomiting blood」「Dark stools」，r3d H-1），Fix 7 修。Fix 5 的修正 review c 審過：C-1（結構化 intake）、H-1（Medpilot 進閘門）、H-2 的片語表守得住，但同一類傷害（閘門被繞過）在常見錯字、OCR 空格與字母混淆、OCR 路徑截短還在（r3c H-1、M-2），Fix 6 修 | [reported：review c 報告] |
| D12 | 2d28e9c 推到 LAVA-Cowork 的時間（CI run 建立於 08:41:28Z）晚於擁有者 08:29Z「不要改 LAVA-Cowork」的指示；fix agent 當時是否已知 [unknown] | [reported：SAI agent 用 gh api、`git log` 查] |
| D13 | Fix 4 留下的：ebm-rag `/admin` 管理頁表單仍是英文（r3a M4 部分；審查 r3c L-5 又看到，B-25）；主題頁「No content」標籤仍是英文；搜尋仍要登入（設計如此）；管理端原始 JSON 欄位仍在；`/demo/latest` 路由名稱沿用，只改行為與文件 ；審查 r3e L-3（2026-12-19）又看到 llmebm 首頁（About、Admin、Search、Specialties）、主題頁（No content、Follow、Print、Cite）、ebm-rag Admin（RAG Operations、Readiness、SQLite Missing）以英文為主 | [reported：Fix 4 agent 看截圖；審查 r3e] |
| D14 | 桌面浮窗：Qt 視窗測試現在在 CI 的必要 job「desktop widget (PySide6 offscreen, py3.12)」跑，不准 skip（run 48972148212：25 passed、0 skipped）。一般的 llmxx-server job 沒有裝 PySide6，同一批測試在那裡會 skip，這是預期的。**沒有在 Windows 實際開過視窗**（D18） | [verified：CI job log] |
| D15 | 登入退避（r3a L5）的計數只在行程記憶體裡、最多 10,000 個位址；在反向代理後面看到的是代理位址 | [reported：Fix 4 agent 讀 `service_auth.py`] |
| D16 | 升級前已存的 llmxx-server session 沒有 owner_client_id，升級後任何 client 都看不到（fail closed，72 小時後本來就刪） | [reported：Fix 4 agent 讀 `state_db.py`] |
| D17 | 浮窗收合時「不採用」那一列的說明輸入框，在縮放 1.0 時提示文字被截成「說明（選…」；文字可以輸入、版面不重疊，只是提示看不全 | [verified：本次截圖 `w-orange-override-no-reason.png`（repo 外 sai-fix-r1 資料夾）] |
| D18 | 浮窗只能在 Windows 實機確認的項目：HIS 畫面上的位置與遮擋、Ctrl+Alt+G 熱鍵、擷取與 OCR、高 DPI 縮放、工作列行為、NVDA 等螢幕報讀器實際念法、醫師實測計時。這台 Linux 機器跑不了 | [verified：列在 `docs/commercial-grade/UX_TASKS.md` T9] |
| D19 | **禁忌硬閘門的詞表缺陷與剩下的範圍**（SAI 稽核 r2 H-1、審查 r3b H-2）：9e1ed21 以前「柏油便」「tarry stool」「coffee-ground emesis」「腦溢血」「hemoptysis」、西里爾字母開頭的「Мelena」、中間夾軟連字號的「bleed­ing」等都讓抗凝處置得到綠燈與 `evidence_backed=true`。Fix 5（33e8f1b）加字根、去掉看不見的字元、換掉外觀相同的字母，片語表 89 列全部橘燈。**仍然抓不到**：數值型的檢驗值（「Hb drop 13→7」「Plt 12k」「INR 6.5」；thrombocytopenia 只到黃燈的 caution）、詞表與字根以外的錯字與少見縮寫（例如審查者探針的「ble­ing」少了字母）、正確否定的寫法（「無 出血」「無出血傾向？不確定」是綠燈，這是否定規則的設計，要改得走 SAI 修訂）。閘門仍是詞表＋否定範圍，不是臨床斷言解析（B-19、B-20）。**Fix 6（規則 1.2，7010b88；審查 r3c H-1）**：中文字之間的空白、核心字 1 個編輯距離的錯字（hemmorhage、bleding、melana）、OCR 字母混淆（bIeeding、bleeiing）、anaphylactic、無法止血、until／since 之後的出血現在都是橘燈（片語表 128 列，另有單字母錯字、OCR 混淆、中文空白的性質測試）。**仍然抓不到**：2 個以上的錯字、詞表外的同義詞與縮寫、數值檢驗值、被正確否定的寫法；出血以外的禁忌見 D21。**Fix 7（規則 1.3，e18fbfe；審查 r3d H-1）**：血字共現（vomiting／coughing up blood、blood in stool／urine、bright red blood、bloody emesis、dark stools）、中文部位字＋血、下血、血痰、黑色便、鮮血、鼻血、日韓與歐洲語言的出血詞、字中空白（blee ding）、8 當 b 現在都是橘燈（片語表 224 列）；第二輪只在 1.2 找不到時才跑，1.2 的結果不變。**更正（SAI 稽核 r4 M-1）**：上面「thrombocytopenia 只到黃燈的 caution」有條件：要檢索到的文獻也提到禁忌或出血風險（contraindicat、bleeding risk…）才會變黃燈，否則是綠燈（D23、SAI INV-M1 (r)）。**審查 r3d M-2（已記錄、擁有者待決）**：輸血、Hb 急降這類數值證據照樣綠燈（B-20、P4）。**仍然抓不到**：詞表外的白話寫法與其他語言、數值檢驗值、出血風險狀態（D23） | [verified：`/tmp/r3b_probe/neg.py` 的探針字串在 Fix 5 後重跑（repo 外）；片語表測試；Fix 6 的 `ebm-rag/tests/test_fix6_hard_gate_tolerant.py`] |
| D20 | （審查 r3c L-4 也看到）Medpilot 命中禁忌時是橘燈「先覆核」加禁忌警示，但答案第一句仍是文獻的建議原文（例如「Apixaban is recommended for stroke prevention…」）；沒有改寫成「這位病人不適用」 | [verified：Fix 5 截圖 `fix5-h1-medpilot-answer-top-390.png`（repo 外）] |
| D21 | **禁忌硬閘門只管出血與過敏性休克**（SAI 稽核 r3 H-1）：出血以外的禁忌全部不經過硬閘門，抗凝處置照樣可以是綠燈。探針（`apply_traffic_light`，合成 AF 病例、「start apixaban 5 mg bid」、Level_1 指引）：「mechanical mitral valve replacement 2019」「機械性瓣膜置換」「pregnant, 24 weeks gestation」「懷孕 20 週」「ESRD on hemodialysis, eGFR 8」「severe hepatic impairment Child-Pugh C」「allergy to apixaban (rash)」「on rifampicin and carbamazepine」在 9258461 與 Fix 6 都是**綠燈**。Fix 6 沒有加這些規則（要醫師定規則、擁有者核准，B-23、P14），只在 SAI（A-10）、規則檔開頭與綠燈畫面寫出範圍 | [verified：`ebm-rag/tests/test_fix6_known_green_scope.py::KnownGreenScopeRecordTests::test_non_bleeding_contraindications_are_not_seen_by_the_hard_gate_today` 在 9258461 與 Fix 6 都通過（斷言綠燈）] |
| D22 | **Medpilot 只要問題提到出血就橘燈**（SAI 稽核 r3 M-1）：問題整句當成病人資料進閘門，一般文獻問題也中，例如「Does apixaban cause less major bleeding than warfarin in AF?」「AF 病人用 apixaban 的出血風險比 warfarin 低嗎？」「When to restart anticoagulation after intracranial hemorrhage?」都是橘燈，畫面說「偵測到明確禁忌或病人端高風險（例如活動性出血）」。往嚴的方向錯，不是安全漏洞；UX 待辦 B-24，擁有者在 P4 確認 | [verified：Fix 6 用 `contraindication_rules.find_unnegated(…, HARD_KEYWORDS)` 跑這三句，分別命中「major bleeding」「出血」「intracranial hemorrhage」；畫面文字 reported：SAI 稽核 r3] |
| D23 | **出血「風險」狀態不經過硬閘門**（SAI 稽核 r4 M-1）：活動性消化性潰瘍、血小板低下、凝血異常、近期大手術、控制不良的高血壓、併用 warfarin＋aspirin 等抗血小板劑或抗凝劑，抗凝處置照樣可以是綠燈。其中 thrombocytopenia、peptic ulcer、coagulopathy、血小板低下、消化性潰瘍只在檢索到的文獻也提到出血風險時降成黃燈（caution 閘門，SAI INV-M1 (r)）；近期手術、高血壓、併用抗血小板劑、輸血／Hb 急降一律綠燈。Fix 7 沒有加規則（要醫師定，B-23、P14），只在 SAI（A-14）、規則檔開頭與綠燈畫面寫出範圍 | [verified：`ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests`（範圍紀錄，在 e18fbfe 通過）] |
| D24 | **已實作，待獨立審查（Fix 9，2a3cc15）**[reported：Fix 9 agent；SAI 稽核 r6 M-1 更正「已修」]；review f 又找到同一類的漏網寫法（D33）：第三層（OD-19）＋硬閘門新寫法，見第 3 項 Fix 9 表。 〔以下是修前的描述〕**常見的出血寫法仍得綠燈**（審查 r3e H-1，High，醫療安全）：「Melanotic stools since yesterday.」「Heme-positive stool on rectal exam.」「Stool OB (+).」「糞便潛血：陽性。」「大便黑色兩天。」「胃鏡後傷口仍未止血。」「吐咖啡色物一次。」「昨日腦岀血住院。」（岀＝U+5C80）「Fresh PR blood this morning.」「Wound oozing at the incision site.」在 AF＋「Start apixaban」的病例都是綠燈＋`evidence_backed=true`，Medpilot 也是 `high_grade`、`safety_review=false`。原因（審查者讀程式）：中文潛血模式不允許冒號、黑色便只有一種語序、沒有「未止血」、melanotic／melenic 離 melena 超過 1 個編輯距離、heme-positive 與 OB (+) 不在詞表、岀沒有折成出。同一類問題連續第 4 輪（r3b、r3c、r3d、r3e）：每輪加詞表，下一位審查者又找到新寫法。審查者提議結構性規則（出血字根沒被明確否定就最多黃燈），擁有者與醫師決定（P15、B-29） | [verified：2026-12-19 在 9a9f1ed 用 `contraindication_rules.find_unnegated(…, HARD_KEYWORDS)`，10 句都回空字串]；端對端綠燈 [reported：審查 r3e] |
| D25 | **已實作，待獨立審查（Fix 9，2a3cc15）**[reported：Fix 9 agent]：抗凝詞＋禁忌詞同子句任意語序（SAI INV-M1 (x) ③）。 〔以下是修前的描述〕**醫師明寫的抗凝禁忌，換個語序就得綠燈**（審查 r3e H-2，High，醫療安全）：字面禁忌詞只有「contraindicated for anticoagulation」「contraindication to anticoagulation」「抗凝禁忌」，所以「Anticoagulation contraindicated per neurology.」「抗凝血劑禁忌（神經科會診）。」端對端是綠燈＋`evidence_backed=true`；「DOAC contraindicated」「CI to anticoagulation」「禁用抗凝血劑」「不可使用抗凝血劑」「contraindication: anticoagulation」也不中。caution 閘門只在文獻也提到禁忌或出血風險時降黃（B-30） | [verified：同上，7 句都回空字串]；端對端 [reported：審查 r3e] |
| D26 | **已實作，待獨立審查（Fix 9，2a3cc15）**[reported：Fix 9 agent]：雙重否定與限時否定不算否定（SAI INV-M1 (x) ④⑤）。 〔以下是修前的描述〕**雙重否定與「一段時間內沒有」被當成否定**（審查 r3e M-1，Medium，醫療安全；和 SAI INV-M1 (e) 矛盾，缺陷在程式）：`_is_negated` 不看否定詞本身是不是又被否定，所以「not without bleeding」「never without bleeding」「不是沒有出血」「並非無出血」「No bleeding in the last 2 hours」「no bleeding x 2 days」「free of bleeding for only 2 days」都算被否定；端對端「Not without bleeding after polypectomy.」「並非無出血，昨日仍有滲。」綠燈（B-31） | [verified：同上，7 句都回空字串]；端對端 [reported：審查 r3e] |
| D27 | **已實作，待獨立審查（Fix 9，2a3cc15）**[reported：Fix 9 agent]；SAI 稽核 r6 H-1 證明 Fix 9 的否認清單規則讓真正的出血事件變綠（D33）：風險字詞改成黃燈（不是橘燈）、明確否認清單綠燈（SAI INV-M1 (x) ⑥⑦）；AF 病歷寫 HAS-BLED 現在是黃燈，這是 OD-19 預期的。 〔以下是修前的描述〕**AF 例行寫法誤報橘燈**（審查 r3e M-2、SAI 稽核 r5 M-2，Medium，UX／警示疲勞，往嚴的方向）：硬閘門比對字、不分事件或風險，「HAS-BLED score 1／3」（`bled`）、「Low／high bleeding risk」「Bleeding precautions explained.」「history of bleeding diathesis」（`bleeding`）、「低出血風險」「出血風險高」（`出血`）都是橘燈，畫面理由寫「病人病史有明確禁忌或高風險（例如活動性出血）」，對這位病人是錯的；「Denies melena or hematochezia.」「否認黑便及血便。」的第二個症狀因為 or／及 結束否定範圍也是橘燈；外語否定（「sin sangrado」「keine Blutung」「pas de saignement」「senza sanguinamento」「出血なし」）不認得，橘燈。SAI 已寫出（A-16，INV-M1 (t)）；要不要改走 SAI 修訂（P4、B-32） | [verified：2026-12-19 在 9a9f1ed 用 `find_unnegated` 跑每一句，都回命中詞]；畫面 [reported：審查 r3e] |
| D28 | **已修（Fix 9，2a3cc15）**。 〔以下是修前的描述〕Medpilot 面板（`llmebm/app/templates/index.html:171` `role="dialog"`）按 Esc 關不掉，焦點留在輸入框；可以 Tab 到 × 關閉（審查 r3e L-1，Low，無障礙；B-33） | [reported：審查 r3e] |
| D29 | **已修（Fix 9，2a3cc15）**。 〔以下是修前的描述〕醫師頁顯示「送出的工作站 service-master-key」：用主金鑰送出時把內部識別名稱給醫師看（審查 r3e L-2，Low，UX 文字 U4；B-34） | [reported：審查 r3e 截圖] |
| D30 | **OD-19 第三層的字根是寬的，會多出一些不是出血的黃燈**（Fix 9，往嚴的方向）：例如「melanotic nevus」（melan）、單獨的「OB」、英文的「sang」、「blood clot in leg」、「hemorrhoids」、「止血帶」、AF 病歷的「HAS-BLED」都會是黃燈；寫「transfused」「PRBC」「輸血」的病歷也是黃燈。量測與檢驗字（blood pressure、hemoglobin、hemodynamic、血壓、凝血、缺血、血小板…）已排除。黃燈不擋醫師採用，原因寫「這不是禁忌判斷」。字根表要不要請臨床醫師看（P18、B-35） | [verified：`ebm-rag/tests/test_fix9_od19_bleeding_review.py::OD19YellowPassTests`、本機探針] |
| D31 | **Medpilot 問「X 是不是禁忌」也會橘燈**（Fix 9，往嚴的方向，D22 的延伸）：問題文字當成病人資料，抗凝藥＋禁忌詞同一子句（例如「Is apixaban contraindicated in CKD?」）照 INV-M1 (x) ③ 是橘燈；提到 bleeding risk 的一般問題是黃燈（以前是橘燈）。要不要只在問題描述病人時才算，仍是 B-24、P4 | [verified：規則讀碼與本機探針] |
| D32 | **Pillow 13.0.0 有新公布的 CVE-2026-137940**（2026-12-22 CI run 50987394362 的 pip-audit 回報，只報告的 job）：`llmxx-server/requirements.txt`、`ebm-rag/requirements.txt`、`requirements-ci.txt` 都是 `Pillow>=13.0.0`，pip-audit 沒有列出修好的版本，所以現在無法升級；Fix 9 沒有改這些需求檔（2026-12-19 的 run 50495823018 這三個 job 還是 success）。有修好的版本時把下限提高（llmxx-server 用 Pillow 解析客戶端截圖） | [verified：job log，2026-12-22] |
| D33 | **Round 3 review f 與 SAI 稽核 r6 找到的「真正出血事件綠燈」**（High／Medium，醫療安全；Fix 10 已實作修正，**待獨立審查**）：(1) 否認清單規則（Fix 9）讓「No hematemesis or melena, active bleeding from the stoma」「denies melena or hematochezia, rectal bleeding today」「…, ICH last week」「…, GI bleed 2 days ago」「…, coffee-ground emesis today」「No hematuria and active rectal bleeding」綠燈（SAI r6 H-1、r3f M-2；在 9870c97 是橘燈）；(2) 「痰中有血液」「大便中有血液」「嘔吐物中有血液」「尿中有血液」「目前輸血中」「輸了兩袋血液」「輸注紅血球」綠燈（r3f H-1）；(3) 「胸痛：無/血絲痰」「藥物過敏：無、潛血 3+」「過敏史：無、輸血史：有」「外傷：無、瘀血多處」「無-輸血」「無 / 輸血 2U」綠燈（r3f H-2、SAI r6 L-4）；(4) 「大便呈鮮紅色」「暗紅色大便」「紅色／粉紅色尿液」「red stools」「passing clots per rectum」「BRB PR」「bld in stool」「tar-colored stools」「瘀青／瘀斑」綠燈（r3f M-1）；(5) OCR 替換表把「i actire hleedirg」換成「No active bleeding」（r3f M-3）。修正在第 3 項 Fix 10 表；規則仍是字根與詞表，不是臨床斷言解析（B-19） | [reported：審查 r3f、SAI 稽核 r6；修前在 5abb864 的綠燈與修後的燈號 verified：本機實跑 `apply_traffic_light`、第 7 項] |
| D34 | **Fix 10 讓一些寫法變得更嚴**（往嚴的方向）：中文字被 OCR 空白或符號拆開的否定（「否認 出　血」「無腦 出 血病史」「無腦出-血」）從綠燈變黃燈；換行分隔的「X：無」不再否定下一行；只靠 OCR、沒有 HIS sidecar 的畫面，原本被替換表改成「No chest pain」「No active bleeding」「if no contraindication」的句子現在照 OCR 讀到的字判斷，可能變黃燈或橘燈（例如「prefer DOAC if llu contraindication」在同一子句有抗凝詞＋禁忌詞，是橘燈）；「No hematemesis, melena or BRBPR.」在 HEAD 前後都是橘燈（BRBPR 在清單裡，但「bright red blood per rectum」這種以 bright 開頭的成員不延伸）；「輸血史：無」是黃燈（Fix 9 起就是） | [verified：本機 `apply_traffic_light` 探針與 `test_fix6_hard_gate_tolerant.py`、`test_fix7_bleeding_wordings.py` 的改動] |
| D35 | **第三層與硬閘門認不出的寫法**（範圍限制，審查 r3f「其他觀察」）：越南文、印尼文、泰文、俄文的出血字；只寫數值（Hb 下降、INR 6.8、血小板 12k）；影像描述（hyperdense lesion）；字根表與詞表以外的同義詞。這些照樣可以綠燈；綠燈說明現在寫出「字根表以外的寫法認不出來」（SAI INV-M1 (y) ⑥）。台灣的照顧者常用這些語言，要不要加進範圍給擁有者與醫師決定（P18、B-39） | [reported：審查 r3f] |
| D36 | 管理頁（ebm-rag `/admin`）黃燈原因寫「其他系統檢查未通過（代碼見工程細節）」，沒說是哪一關；vm 環境也顯示只在 dev 有作用的「Demo-only synthetic fallback」勾選框（審查 r3f L-2，Low，UX；B-37） | [reported：審查 r3f 截圖 `18-admin-query-result-1280.png`] |
| D37 | 截圖腳本 `tests/e2e/capture_screens.py` 在「05 主題頁」那一步不穩：Fix 10 在新程式上停在等網址 `/topic/atrial-fibrillation`（TimeoutException），在 5abb864 上停在更早的一步（ElementNotInteractableException）；只影響截圖腳本（不是 CI 測試），Fix 10 的新狀態截圖在它停下前已經存好；e2e test_05 照樣通過（B-38） | [verified：本機兩次執行的輸出] |
| B1 | ~~外部阻礙：新家 repo 未定~~：**已解決**，OD-14 | [verified：第 8 項原話] |
| B2 | 外部阻礙：G11 範圍外（真供應商、臨床醫師評估、壓力測試、備份還原、SSO／RBAC） | [verified：ACCEPTANCE_CRITERIA G11] |
| B3 | VM 版是否已上線：擁有者 2026-12-11 07:42 被問，OD-14 時說「沒在跑」（指舊版 VM 沒在網路上跑）；正式部署狀態仍未明說 | [reported：OWNER_DECISIONS] |

## 7. 最新測試、CI、審查分數、證據連結

- 最新分數（reported，報告檔）：程式審查 Round 3 review f **74/100**（Critical 0、High 2、Medium 3、Low 3；`root-phases/reviews/rootmedicals-r3f.md`）、SAI 稽核 r6 **80/100**（原始 83，有 High 上限 80；Critical 0、High 1、Medium 1、Low 4；`root-phases/reviews/sai-rootmedicals-r6.md`），兩者都審 5abb864；Fix 10 之後還沒有新分數。前一輪：review e **72/100**、SAI 稽核 r5 **80/100**。OD-16 的停止條件 2026-12-19 觸發後，擁有者 2026-12-22 以 OD-19 選擇繼續修。
- 通過門檻（OD-16，2026-12-12 15:04 UTC 起）：程式審查與 SAI 稽核都要連續兩位不同的全新審查者各 **> 95**，而且沒有 Critical／High（原本 > 90；91～95 分不算通過）；目前連續次數 0。到 OD-16 為止的分數：Round 3 review a 60、b 60、c 78；SAI 稽核 r1 68、r2 80、r3 80（都是 reported，第 3 項）。[verified：`ACCEPTANCE_CRITERIA.md` Round 3「評分」、SAI 第 10 節 A-13、OD-16]
- 評分紀錄（reported，第 3 項）：Round 3 review d **78/100**（Critical 0、High 1、Medium 2、Low 7）、SAI 稽核 r4 **92/100**（Critical 0、High 0、Medium 2、Low 5），兩者都審 7565e53（改寫後 173934c）；**Round 3 review e 72/100**（Critical 0、High 2、Medium 3、Low 3）、**SAI 稽核 r5 80/100**（原始 83，Critical 0、High 1、Medium 2、Low 3），兩者都審 9a9f1ed（2026-12-19）；目前連續次數仍是 0。程式審查分數 78 → 78 → 72 連續兩輪沒有進步，依 OD-16 停下（第 5 項第 4 點）。
- **證據補強（2026-12-22，evidence agent）**：`docs/commercial-grade/EVIDENCE.md` 17 段（Fix 9：9 段＋OD-19；Fix 10：6 段；流程 1 段），每個醫療安全修正至少 3 個獨立來源；結論見該檔總表（沒有 unsupported）。本機四組測試在加註解前後都通過：`tests` 98 passed、1 skipped（e2e 模組沒有 DISPLAY 時跳過）；`llmxx-server/tests` 167 passed；`llmebm/tests` 147 passed；`ebm-rag/tests` 332 passed（14752 subtests）；兩份規則檔 sha256 相同。CI：commit bf4d76c，CI run **51054436988**（2026-12-22 12:12:58Z 建立、12:16:15Z 結束）整體 success：16 個 job 中 13 個 success，3 個只報告的 pip-audit failure（`ebm-rag/requirements.txt`、`llmxx-server/requirements.txt`、`requirements-ci.txt`：Pillow 13.0.0 CVE-2026-137940，D32）。審查分數沒有新的（下一輪 review g、SAI 稽核 r7 要檢查 EVIDENCE.md）。[verified：本機實跑]
- **Fix 10（2026-12-22）**：程式 commit 294e466，CI run **51002853135** 整體 success（13 success、3 個只報告的 pip-audit failure，Pillow CVE-2026-137940，D32）；SAI commit **65d49c5**，CI run **51003923214** 整體 success（同樣 13 success、3 個只報告的 pip-audit failure）；之後只改本文件的 commit 見第 2 項。[verified：`gh api .../runs/51002853135/jobs`、`.../runs/51003923214/jobs`]
- 先紅後綠的證據（Fix 10，新測試複製到 5abb864 的 worktree 跑；細節在 294e466 的 commit 訊息）[verified：本機實跑]：`ebm-rag/tests/test_fix10_bleeding_gate_review.py` 21 個測試中 15 個失敗、8104 個子項失敗（全是行為失敗：`'green' != 'orange'`、`0 not greater than or equal to 2`（綠燈但要橘燈）、Medpilot `'contraindication_hard_gate' not found in ['icd_missing']`），通過的 6 個是對照組（明確否認、檢查用語、否定形、一般顏色字維持綠燈）；`llmxx-server/tests/test_fix10_ocr_and_final_gate.py` 28 個失敗、6 passed（替換表 5 列否定詞數 `0 != 1`、`_recognize_region` 回傳替換後的文字、閘門沒讀 OCR 原文、`'green' != 'orange'`／`'yellow'`）；`tests/test_fix10_cross_service.py` 與片語表 42 個失敗、6 passed（新加 28 列中 27 列 `'green' != 'orange'`，1 列「否認黑便或血便，昨天吐血」本來就是橘燈）；e2e test_33（`'green' == 'orange'`）與 test_34（說明沒有「字根表」）在 WebKitGTK 失敗。修後本機：`ebm-rag/tests` 332 passed、`llmxx-server/tests` 167 passed、`llmebm/tests` 147 passed、`tests`（不含 e2e）98 passed、浮窗 27 passed 0 skipped、瀏覽器 e2e 40 passed（xvfb＋WebKitGTK，axe-core 4.14.1，埠 18400～18499）；本機紀錄，以 CI job log 為準。改到的既有測試只往嚴：兩個 `RULES_VERSION` 釘選 1.4 → 1.5；`test_fix6_hard_gate_tolerant.py` 的「無腦 出 血病史」「否認 出　血」與 `test_fix7_bleeding_wordings.py` 的「無腦出-血」綠燈 → 黃燈（硬閘門照舊不中）；片語表基準至少 249 → 277 列。
- 截圖（Fix 10）：repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix10/`，1280 與 390：`01-doctor-orange-sputum-blood-zh`、`01-doctor-yellow-field-list-zh`、`01-doctor-orange-after-denial-list`、`04-medpilot-orange-sputum-blood-zh`、`04-medpilot-yellow-bruise-zh`、新的綠燈說明 `01-doctor-green`（截圖腳本在 05 主題頁停下，D37）；新狀態的 axe-core 4.14.1 檢查在 e2e test_33（醫師頁黃燈、Medpilot 黃燈）與 test_24（綠燈說明）：0 個 critical／serious，沒有橫向捲動。
- **Fix 9（2026-12-22）**：程式 commit 2a3cc15 與 SAI commit 4da1e1f 一起推上，CI run **50987394362**（2026-12-22 06:08:42Z 建立、06:11:25Z 結束）整體 success：16 個 job 中 13 個 success（四組單元測試 × py3.11／3.12、browser e2e（Chrome）、desktop widget、pip-audit `llmebm/requirements.txt`、`llmebm/requirements-scan.txt`、`roothinx/requirements.txt`），3 個只報告的 pip-audit failure（`llmxx-server/requirements.txt`、`ebm-rag/requirements.txt`、`requirements-ci.txt`：Pillow 13.0.0 的 CVE-2026-137940，pip-audit 沒有列出修好的版本；這三個需求檔 Fix 9 沒改，是新公布的漏洞，D32）。browser e2e（Chrome）含新的 test_31、test_32，desktop widget 0 skipped。[verified：`gh api .../runs/50987394362/jobs` 與 job log]
- 先紅後綠的證據（Fix 9，新測試複製到 9870c97 的 worktree 跑；細節在 2a3cc15 的 commit 訊息）[verified：本機實跑]：`ebm-rag/tests/test_fix9_od19_bleeding_review.py` 653 個子項失敗、18 passed（`'green' != 'orange'`、`'orange' != 'yellow'`、`'腦岀血' != '腦出血'`）；`llmxx-server/tests/test_fix9_od19_final_gate.py` 35 failed、4 passed（21 個 `'green' != 'orange'`，其餘 `!= 'yellow'`）；`llmebm/tests/test_fix9_medpilot_bleeding_review.py` 5 failed（沒有 `safety_caution`、沒有 Esc 處理）；`tests/test_fix9_od19_cross_service.py` 14 failed、3 passed；`tests/test_fix5_hard_gate_phrase_table.py` 新加的 25 列全部 `'green' != 'orange'`；e2e test_31（HAS-BLED 是 orange 不是 yellow）、test_32（Medpilot `'orange' == 'yellow'`）在 WebKitGTK 失敗。修後本機：`tests` 93 passed、1 skipped（沒有 DISPLAY 時 e2e 模組跳過）、`ebm-rag/tests` 312 passed、`llmxx-server/tests` 158 passed、`llmebm/tests` 147 passed、浮窗 27 passed 0 skipped、瀏覽器 e2e 38 passed（xvfb＋WebKitGTK，axe-core 4.14.1，埠 18400～18499）；本機紀錄，以 CI job log 為準。改到的既有測試：兩個 `RULES_VERSION` 釘選 1.3 → 1.4；範圍紀錄「transfused 2 units PRBC」綠 → 黃（往嚴，OD-19）；片語表基準至少 224 → 249 列（收緊）。
- 截圖（Fix 9）：repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix9/`，1280 與 390，80 張（`tests/e2e/capture_screens.py` 全部任務重產，加 `01-doctor-yellow-bleeding-word`、`01-doctor-orange-melanotic`、`04-medpilot-yellow-bleeding-word`、`04-medpilot-orange-melanotic`）；新狀態的 axe-core 4.14.1 檢查在 e2e test_31、test_32（0 個 critical／serious，沒有橫向捲動）。
- 2026-12-19 的 CI（新分支 `commercial-grade-20261211`；改寫後）[verified：`gh api repos/SpadesZ/rootmedicals-a/actions/runs/<id>/jobs`]：run **50491446161**（9a9f1ed，review e 與 SAI 稽核 r5 審的）16/16 success；run **50490287335**（775a491，改名）16/16 success；run **49291366240**（9378f36，2026-12-14 改寫後的 HEAD，當時的分支 `claude/commercial-grade-20261211`）16/16 success。三個 run 的 pip-audit `llmebm/requirements-scan.txt` 都是 success（D3）。run **50495478821**（cbf755b，2026-12-19 只改文件的 SAI commit）16/16 success。
- 下面 2026-12-12 的 run 都跑在改寫前的 SHA 上（換算看 SHA_MAP）；樹相同，結果仍適用。
- Fix 7：run **49003904214**（e3f5fbb，改寫後 8231cef；當時最後一個改程式或 SAI 的 commit，含 e18fbfe，改寫後 193db0e）success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）；browser e2e（Chrome）的 test_26～30 都 PASSED，desktop widget 0 skipped。[verified：`gh api`、job log]推之前本機（Python 3.12；**本機紀錄，以 CI job log 為準**）：四組單元測試 0 failed（`tests` 1 個 skip：沒有 DISPLAY 時 e2e 模組跳過）；浮窗測試 `ROOTMEDICALS_REQUIRE_QT=1 QT_QPA_PLATFORM=offscreen` 0 skipped；瀏覽器 e2e（xvfb＋WebKitGTK，axe-core 4.14.1，埠 18441～18470，`ROOTMEDICALS_REQUIRE_E2E=1`）全部通過（原有 31＋test_26～30）；Track 1 重跑數字不變（第 9 項）。指令見第 13 項。[verified：本機實跑]
- 先紅後綠的證據（Fix 7，新測試在 7565e53 的 worktree 跑；細節在 commit 訊息）[verified：本機實跑]：
  - r3d H-1（e18fbfe）：`ebm-rag/tests/test_fix7_bleeding_wordings.py` 1484 個子項失敗、13 passed（醫師路徑 `'' is not true`、Medpilot `'yellow' != 'orange'`）；`tests/test_fix5_hard_gate_phrase_table.py` 新加 96 列中 79 列失敗（另外 17 列 1.2 本來就認得）；`tests/test_fix6_green_scope_and_ui.py` 2 failed（新說明文字找不到）；e2e test_26 `'green' == 'orange'`（「Vomiting blood…」）。
  - r3d M-1、L-1、L-2、L-3、L-7（e18fbfe）：e2e test_27「使用者打字時就開了登入框」、test_28 燈號在畫面外、test_30 `'已登出' in '已登出。'`、test_29 `'-' == ''`；浮窗 W5 在 `'RootMedicals EBM 提醒 · GREEN'` 失敗。
  - SAI r4 M-2（SAI commit）：`tests/test_fix7_readme_claims.py` 在改 README 前 3 個都失敗（README:29、118、126 的臨床驗證；README:24、38、52、66、104 的 LocalOCR；README:53 的防止幻覺）。
  - SAI r4 M-1 的範圍紀錄測試 `BleedingRiskScopeRecordTests` 斷言目前的燈號（綠燈與有條件的黃燈），在 7565e53 本來就通過；它不是先紅後綠證據，是範圍紀錄。
- 截圖（Fix 7）：repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix7/`，1280 與 390：醫師頁與 Medpilot 的「Vomiting blood」橘燈、新的綠燈範圍說明、首頁搜尋打字時的提示與按 Enter 後的登入框、Medpilot 回答開頭的燈號、改變決定後、再登入後；`fix7-axe-report.json` 每個狀態 axe-core 4.14.1 都是 0 個 critical／serious，沒有橫向捲動；桌面浮窗 9 個狀態在 `fix7/widget/`（標題沒有燈號代碼）。[verified：本次產生並看過]
- OD-16：run **48993730089**（2177fd5，只改文件）success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）；run **48993993997**（7565e53）同樣結果。推之前的本機測試數只是本機紀錄，以 CI job log 為準（SAI 稽核 r4 L-3）。[verified：`gh run view`、本機實跑]
- run **48992368408**（7d65399，Fix 6 最後一個只改本文件的 commit）success，同樣只有 orjson 那個 failure。[verified：`gh run view`]
- CI（新家，SpadesZ/rootmedicals-a）[verified：`gh api "repos/SpadesZ/rootmedicals-a/actions/runs?branch=claude/commercial-grade-20261211"`（當時的分支名稱）與 `.../runs/<id>/jobs`，Fix 5、Fix 6 agent]：
  - Fix 6：run **48991784804**（67009ce，最後一個改程式或 SAI 的 commit，含 7010b88、0e5a76c、a3d2859）success：16 個 job 中 15 個 success，只有只報告的 pip-audit `llmebm/requirements-scan.txt` failure（orjson，D3、P7）；browser e2e（Chrome，含新的 test_23～25）與 desktop widget（0 skipped 規則）都 success。
  - run **48984758271**（9258461，review c 與 SAI 稽核 r3 審的）success：四組單元測試 × py3.11／3.12、browser e2e（Chrome）、desktop widget、pip-audit × 5 success；pip-audit `llmebm/requirements-scan.txt` failure（orjson，只報告，D3、P7）。
  - Fix 5：run **48983927312**（2a6d9d5，最後一個改程式或 SAI 的 commit）success，job 同下；run 48983048562（62eb1f7，SAI 與文件）failure：只有 browser e2e test_05（網址多了主題頁自己加的 `#slot=...`，測試的時間差），2a6d9d5 修；run **48982531342**（41d5084）success：desktop widget、browser e2e（Chrome）、四組單元測試 × py3.11／3.12 全部 success，pip-audit 只有 orjson 那個照舊 failure（D3、P7）；run **48982160651**（c291d6b）**failure**：llmebm py3.11／py3.12 的新測試 `test_fix5_medpilot_patient_gate.py::...::test_question_text_is_sent_as_case_context` import `main_ebm` 需要 jinja2，CI 沒裝（本機有裝所以沒看到）；41d5084 改成用 AST 取出函式，斷言沒改；其他 job 成功（pip-audit orjson 照舊）。run **48981190686**（5c0ffca）success。
  - run **48976875096**（9e1ed21，review b 與 SAI 稽核 r2 審的）success；run **48972749705**（d66cb58）success（SAI 稽核 r2 M-1：前一版沒列這兩個）。
  - run **48972148212**（c233e0b，本次最後一個程式與文件 commit）：整體 success。desktop widget（PySide6 offscreen, py3.12）、browser e2e（Chrome, py3.12）、ebm-rag／llmxx-server／llmebm／repo-deployment 各 py3.11 與 py3.12、5 個 pip-audit 成功；`pip-audit llmebm/requirements-scan.txt` failure（orjson，只報告，D3、P7）。
  - run **48971637899**（e69fed6）：同上，desktop widget job 第一次跑，25 passed、0 skipped。
  - run 48965391646（fe19b18，Fix 4 最後 HEAD）：success。
  - 之前（reported：Fix 4 agent 與審查報告）：48965188037（8a62021）success；48964658297（528625f）browser e2e test_05 偶發一次，8a62021 修測試的等待（斷言沒改）；48963131633（0bf1cd6，SAI 稽核 r1 用的）success；48957740031（c5a9670，r3a 用的）success。舊家的 run 只當歷史：48953597696（2d28e9c）success。
- 本機（Fix 6，a3d2859 的程式；本機紀錄，以 CI job log 為準）：`tests` 82 passed、1 skipped（沒有 DISPLAY 時 e2e 模組跳過）；`llmxx-server/tests` 151 passed；`llmebm/tests` 141 passed；`ebm-rag/tests` 275 passed；浮窗兩個測試檔與新的靜態測試 `ROOTMEDICALS_REQUIRE_QT=1 QT_QPA_PLATFORM=offscreen` 0 skipped；瀏覽器 e2e（xvfb＋WebKitGTK，axe-core 4.14.1，埠 18410～18499，`ROOTMEDICALS_REQUIRE_E2E=1`）31 passed（原有 28＋test_23～25）。數字只當本機紀錄，CI 以 job log 為準。[verified：Python 3.12，Fix 6 agent]
- 本機（Fix 5，41d5084）：四組 0 failed（`tests` 1 個 skip：沒有 DISPLAY 時 e2e 模組跳過）；浮窗兩個測試檔 0 skipped；瀏覽器 e2e 全部在 xvfb＋WebKitGTK 跑過（埠 18400～18499）。測試數不抄，看 CI job log。指令見第 13 項。[verified]
- 先紅後綠的證據（Fix 6，新測試在 9258461 的 worktree 跑；細節在各 commit 訊息）[verified：本機實跑]：
  - r3c H-1（7010b88）：`ebm-rag/tests/test_fix6_hard_gate_tolerant.py`＋`test_fix6_known_green_scope.py`＋`test_fix5_hard_gate_vocabulary.py` 413 個子項失敗、14 passed：片語表新加的 39 列、審查者探針（醫師路徑 11 個、Medpilot 問題 13 個）、237 個單字母錯字、25 個 OCR 混淆、84 個中文空白寫法、3 個 until／since／except，全部是 `'green' != 'orange'`；`tests/test_fix5_hard_gate_phrase_table.py` 跨服務的新列 `'green' != 'orange'`。範圍紀錄測試（D21 的探針）在 9258461 本來就通過（它斷言綠燈），只有 `test_the_rules_file_states_the_same_scope` 是紅的。
  - r3c M-2（0e5a76c）：`llmxx-server/tests/test_fix6_ocr_full_text.py` 4 failed、1 passed（`extract_fields` 只回 700 字；HIS sidecar 1200 字後的出血不見；OCR 截點後的出血沒抓到；「腦出 血」不是橘燈）。
  - r3c H-1 畫面、r3c M-1、SAI r3 L-5（a3d2859）：`tests/test_fix6_green_scope_and_ui.py` 全部失敗（沒有 `GREEN_SCOPE_NOTE`、沒有 `#greenScopeNote`、Medpilot 沒說明、浮窗仍是舊句、4 個 JSON 框沒有 tabindex、REASONS 有沒有產生者的 `medpilot_question_hard_contraindication`）；e2e test_23 失敗（「Intracranial hemmorhage 3 days ago」綠燈）、test_24 等不到範圍說明、test_25 tabindex 是 None。
  - r3c L-2、SAI r3 的文件類發現：沒有行為改變，沒有紅燈。
- 截圖（Fix 6）：repo 外 `/mnt/project-files/root-review/ux/rootmedicals/fix6/`，1280 與 390 各一張：醫師頁綠燈與範圍說明、醫師頁橘燈（錯字 hemmorhage、中文空白、until）、Medpilot 綠燈與範圍說明、Medpilot 兩個審查者問題橘燈、admin 查詢結果框鍵盤聚焦；另有桌面浮窗綠燈收合與展開。每張都是 axe-core 4.14.1 0 個違規、沒有橫向捲動、沒有 JS 錯誤（同資料夾 `walk-log.txt`）。[verified：本次產生並看過]
- 先紅後綠的證據（Fix 5，新測試對修正前的程式跑；細節在各 commit 訊息）[verified：本機實跑]：
  - H-2：`tests/test_fix5_hard_gate_phrase_table.py` 在 9e1ed21 的規則檔上 61 failed、3 passed；`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py` 62 failed、2 passed；`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py` 65 failed、4 passed（都是 `'green' != 'orange'` 這類燈號錯誤）。
  - C-1：`llmxx-server/tests/test_fix5_full_text_gate.py` 11 failed、5 passed；`ebm-rag/tests/test_fix5_truncated_clinician_source.py` 3 failed、2 passed；`tests/test_fix5_full_text_cross_service.py` 4 failed、3 passed；浮窗 `test_w9_truncated_chart_text_is_marked_in_the_widget` failed；e2e test_20 `green != orange`。
  - H-1：`llmebm/tests/test_fix5_medpilot_patient_gate.py` 6 failed、2 passed（問題不在 `case_context` 裡、沒有 `safety_review`）；e2e test_21 `assert 'green' == 'orange'`，畫面是「✓可參考 Apixaban is recommended…」。
  - M-2：e2e test_22 failed：「#feedbackStatus never contained '已記錄：不採用（病人狀況不同）'」，重新整理後又問採用／不採用。
  - L-2、SAI r2 L-4：補的是缺少的測試，行為本來就對，沒有紅燈（commit 訊息有寫）；它們是鎖定現有行為的測試，不能當 G7 的先紅後綠證據（審查 r3c L-2）。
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
| **Round 3 review c** | 全新 | 9258461 | **78**（有 open High，上限 80） | 0/1/2/5 | H-1 錯字、OCR 空格、OCR 字母混淆讓抗凝綠燈；M-1 admin 查詢結果 axe serious；M-2 OCR 路徑在閘門前截到 700 字 | `root-phases/reviews/rootmedicals-r3c.md`（repo 外）；狀態見第 3 項 |
| **Round 3 review d** | 全新 | 7565e53（改寫後 173934c） | **78**（有 open High，上限 80） | 0/1/2/7 | H-1 常見的出血寫法（Vomiting blood、Dark stools…）綠燈；M-1 首頁搜尋打字跳出登入框；M-2 輸血／Hb 急降不改燈號 | `root-phases/reviews/rootmedicals-r3d.md`（repo 外）；狀態見第 3 項 |
| **Round 3 review e** | 全新 | 9a9f1ed | **72**（有 open High，上限 80） | 0/2/3/3 | H-1 常見出血寫法仍綠燈（第 4 輪）；H-2 抗凝禁忌的其他語序綠燈；M-1 雙重否定；M-2 AF 例行寫法誤報橘燈；M-3 SHA 過期 | `root-phases/reviews/rootmedicals-r3e.md`（repo 外）；狀態見第 3 項 |
| Round 3 review f | — | — | 未開始（OD-19 決定繼續；Fix 9 之後） | — | — | — |

- 治理稽核分數（不算進 OD-08 的產品評分）：

| 輪 | 稽核者 | HEAD | 分數 | C/H/M/L | 主要發現 | 紀錄 |
|---|---|---|---|---|---|---|
| **SAI 稽核 r1** | 全新、唯讀 | 0bf1cd6 | **68** | 0/3/9/6 | H-1 本文件落後；H-2 INV-M1 不足；H-3 浮窗驗收較鬆 | `root-phases/reviews/sai-rootmedicals-r1.md`（repo 外）；狀態見第 3 項 |
| **SAI 稽核 r2** | 全新、唯讀 | 9e1ed21 | **80**（原始 85，High 封頂） | 0/1/2/7 | H-1 詞表缺陷沒列為已知缺陷；M-1 9e1ed21 沒走修訂程序；M-2 OD-15 沒進決定表 | `root-phases/reviews/sai-rootmedicals-r2.md`（repo 外）；狀態見第 3 項 |
| **SAI 稽核 r3** | 全新、唯讀 | 9258461 | **80**（原始 89，High 封頂） | 0/1/1/6 | H-1 沒寫出閘門只管出血類；M-1 Medpilot 提到出血就橘燈 | `root-phases/reviews/sai-rootmedicals-r3.md`（repo 外）；狀態見第 3 項 |
| **SAI 稽核 r4** | 全新、唯讀 | 7565e53（改寫後 173934c） | **92** | 0/0/2/5 | M-1 caution 閘門與出血風險狀態沒寫進 SAI；M-2 README 宣稱臨床驗證與醫師端 LocalOCR | `root-phases/reviews/sai-rootmedicals-r4.md`（repo 外）；狀態見第 3 項 |
| **SAI 稽核 r5** | 全新、唯讀 | 9a9f1ed | **80**（原始 83，High 封頂） | 0/1/2/3 | H-1 改寫後 SHA 與 CI 都不在分支上、改寫沒有紀錄；M-1 OD-17／OD-18 沒進決定表；M-2 硬閘門也因風險字詞橘燈 | `root-phases/reviews/sai-rootmedicals-r5.md`（repo 外）；狀態見第 3 項 |
| SAI 稽核 r6 | — | — | 未開始（OD-19 決定繼續；Fix 9 之後） | — | — | — |

所有分數 [reported：審查報告]。

## 8. 擁有者決定（已核准與待決）

已核准。下表照抄 repo 外 `/mnt/project-files/root-phases/sai/OWNER_DECISIONS.md`（OD-01～OD-14 照 2026-12-12 08:30Z 版；OD-15 由 Fix 5 agent 2026-12-12 照抄同一檔案第 22 行；OD-16 由 OD-16 文件 agent 2026-12-12 照抄同一檔案第 23 行；OD-17、OD-18 由 2026-12-19 文件 agent 照抄同一檔案第 24、25 行；決定欄譯成中文，原話照抄）；引號內是擁有者原話，日期是 UTC。[reported：協調者從擁有者訊息整理；SAI fix agent r1 照抄並核對過檔案內容]〔Fix 9 agent 2026-12-22：OD-19 照抄同一檔案第 26 行（列與原話逐字）〕

| ID | 日期 | 決定 | 擁有者原話 |
|---|---|---|---|
| OD-01 | 2026-12-11 07:52 | 做到商用等級品質；授權與上市之後擁有者提了再說 | 「先不管商不商用 我只是要商用等級 那個之後要商用才說」 |
| OD-02 | 2026-12-11 07:43–07:52 | 定位：類腦分工的 AI 平台，賣可驗證的 AI；Rootmedicals 是醫療旗艦 | 「目前這樣的定位是對的」 |
| OD-03 | 2026-12-11 07:41 | Rootmedicals 放最後 | 「Rootmedicals放最後」 |
| OD-04 | 2026-12-11 07:52 | 分 phase、先訂驗收條件；下一個 phase 連同前面一起再審 | 「要分phase，做完自審一次，這個phase審完通過才接續下一個，下一個做完要連同前面的一起再審一次，驗收條件要訂好」 |
| OD-05 | 2026-12-11 07:52 | 報告與 handoff 放 GitHub；不合併，擁有者先 audit | 「做完要給一份報告與handoff放在GitHub先不合併我來audit一次」 |
| OD-06 | 2026-12-11 07:54 | 雲端工作機可以裝 repo 列出的套件 | 「可以裝」 |
| OD-07 | 2026-12-11 11:37–11:38 | 審查要用全新獨立 agent，不能是做事的那個 | 「如果是用同一個審一定會出現自己同意自己的問題」「開新任務審」 |
| OD-08 | 2026-12-11 12:24 | 打分循環：全新審查者打 100 分制，低於 90 繼續修，超過 90 換另一位全新審查者再審。協調者據此訂的操作規則：完成＝連續兩位不同的全新審查者各 >90 且沒有 Critical／High；每個 repo 最多 5 輪（**門檻與輪數已被 OD-16 取代**：>95、沒有輪數上限） | 「先這邊修完我再送gpt，子代理審完要打分若分數不夠就繼續修，第一個子代理審完超過90分就換下一個子代理繼續審。以此類推」 |
| OD-09 | 2026-12-11 14:33 | 產品從使用者角度驗收：真畫面、直覺、方便、完整，上網參考類似系統 | 「商品類的你要記得要從使用者的角度來看畫面驗收還要看操作模式是否夠直覺夠符合人類夠方便夠全面，類似的參考你自己上網去看哪些系統可以參考哪些資訊」 |
| OD-10 | 2026-12-11 14:33 | 前端驗收和後端一樣重要 | 「不能只有驗收後端功能 前端一樣重要」 |
| OD-11 | 2026-12-11 16:13–16:14 | （ASR，與本 repo 無關）ASR 改到擁有者私人 repo | 「ASR不要改LAVA cowork的 要改我私人的那個」「你到時候自己同步過去 不要保留」 |
| OD-12 | 2026-12-12 07:54 | SAI 單一權威、一份 PROJECT_STATE、改進待辦、否決做法、接手順序、Owner Gate | 全文在 repo 外 `governance-sai-owner-text.md` |
| OD-13 | 2026-12-12 08:29 | 不改任何 LAVA-Cowork repo，只在擁有者私人 SpadesZ repo 工作；搬完後刪 LAVA-Cowork/rootmedicals 的工作分支（main 不動）。**由擁有者在 GitHub 上刪；agent 不得對任何 LAVA-Cowork repo 寫入** | 「都不要改到LAVA cowork群組的都只改我私人那邊」「刪掉」 |
| OD-14 | 2026-12-12 09:09–09:12 | 新家是 SpadesZ/rootmedicals-a，維持公開；擁有者說沒有敏感資料、舊版沒有在網路上跑 | 「先改私人再搬」「先維持公開反正沒有敏感資料」「沒在跑，照樣推」 |
| OD-15 | 2026-12-12 12:30 | (a) 先不管 LAVA-Cowork 的新工作分支，不再提。(b) SAI 的工作通過之後，先向擁有者報告每個系統在 SAI 寫的定位，讓擁有者檢查有沒有偏離原本目標（OD-02），再請擁有者決定是否啟用。(c) 擁有者同意啟用之後，每個做實作與審查的子代理都要對齊有效的 SAI，不得跑偏。（(c) 只在啟用後生效，SAI 第 14 節 A-07；Fix 6 把這一欄從英文改成中文，原話照舊，SAI 稽核 r3 L-2） | 「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」 |
| OD-16 | 2026-12-12 15:04 UTC | 通過門檻提高：程式審查與 SAI 稽核都要連續兩位不同的全新審查者各 > 95，而且沒有 Critical／High（原本 > 90）；91～95 分不再算通過。取消 5 輪上限：繼續修，但某個 repo 連續兩輪沒有任何進步就停下回報。不得降低這個門檻。（ACCEPTANCE_CRITERIA 兩處評分規則與 SAI 第 10 節已照改，SAI A-13；原話核准的是門檻本身，SAI 整體仍待 Owner Gate） | 「改成95分」 |
| OD-17 | 2026-12-14（擁有者在主頻道說，由主頻道的 Claude 轉述） | 推上 GitHub 的東西都不得有 AI 署名：沒有 AI 作者或提交者、沒有 Co-Authored-By、沒有「Generated with Claude Code」。主頻道隨後改寫了四個 repo 工作分支的歷史（檔案樹相同，SHA 全變；本 repo 的對照表 `docs/commercial-grade/SHA_MAP_2026-12-14.md`）。（SAI 第 12 節照錄、第 13 節 PB-12 提議，A-15） | 「以後所有推上GitHub的都不準有Ai署名」 |
| OD-18 | 2026-12-19 12:57 UTC | 檢查每個 commit 的作者與提交者，把任何 AI 身分改成擁有者；把工作分支改名，名稱不再含「claude」（新分支 `commercial-grade-20261211`；舊分支保留到擁有者同意刪除）；然後繼續第 5 輪審查。原話是回答協調者的提議（檢查作者並改分支名稱），被同意的就是這個提議。（SAI 第 12 節照錄，A-15） | 「同意 改完就可以開始你剛剛要做的動作了」 |
| OD-19 | 2026-12-22 05:35 UTC（擁有者在主頻道說，由主頻道的 Claude 轉述） | 第 6 輪暫停後選方案 1：四個系統都繼續修，即使 DTM、ASR 與 Rootmedicals 連續兩輪沒有進步；Rootmedicals 的沒被明確否定的出血字至少給黃燈（預期黃燈會變多）。 | 「Great 那你可以繼續做了 root那邊的」（回答「1 全部繼續修 / 2 只修 Roothinks」，方案 1 是推薦的那個） |

待決：

| # | 問題 | 誰在等 | 標記 |
|---|---|---|---|
| P1 | ~~新家~~：**已決定**，OD-14 | — | [verified：上表原話] |
| P2 | 是否啟用 SAI v0.1.8-proposed（含修訂 A-01～A-18），以及 PB-01（只是決策輔助、不寫回 HIS、不開醫囑）、PB-11（DynaMed）、PB-12（commit／PR 不得有 AI 署名）是否一起核准。〔前一版寫 v0.1.4-proposed（A-01～A-13）是錯的，SAI 稽核 r5 M-1；稽核當時的候選是 v0.1.5-proposed（A-01～A-14），本次改了 SAI 所以是 v0.1.6-proposed；之後版本變了要跟著改〕 | 所有後續工作 | [verified：`docs/SAI.md` 第 0 節，未啟用] |
| P3 | 正式部署（VM 版）是否已上線：OD-14 說舊版「沒在跑」，正式部署未明說 | 部署 | [reported] |
| P4 | **新增（A-18，Fix 10）**：規則 1.5 讓更多寫法變黃燈或橘燈（否認清單後面再寫出血字、中文「血液」、輸血、欄位寫法「X：無、Y」、換行分隔、紅色大便與尿液、瘀青、血塊、BRB、bld；OCR 拆開的中文否定從綠燈變黃燈；只靠 OCR 的畫面不再把讀不懂的字改成「No …」，D34）。全部往嚴，請擁有者確認可以接受。 **（A-17，Fix 9，OD-19）**：病歷有沒被明確否定的出血相關字（血、bleeding、transfused、bruising、HAS-BLED…）現在至少黃燈「需確認」，黃燈會變多；風險字詞（HAS-BLED、bleeding risk、出血風險）從橘燈改成黃燈；「Denies melena or hematochezia」「否認黑便及血便」這種明確否認清單從橘燈改成綠燈；抗凝藥＋禁忌詞任意語序、雙重否定、限時否定現在是橘燈（D30、D31）。REPORT 第 5 節第 9～38 項的臨床與營運行為改變，逐項確認（綠燈更嚴、稽核寫不進去就不給結果、Medpilot 低等級證據照顯示並標示等）。**新增（A-01）**：禁忌規則改成「看不懂的否定與不確定語氣都算有」，所以「排除出血」「需排除顱內出血」「bleeding ruled out」這類寫法現在會變橘燈，比以前更常出現橘燈。**新增（A-08，Fix 5）**：病歷欄位超過畫面長度（S、O、P 360 字，A 260 字）被截短時不再給綠燈（至少黃燈「需確認」）；Medpilot 問題描述有禁忌的病人時是橘燈；詞表加字根後，「hemorrhagic」「hematoma」等字串在任何位置出現都算（例如「nonhemorrhagic stroke」也會變橘燈，往安全的方向錯）。**新增（A-10，Fix 6）**：核心字 1 個編輯距離的錯字、OCR 字母混淆、中文字之間的空白、until／since 之後的出血、「no further／new bleeding」現在都是橘燈；綠燈畫面多一段「綠燈不代表沒有禁忌……只檢查出血與過敏性休克……」的說明。**新增（A-11，SAI 稽核 r3 M-1）**：Medpilot 的問題只要提到出血（包括一般文獻問題，例如「Does apixaban cause less major bleeding than warfarin in AF?」）就是橘燈，訊息說偵測到病人端禁忌，其實問題沒描述病人（D22）；要不要只在問題描述病人時才算、或改訊息，請擁有者一起確認（B-24）。**新增（A-14，Fix 7）**：血字共現、中文部位字＋血、外語出血詞、字中空白與 8 當 b 現在都是橘燈，所以會多出一些往嚴方向的橘燈，例如服鐵劑的人寫「dark stools」；量測字（blood pressure、blood glucose、blood culture）不算。綠燈說明改成分開出血事件與出血風險。**審查 r3d M-2**：輸血、Hb 急降要不要至少黃燈，請擁有者與醫師一起定（B-20）。**新增（A-16，SAI 稽核 r5 M-2、審查 r3e M-2）**：硬閘門比對字、不分事件或風險，病歷寫「HAS-BLED score 1」「Low bleeding risk」「Bleeding precautions explained」「出血風險」這類 AF 抗凝病歷的例行寫法也是橘燈，「Denies melena or hematochezia」「否認黑便及血便」的第二個症狀也算有出血，外語否定（「sin sangrado」「keine Blutung」）不認得；往嚴的方向錯，但會造成警示疲勞（D27）。要不要排除評分名稱與風險敘述、讓 or／及 連接的同類症狀留在否定範圍內，請擁有者與醫師一起確認（B-32；不能讓真正的出血事件變綠燈） | 臨床 | [reported：REPORT 第 5 節；A-01 行為 verified：`ebm-rag/tests/test_sai_r1_contraindication_invariant.py::FailTowardOrangeTests`] |
| P5 | llmebm Master Checklist 的「唯一完成定義」和 ACCEPTANCE_CRITERIA 的關係（SAI OC-05）；在那之前兩者都不得放寬 | — | [proposed] |
| P6 | 燈號 gray 的意思：程式已統一成「無法判讀」，處理中另用 pending；依據是 F8 與 G6（r3a M2），SAI OC-03 已關閉。擁有者如果要別的意思可以推翻 | UX | [proposed] |
| P7 | **2026-12-22 新增（D32）**：Pillow 13.0.0 的 CVE-2026-137940 目前沒有修好的版本（三個需求檔的 pip-audit 只報告 failure）；請擁有者決定是否暫時接受，有修好的版本就升級。是否接受 orjson 漏洞暫時無解（只在掃描用需求檔；r3a L6 延後）。**2026-12-19 更新**：2026-12-14 起 pip-audit 沒有回報（D3，原因 unknown），請擁有者決定要不要把 r3a L6 關閉，或等查出原因再關 | — | [proposed] |
| P8 | confused deputy（REPORT 第 5 節第 24 項）：主題閱讀頁要不要登入 | — | [reported] |
| P9 | UX 速度目標 p50／p95 的數值 | UX | [reported：UX_BENCHMARK 第 4 節] |
| P10 | ICD-10 正式主檔的來源與授權（SAI 第 5 節引用這裡）；目前缺 ICD 時醫師頁說要補什麼（r3a M1），但主檔本身沒有定 | 臨床、資料 | [reported：SAI 第 5 節] |
| P11 | 在 GitHub 上刪 LAVA-Cowork/rootmedicals 的工作分支（OD-13 已同意；agent 不做、這台機器不能做） | 擁有者自己 | [reported：OWNER_DECISIONS] |
| P12 | **啟用前**：向擁有者報告每個系統在 SAI 寫的定位，讓擁有者檢查有沒有偏離原本目標（OD-15 (b)）。Rootmedicals 的定位在 SAI 第 1 節（OD-02 醫療旗艦、EBM 臨床決策輔助） | 擁有者（協調者報告）；P2 的前置步驟 | [verified：OD-15 原話] |
| P13 | 出血片語表（`tests/fixtures/hard_gate_bleeding_phrases.tsv`）與「不在範圍」的項目（數值檢驗值、正確否定的寫法）要不要由臨床醫師審閱與補充（G11 類，B-12、B-21） | 臨床 | [proposed] |
| P14 | **禁忌硬閘門的範圍**（SAI 稽核 r3 H-1、A-10）：閘門只管出血與過敏性休克，懷孕、機械瓣、嚴重腎／肝功能不全、一般藥物過敏、藥物交互作用都不檢查（D21）。請擁有者決定：(a) 這個範圍在啟用前可不可以接受；(b) 綠燈畫面的說明這樣寫可不可以（Fix 7 起：「綠燈不代表沒有禁忌。系統的禁忌檢查只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克；出血風險（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。」；舊文字「只認得常見寫法」審查 r3d 說說得太多）；(c) 要不要請醫師定藥物特定的禁忌規則或改用 HIS 結構化禁忌欄位（B-23，G11 類）；(d) 出血「風險」狀態（D23）要不要進硬閘門或 caution 閘門，caution 閘門要不要不再依賴文獻內容（SAI 稽核 r4 M-1，B-23） | 擁有者、臨床 | [proposed] |
| P15 | **已決定（OD-19，2026-12-22）**：擁有者核准「沒被明確否定的出血字至少黃燈」；Fix 9 實作（SAI INV-M1 (x)）。 〔以下是原來的問題〕**出血類寫法要不要改成結構性規則**（審查 r3e H-1，同一類問題連續第 4 輪）：審查者提議在病人端加「不認得就不給綠燈」的第三層：只要出現出血相關字根（至少 blood、heme、hem[ao]、haem、melan、melen、occult、OB／O.B.（要字界）、guaiac、ooz、transfus、PRBC、spotting、血、岀、止血、黑色＋便）而規則判不出是「明確否定」，就最多黃燈並寫「病歷提到可能的出血字詞，請覆核」；另把審查者的 10 句加進片語表、加性質測試。這會讓黃燈變多（例如量測或一般敘述也會碰到字根），屬臨床行為改變，請擁有者與臨床醫師一起決定要不要做、字根清單與黃燈文字怎麼定；同時決定 H-2（抗凝詞＋禁忌詞同子句不論語序都算硬禁忌，D25、B-30）與 M-1（雙重否定，D26、B-31）的修法。只能讓燈號變嚴，修正要附先紅測試並走 SAI 修訂 | 擁有者、臨床 | [proposed：審查 r3e 的建議] |
| P16 | **已決定（OD-19，2026-12-22）**：繼續修；Fix 9 已做，下一步 review f 與 SAI 稽核 r6。 〔以下是原來的問題〕**Rootmedicals 的修正循環要不要繼續**（OD-16 停止條件 2026-12-19 觸發：程式審查 78 → 78 → 72 連續兩輪沒有進步）：繼續就開 Fix 8（修 D24～D29 與審查 r3e 的其他發現）再請全新審查者；不繼續就把目前狀態當交付，等擁有者 audit。通過門檻 > 95 不變（OD-16，不得降低） | 擁有者 | [verified：OD-16 原話；分數 reported] |
| P17 | 刪舊分支 `claude/commercial-grade-20261211`（遠端指向改寫後的 9378f36，和新分支的歷史相同）；OD-18 說保留到擁有者同意刪除。agent 不刪 | 擁有者 | [verified：`git ls-remote origin`，2026-12-19] |
| P18 | **OD-19 第三層的字根表與排除字**（Fix 9）：字根是寬的（D30），黃燈會變多；要不要請臨床醫師看字根與排除清單（例如 HAS-BLED、輸血、bruising、spotting 要不要黃燈），或改成結構化病史欄位（B-19、B-35）。改動只能讓燈號更嚴或維持，不能讓真正的出血事件變綠 | 擁有者、臨床 | [proposed] |
| P19 | **證據補強發現的兩件事**（`docs/commercial-grade/EVIDENCE.md`「給擁有者」）：① 「否認 A 及 B」（「Denies melena and hematochezia.」「否認黑便及血便。」）現在是綠燈，ConText（Harkema 2009）把 and 當否定的終止詞、會判第二項沒被否定；要不要照 ConText 改成黃燈或橘燈（EV-RM-F10-01）。② 第三層的外語字根德文 blut、韓文 출혈／코피、法文 saign- 這次沒有讀到術語來源；只會讓綠燈變黃燈，依證據規則不自行拿掉；保留或拿掉（EV-RM-F9-01）。程式都沒有改 | 擁有者（①可請臨床醫師） | [verified：EVIDENCE.md，evidence agent 2026-12-22] |

## 9. 研究結果（含負面結果）

- **Track 1 E 組（合成資料，不是臨床驗證；experimental）**：c233e0b 重跑，16 題：燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167；和 2d28e9c、Round 2 的數字相同，Fix 4 的禁忌規則改動沒有改變這組題目的結果。[verified：`run_track1_eval.py --out /tmp/rm_track1_saifix.json --min-light-accuracy 1.0`，SAI fix agent r1]
- **Fix 6 重跑**（規則 1.2 與 OCR 全文，a3d2859 的程式）：rc=0，16 題，燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167，和上面完全相同；寬容比對沒有讓這組題目多出橘燈。SAI 稽核 r3 在 9258461（Fix 5 之後）重跑也相同（SAI 稽核 r3 L-6）。[verified：`python ebm-rag/tools/run_track1_eval.py --out /tmp/fix6-rm-track1.json --min-light-accuracy 1.0`，Fix 6 agent；9258461 的重跑 reported：SAI 稽核 r3]
- **Fix 7 重跑**（規則 1.3，e18fbfe 的程式，17:08Z UTC）：16 題，燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167，和上面完全相同；第二輪比對沒有讓這組題目多出橘燈。另外用第二輪比對單獨掃 repo 內所有 .md／.txt／.json 的文字，沒有新的誤中。[verified：`run_track1_eval.py --out /tmp/fix7-rm-work/track1.json --min-light-accuracy 1.0`]
- **Fix 9 重跑**（規則 1.4，2a3cc15 的程式；SAI 稽核 r6 在 5abb864 跑，Fix 9 agent 自己沒有記錄）：rc=0，16 題，燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167，和 Fix 7 相同。[reported：SAI 稽核 r6 L-2]
- **Fix 10 重跑**（規則 1.5，294e466 的程式，2026-12-22）：`python ebm-rag/tools/run_track1_eval.py --out /tmp/fix10-rm-probe/track1.json --min-light-accuracy 1.0` rc=0，16 題，燈號正確率 1.0、拒答正確率 1.0、拒答率 0.25、綠燈精確率 1.0、引用支持率 0.8333、引用精確率 0.8462、引用召回率 0.9167、拒答召回率 1.0，和上面相同；新的清單、讀法與字根規則沒有讓這組題目多出黃燈或橘燈。[verified：本機實跑]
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
| B-09 | 統一 gray 燈號語意（網頁與桌面浮窗） | Approved for implementation（F8、G6）→ 已實作（0bf1cd6），測試在 CI desktop widget job 跑；review b、review c 都沒有對 gray 提出發現，但兩次都有 High 以上的其他發現，Round 3 還沒通過，所以仍是「已實作，待審」，不是 Implemented and verified。2026-12-19：review d、review e 也沒有對 gray 提出發現，但兩次都有 High，Round 3 沒有通過，循環依 OD-16 停下，所以仍是「已實作，待審」 | SAI OC-03；r3a M2 |
| B-10 | session 撤銷表跨行程（多 worker） | Proposed | REPORT 第 5 節第 22 項 |
| B-11 | 修 confused deputy（主題頁要不要登入） | Deferred（擁有者決定，P8） | REPORT 第 5 節第 24 項 |
| B-12 | 臨床醫師參與的真實評估 | Deferred（G11） | ACCEPTANCE_CRITERIA G11 |
| B-13 | roothinx：做出來或從 compose 移除 | Proposed | 第 6 項 D1 |
| B-14 | 頁面 `lang` 與實際語言一致 | Approved for implementation（U5）→ 部分實作（上傳頁 zh-Hant；/admin 表單仍英文，D13） | UX_BENCHMARK 做法 20；r3a M4 |
| B-15 | Medpilot 只有低等級證據時改成拒答 | Hypothesis（擁有者決定） | REPORT 第 5 節第 33 項 |
| B-16 | 安全閘門**只**讀原文、LLM 改寫只給檢索用（比現在的聯集更嚴） | Proposed。**重新評估（SAI fix r1，因 r3a C1）**：C1 的繞過發生在原文本身，不是改寫，所以 B-16 擋不到 C1；它擋的是另一種風險（改寫把原文沒有的否定帶進來），仍值得做，優先序不變 | 審查 r2 NEW-1「Better」；r3a C1 |
| B-17 | 在 Rootmedicals 做 NOUS Track 1 的 A／B 組（不只 E 組基準） | Deferred（OD-03；先在 Roothinks 做 EXP-PTSC-T1-001） | product blueprint、OWNER_DECISIONS |
| B-18 | 原始病歷安全閘門（NEW-1）與支持規則（NEW-2）的修正 | Approved for implementation → 已實作；r3a 審過找到 C1，Fix 4 修；review b 又找到 C-1（截短）、H-1（Medpilot）、H-2（詞表），Fix 5 修；review c 又找到 H-1（錯字、OCR 空格與字母混淆）與 M-2（OCR 路徑截短），Fix 6 修；review d 又找到 H-1（常見白話寫法），Fix 7 修；review e（2026-12-19）又找到 H-1（別的常見寫法）、H-2（抗凝禁忌的其他語序）與 M-1（雙重否定），沒有修（OD-16 停下，P15、P16）。仍是「已實作，待審」，不是 Implemented and verified | 審查 r2；fix3 報告；r3a |
| B-19 | 禁忌判斷改用 NegEx／ConText 式的斷言分析（觸發詞、終止詞、範圍），或讓 HIS 傳結構化的病史與禁忌欄位，取代關鍵字表 | Proposed（不會讓閘門變鬆：A-01 規定只能把燈號往橘改） | r3a C1「Better」；RJ-11 |
| B-20 | 數值型檢驗值的硬閘門（Hb 急降、血小板很低、INR 過高；審查 r3d M-2 再提：輸血、Hb 急降至少黃燈）與 Medpilot 命中禁忌時改寫答案第一句（D19、D20） | Proposed（臨床門檻要擁有者與醫師定，G11；只能把燈號往嚴改） | 審查 r3b 探針（Fix 5 重跑仍綠燈）；Fix 5 截圖 |
| B-21 | 出血片語表交給臨床醫師審閱與補充；表只增不減 | Deferred（需要醫師，G11；P13） | 審查 r3b H-2、SAI 稽核 r2 H-1 |
| B-22 | 未修的審查發現（Fix 5 backlog）：r3b L-3 管理端 RAG Operations 頁英文與原始 JSON（UX，屬 D13／B-14，整頁翻譯與重排不是小改動）；SAI r2 L-7 的 RJ-06 沒有專門的回歸指令（測試債），其他 RJ 被否決做法當時的數字仍 [unknown]（歷史資料不存在） | Deferred（理由寫在各項） | 審查 r3b L-3、SAI 稽核 r2 L-7 |
| B-23 | **出血以外的禁忌與出血風險狀態**：藥物特定的禁忌規則（懷孕、機械瓣、嚴重腎／肝功能不全與 eGFR／Child-Pugh 門檻、藥物過敏、強效誘導劑與抑制劑交互作用），或由 HIS 傳結構化的禁忌欄位（D21）；**出血風險狀態**（活動性消化性潰瘍、血小板低下、凝血異常、近期大手術、控制不良的高血壓、併用抗血小板劑或抗凝劑）的規則，以及 caution 閘門要不要不再依賴「文獻也提到出血風險」（D23，Fix 7 加） | Proposed（需要醫師定規則與門檻、擁有者核准，G11 類；P14。只能把燈號往嚴改；`ebm-rag/tests/test_fix6_known_green_scope.py` 的 `KnownGreenScopeRecordTests` 與 `BleedingRiskScopeRecordTests` 屆時翻成更嚴的斷言） | SAI 稽核 r3 H-1、SAI 稽核 r4 M-1 |
| B-24 | Medpilot 只在問題描述病人時才算病人端禁忌，或把訊息改成「問題提到出血等高風險情境」（D22） | Proposed（擁有者在 P4 確認；不能讓描述出血病人的問題變綠燈，test_21、test_23 要繼續過） | SAI 稽核 r3 M-1 |
| B-25 | 未修的審查發現（Fix 6 backlog）：r3c L-1 admin Query Tester 的 filters／top_k 和醫師路徑不同（要改查詢介面或從病例紀錄重跑）；r3c L-3 390 寬上傳頁檔案列截斷（D5，要重排版面）；r3c L-4 Medpilot 橘燈第一句（D20、B-20，臨床文字要擁有者與醫師定）；r3c L-5 主題頁與 admin 頁英文（D13、B-14、B-22，整頁翻譯）。都是 Low，不是一兩行的改動 | Deferred（理由寫在各項） | 審查 r3c L-1、L-3、L-4、L-5 |
| B-26 | 稽核雜湊鏈的 head hash 定期記到別處（或每日簽章），讓刪掉尾端幾筆也驗得出來；文件寫明做法（D9；SAI 第 7 節已有 proposed 的「record_hash 定期匯出」） | Proposed（Low；要改兩份 `audit_chain.py` 與部署流程，要擁有者決定記到哪裡，不是一兩行） | 審查 r3d L-4 |
| B-27 | e2e 的上傳擷取：把 lit_pipeline 各步驟寫死的 `ebm-rag/data/working/process/<id>/` 改成跟狀態 API 同一個可設定的根目錄，`tests/e2e/launch_service.py` 指到暫存資料夾，並加「擷取失敗 → 畫面顯示失敗」與「擷取完成」的 e2e（D5） | Deferred（Low；要改 lit_pipeline 多個檔案與 orchestrator，不是一兩行；Fix 7 先把 launch_service.py 開頭改成實情） | 審查 r3d L-5 |
| B-28 | 未修的審查發現（Fix 7 backlog）：r3d L-6 管理後台、主題頁（Follow、Share、No content…）、首頁搜尋提示與上傳失敗訊息是英文（D13、B-14、B-25，整頁翻譯不是一兩行）；r3d M-2 見 B-20（臨床門檻要擁有者與醫師定，G11） ；審查 r3e L-3（2026-12-19）同一類，併入 | Deferred（理由寫在各項） | 審查 r3d L-6、M-2；審查 r3e L-3 |
| B-29 | **已實作，待審（Fix 9，2a3cc15；OD-19）**〔前一版寫 Implemented and verified，違反本項自己的定義，SAI 稽核 r6 M-1；review f 又找到同一類的漏網寫法，Fix 10 已實作，也待審〕。 〔以下是原來的提案〕**出血類寫法的結構性規則**（D24）：病人端文字有出血相關字根、而規則判不出是明確否定時最多黃燈，加片語表列（審查 r3e 的 10 句）與「含字根又沒被明確否定的句子都不是綠燈」的性質測試；「岀」在 `normalize_text` 折成「出」；中文潛血模式允許 `[\s:：-]*` | Proposed（擁有者與醫師決定，P15；只能把燈號往嚴改；要走 SAI 修訂並附先紅測試） | 審查 r3e H-1 |
| B-30 | **已實作，待審（Fix 9）**〔SAI 稽核 r6 M-1 更正〕。 〔以下是原來的提案〕抗凝詞（抗凝（血）（劑）、anticoagula*、DOAC、NOAC、warfarin、heparin）與禁忌詞（禁忌、禁用、不可使用、contraindicat*、CI）在同一子句、不論先後就算硬禁忌，否定規則照舊；片語表與性質測試（兩種語序 × 常見藥名）（D25） | Proposed（P15；只能往嚴） | 審查 r3e H-2 |
| B-31 | **已實作，待審（Fix 9）**〔SAI 稽核 r6 M-1 更正〕。 〔以下是原來的提案〕否定詞前面緊接另一個否定（not、never、no、不是、並非、非、並不是）時視為不否定；命中詞後面同一子句有 in the last、for (only) N、x N (days／hrs)、過去 N、這 N 天時重開範圍（同 until／since）（D26） | Proposed（P15；修的是程式與 INV-M1 (e) 的矛盾，往嚴） | 審查 r3e M-1 |
| B-32 | **已實作，待審（Fix 9）**〔SAI 稽核 r6 M-1 更正；SAI 稽核 r6 H-1 證明否認清單規則讓真正的出血事件變綠，Fix 10 已改（D33），也待審〕：HAS-BLED 與風險字詞改走第三層黃燈，否認清單綠燈。 〔以下是原來的提案〕誤報橘燈的處理（D27）：HAS-BLED／HASBLED 當量表名稱、bleeding risk／precautions／score／diathesis assessment 這類「風險／評估」用語不進硬閘門（可進 caution）；否定範圍內 or／and／及／或 連接的同類症狀留在範圍內；外語否定詞要不要認 | Proposed（P4；只能經 SAI 修訂，不能讓真正的出血事件變綠燈，test_12、test_26 與片語表要繼續過） | 審查 r3e M-2、SAI 稽核 r5 M-2 |
| B-33 | **已實作，待審（Fix 9）**〔SAI 稽核 r6 M-1 更正〕。 〔以下是原來的提案〕Medpilot 面板按 Esc 關閉，焦點還給 `medpilot-fab`（D28） | Proposed（Low，一兩行；循環停下所以沒修，P16） | 審查 r3e L-1 |
| B-34 | **已實作，待審（Fix 9）**〔SAI 稽核 r6 M-1 更正〕。 〔以下是原來的提案〕醫師頁顯示工作站的顯示名稱，主金鑰顯示「系統測試」或不在醫師頁顯示（D29） | Proposed（Low；循環停下所以沒修，P16） | 審查 r3e L-2 |
| B-35 | OD-19 第三層的字根與排除清單請臨床醫師審閱（D30、P18）；表只增不減（只能讓燈號更嚴或維持） | Deferred（需要醫師，G11） | Fix 9 |
| B-36 | 未修的審查發現（Fix 9 backlog）：r3e L-3 llmebm 首頁、主題頁、ebm-rag Admin 仍以英文為主（UX 一致性，F8／U4；整頁翻譯與重排不是一兩行的修改，和 B-14、B-28 一起做） | Proposed（Low） | 審查 r3e L-3 |
| B-37 | 管理頁黃燈原因寫出是哪一關（把未知原因代碼對照成白話）、非 dev 環境不顯示 demo 勾選框（D36） | Proposed（Low；要改三份 `rm_ui.js` 的原因對照與 `ebm-rag/app/template/admin.html` 的環境旗標，不是一兩行） | 審查 r3f L-2 |
| B-38 | 截圖腳本 05 主題頁那一步改成等畫面狀態而不是網址，讓整套截圖能一次跑完（D37） | Proposed（Low） | Fix 10 |
| B-39 | 照顧者常用語言（越南文、印尼文、泰文、俄文…）的出血字要不要加進第三層與片語表；數值與影像描述要不要讀（D35、P18；要醫師與擁有者決定） | Deferred（需要醫師，G11） | 審查 r3f「其他觀察」 |
| B-40 | 規則檔裡最長的幾個正規表示式（`_ANTICOAG`、`_CONTRA`、`紅色尿液`、`red urine`）拆成具名的小片段，讓人比較好讀（EVIDENCE.md「可讀性檢查」）；要逐一證明行為不變（片語表、性質測試、兩份檔案相同） | Proposed（Low，只改可讀性；這次只加了指到 EVIDENCE 段落的註解，沒拆，避免大 diff） | 證據補強 |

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

**RJ-12 禁忌閘門讀截短後的顯示文字**（Fix 6 補記，SAI 稽核 r3 L-3）
- 版本與環境：9e1ed21；llmxx-server `clinical_mapper.py` 把 S、O、P 截到 360 字、A 截到 260 字，閘門讀的是截短後的欄位；Python 3.12、假 LLM。
- 原假說：畫面用的截短欄位就夠閘門用，出血字樣通常在前段。
- 評估條件：Round 3 review b C-1 的探針（出血寫在第 360 字以後）；`llmxx-server/tests/test_fix5_full_text_gate.py`。
- 基準：同一段出血寫在前段時是橘燈。
- 結果：截點後的出血是綠燈、`evidence_backed=true`；Fix 5 的新測試在 9e1ed21 上 `test_fix5_full_text_gate.py` 11 failed、`ebm-rag/tests/test_fix5_truncated_clinician_source.py` 3 failed、`tests/test_fix5_full_text_cross_service.py` 4 failed（第 7 項）。
- 否決理由：Critical；顯示用的截短不能決定安全閘門看到什麼。Fix 5（5c0ffca）改成閘門讀全文、截短就不給綠燈；Fix 6（0e5a76c）把 OCR 路徑在閘門前的 700 字截短也拿掉（審查 r3c M-2）。
- 剩下的不確定：其他還沒找到的前處理也可能在閘門前截字；目前已知的 OCR 與結構化 intake 兩條路都有測試。
- 重新評估條件：無；顯示可以截，閘門一律讀全文。
[reported：審查 r3b C-1 的探針；先紅結果與修正 verified：Fix 5 agent 的先紅後綠（第 7 項）、`git show --stat 5c0ffca 0e5a76c`]

**RJ-13 Medpilot 只看文獻、不看問題裡描述的病人**（Fix 6 補記，SAI 稽核 r3 L-3）
- 版本與環境：9e1ed21；llmebm `_post_medpilot_query` 送空的 `case_context`。
- 原假說：Medpilot 是文獻問答，不需要病人端閘門。
- 評估條件：Round 3 review b H-1：問題寫「上週腦溢血」的病人要不要開 apixaban。
- 基準：同一位病人走醫師路徑是橘燈。
- 結果：Medpilot 綠燈「✓可參考 Apixaban is recommended…」；`llmebm/tests/test_fix5_medpilot_patient_gate.py` 在 9e1ed21 上 6 failed、e2e test_21 `'green' == 'orange'`（第 7 項）。
- 否決理由：High；醫師會把問題當病人問。Fix 5（197f5b8）把問題送進 `case_context.medpilot_question`。
- 剩下的不確定：現在反過來，一般文獻問題提到出血也會橘燈（D22、B-24）。
- 重新評估條件：只有在能可靠分辨「問題在描述病人」與「一般文獻問題」時，才能縮小範圍；描述出血病人的問題永遠不能變綠燈。
[reported：審查 r3b H-1 的探針；先紅結果與修正 verified：Fix 5 agent（第 7 項）、`git show --stat 197f5b8`]

**RJ-14 只有關鍵字、沒有字根與字元折疊的出血詞表**（Fix 6 補記，SAI 稽核 r3 L-3）
- 版本與環境：9e1ed21；`contraindication-rules/1.0`。
- 原假說：列出常見關鍵字就夠了。
- 評估條件：Round 3 review b H-2 的探針（柏油便、tarry stool、coffee-ground emesis、腦溢血、hemoptysis、西里爾字母開頭的 Мelena、中間夾軟連字號的 bleed­ing）。
- 基準：詞表內的寫法是橘燈。
- 結果：探針全部綠燈；片語表測試在 9e1ed21 上 `tests/test_fix5_hard_gate_phrase_table.py` 61 failed、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py` 62 failed、`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py` 65 failed（第 7 項）。
- 否決理由：High；Fix 5（33e8f1b）加字根、去掉看不見的字元、換掉外觀相同的字母，片語表只增不減。
- 剩下的不確定：見 RJ-15 與 D19。
- 重新評估條件：無；詞表只能加。
[reported：審查 r3b H-2 的探針；先紅結果與修正 verified：Fix 5 agent（第 7 項）、`git show --stat 33e8f1b`]

**RJ-15 只做精確比對、不容許錯字與 OCR 雜訊**（Fix 6）
- 版本與環境：9258461；`contraindication-rules/1.1`（字根＋折疊，但每個字要一字不差；否定範圍會跨過 until／since）。
- 原假說：字根加上字元折疊就能涵蓋實際寫法。
- 評估條件：Round 3 review c H-1 的探針（hemmorhage、hemorhage、bleding、melana、「腦 出 血」、bIeeding、bleeiing、anaphylactic reaction to apixaban、無法止血、「no history of GI bleeding until yesterday」），醫師路徑與 Medpilot 都跑。
- 基準：同一句拼對、沒有空白時是橘燈。
- 結果：全部綠燈、`evidence_backed=true`；Fix 6 的新測試在 9258461 上 413 個子項失敗（第 7 項）。
- 否決理由：High；醫師打字錯一個字母、OCR 把字拆開或認錯字形是常態。Fix 6（7010b88）加寬容版本、1 個編輯距離與 OCR 混淆、until 結束否定。
- 剩下的不確定：2 個以上的錯字、詞表外的同義詞與縮寫仍抓不到；寬容比對可能讓少數真實英文字誤中（往橘燈錯，已有排除清單與全 repo 單字掃描）。仍是詞表，不是臨床斷言解析（B-19）。
- 重新評估條件：改用 B-19 的斷言分析或 HIS 結構化欄位時，拿片語表（Fix 6 時 128 列，Fix 7 起 224 列）與 `ebm-rag/tests/test_fix6_hard_gate_tolerant.py` 當回歸測試，只能把燈號往橘改。
[reported：審查 r3c H-1 的探針；先紅結果與修正 verified：Fix 6 agent（第 7 項）、`git show --stat 7010b88`]

**RJ-16 只認核心字與字根，不認白話的出血寫法與其他語言**（Fix 7）
- 版本與環境：7565e53；`contraindication-rules/1.2`（字根、折疊、1 個編輯距離與 OCR 混淆，但詞表以「出血／hemorrhage／bleeding」這類核心字為主）；Python 3.12、假 LLM。
- 原假說：核心字加錯字容忍就涵蓋醫師實際的寫法。
- 評估條件：Round 3 review d H-1 的探針（Vomiting blood、Coughing up blood、Bright red blood from rectum、Dark stools、Bloody emesis、blood in stool、8leeding、blee ding、尿血、黑色便、其他語言的出血詞），醫師路徑與 Medpilot 都跑。
- 基準：同一位病人寫「hematemesis」「melena」時是橘燈。
- 結果：探針全部綠燈＋`evidence_backed=true`（Medpilot 是黃燈或綠燈）；Fix 7 的新測試在 7565e53 上 1484 個子項失敗、片語表新 96 列有 79 列失敗（第 7 項）。
- 否決理由：High；醫師與病人最常用的是白話寫法。Fix 7（e18fbfe）加第二輪比對（血字共現、中文部位字＋血、外語、字中空白、8 當 b），只在 1.2 找不到時才跑，1.2 的結果不變。
- 剩下的不確定：詞表外的白話寫法與其他語言、數值檢驗值、出血風險狀態（D19、D23）；第二輪可能讓少數非出血的寫法變橘燈（例如服鐵劑的 dark stools，往橘燈錯，P4）。仍是詞表，不是臨床斷言解析（B-19）。
- 重新評估條件：改用 B-19 的斷言分析或 HIS 結構化欄位時，拿片語表 224 列與 `ebm-rag/tests/test_fix7_bleeding_wordings.py` 當回歸測試，只能把燈號往橘改。
[reported：審查 r3d H-1 的探針；先紅結果與修正 verified：本機實跑（第 7 項）、`git show --stat e18fbfe`]

**RJ-17 否認清單：同一組裡有一個連接詞，就把所有逗號都當清單，成員之間也允許修飾語**（Fix 10 補記，SAI 稽核 r6 H-1、L-3）
- 版本與環境：2a3cc15（Fix 9）／5abb864；`contraindication-rules/1.4` 的 `_LIST_JOINT`、`_joint_kind`、`_negation_flags`；Python 3.12、假 LLM。
- 原假說：用 or／and／、 連起來的出血字是同一個否認清單；只要同一組裡有連接詞，逗號也是清單的一部分；成員之間的修飾語（active、rectal、gi…）和否定範圍的白名單一樣可以跨過。目的是讓 AF 病歷常見的「Denies melena or hematochezia」不再誤報橘燈（review e M-2）。
- 評估條件：審查 r3e 的否認清單句子（「Denies melena or hematochezia.」「否認黑便及血便。」「denies hematemesis, melena, or hematochezia」）要綠燈，「no melena, active bleeding from the stoma」要橘燈。
- 基準：在 9870c97（Fix 9 之前），否認清單的第二個字以後都不算被否定（橘燈），否認清單後面的真正出血事件也是橘燈；review e 的 24 個寫法（D24～D27）。
- 結果：明確的否認清單變綠燈（目標達成），但 SAI 稽核 r6 找到「No hematemesis or melena, active bleeding from the stoma」「denies melena or hematochezia, rectal bleeding today」「…, ICH last week」「…, GI bleed 2 days ago」「…, coffee-ground emesis today」「denies melena or hematochezia and ICH last week」等真正的出血事件在 5abb864 是綠燈（在 9870c97 是橘燈）；審查 r3f 找到「No hematuria and active rectal bleeding」綠燈。Fix 9 的測試只測了一個字加逗號的句子，沒測兩個字以上的清單。
- 否決理由：High，醫療安全；放寬了已啟用的 INV-M1。Fix 10（294e466）改成 `_list_members`：成員之間只能是連接詞、逗號或「、」，逗號只在最後一個連接詞之前，「、」不能在連接詞之後，不混用 or 與 and，成員不能以修飾語開頭（SAI INV-M1 (y) ①）。
- 剩下的不確定：最後一個成員後面的時間字不重開範圍（「Denies melena or hematochezia today」仍是綠燈）；只用 and 連起來、後面再用 and 接一個沒有修飾語的出血字（「No melena and hematochezia and ICH」）仍算清單；仍是詞表與字根規則，不是臨床斷言解析（B-19）。
- 重新評估條件：改用斷言解析（B-19）或 HIS 結構化欄位時，拿 `ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests` 的性質測試與片語表 HG-250～HG-261 當回歸測試，只能讓燈號更嚴。
[reported：SAI 稽核 r6 H-1、審查 r3f M-2；修前修後的燈號 verified：本機實跑（第 7 項）]

## 12. 重新評估被否決做法的條件

- 只有在**新的假說或條件改變**時才重做（模型能力、相依套件、硬體、價格、證據改變）；不能沒有新理由就重跑失敗實驗。
- 各筆的具體條件在第 11 項每筆的「重新評估條件」。
- 歷史否決不代表技術永遠較差。

## 13. 交接資訊（新 agent 從這裡開始）


**對齊有效 SAI（提議，2026-12-12，等 Owner Gate；SAI 修訂 A-07，依據 OD-15 (c)）**：擁有者核准啟用本 SAI 之後，每一個做實作或審查的代理（含子代理、修正者、審查者）都要先照本項下面的接手順序讀**有效的** SAI，再開始工作，工作內容要對齊它。發現程式、文件、測試或任務說明和有效 SAI 不一致時，只能二選一：當成缺陷修正（附先紅的測試），或寫成提議的 SAI 修訂交給擁有者；**不得默默改變行為或規格**，也不得放寬條件。啟用前，這條規則和本 SAI 一樣只是提議。擁有者原話（2026-12-12 12:30）：「我同意啟用後其他子代理要對齊sai不要跑偏」。

接手順序（擁有者規則第 6 節）：
1. 讀 `docs/SAI.md`（第 1 項寫的現行候選版本，候選，未啟用；SAI 稽核 r6 L-1：不在這裡寫版本號，免得每版都要改）與它引用的 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`。
2. 讀本文件。
3. 確認分支與 SHA：`git fetch origin && git rev-parse origin/commercial-grade-20261211`，和第 2 項的記錄比對（最後一個改程式或 SAI 的 commit，加上列出的只改文件的 commit）；不同就回報並用證據更新本文件。查 SAI 的 SHA 要完整歷史（第 1 項）。`git remote -v` 要指向 SpadesZ/rootmedicals-a。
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
- CI：`.github/workflows/ci.yml`（單元測試 3.11／3.12、桌面浮窗 PySide6 offscreen、browser e2e、pip-audit）。查結果：`gh run list --repo SpadesZ/rootmedicals-a --branch commercial-grade-20261211`，再 `gh run view <id> --repo SpadesZ/rootmedicals-a --json conclusion,headSha,jobs`。
- 證據在哪：CI run（第 7 項）；審查與 fix 報告在 repo 外 `/mnt/project-files/root-phases/`；截圖在 repo 外 `/mnt/project-files/root-review/ux/rootmedicals/`；條件與 UX 文件在 `docs/commercial-grade/`（桌面浮窗是 `UX_TASKS.md` T9 與 W1～W7）。
- 環境變數與部署：`env-profiles/README.md`、`docs/commercial-grade/HANDOFF.md` 第 4 節。
- 瀏覽器 e2e 的埠可以用 `ROOTMEDICALS_E2E_PORT_RANGE=低-高`（例如 `18410-18499`）限制在指定範圍（`tests/e2e/harness.py`，Fix 6）。
- 規則提醒：不合併、不推 main、不開 PR、不 force push（唯一的例外是 2026-12-14 主頻道依擁有者規則 OD-17 為了拿掉 AI 署名改寫歷史並強制推送，擁有者授權；之後照舊不准）；commit 與 PR 不得有 AI 署名，作者與提交者都要是擁有者帳號（OD-17、SAI PB-12）；不對任何 LAVA-Cowork repo 寫入（OD-13）；不放病歷、金鑰；新模型欄位要加白名單與測試；共用檔案（service_auth、auth_fetch、body_limit、audit_chain、contraindication_rules，清單在 SAI 第 3 節）要一起改；SAI 只能加 proposed 修訂，啟用只有擁有者能做。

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

本表右欄是 2026-12-12 搬移後的 SHA，2026-12-14 又被改寫（ca4cefa→adbb48d、ef554b4→c4748c2、7744e10→d713114、ba2120f→7e5e59a、cb22dba→1ad1512、fc888ba→8ed54ac、66d961f→9d0c56a）；完整的改寫前→改寫後對照看 `docs/commercial-grade/SHA_MAP_2026-12-14.md`。[verified：tree 比對，2026-12-19]

## 14. 最後驗證時間

- **2026-12-22（UTC），evidence agent（證據補強）**，在 `commercial-grade-20261211`（SpadesZ/rootmedicals-a），基於 8e41e0d。新 `docs/commercial-grade/EVIDENCE.md`（17 段、來源 S01～S61，每個來源都是這次讀過的頁面）、SAI v0.1.9-proposed（A-19）、規則檔與三個檔案只加註解（`git diff` 只有 `# 證據：…` 行；兩份規則檔 sha256 相同）。驗證內容：本機四組單元測試加註解前後都通過（數字見第 7 項）；commit bf4d76c，CI run 51054436988 整體 success（13 success、3 個只報告的 pip-audit failure，D32）；之後只多一個補這些紀錄的本文件 commit。[verified：本機實跑；`gh api .../runs/51054436988/jobs`]
- **2026-12-22 07:55Z 左右（UTC）**，Fix 10 agent，在 `commercial-grade-20261211`（SpadesZ/rootmedicals-a），基於 5abb864。程式 commit 294e466（CI run 51002853135 整體 success：13 success、3 個只報告的 pip-audit failure，D32）；SAI commit 65d49c5（v0.1.8-proposed，A-18），CI run 51003923214 整體 success（13 success、3 個只報告的 pip-audit failure，D32）；之後只多一個補這些紀錄的本文件 commit。驗證內容：本機四組單元測試、浮窗 27 passed 0 skipped、瀏覽器 e2e 40 passed（xvfb＋WebKitGTK，axe-core 4.14.1）、新測試在 5abb864 的先紅證據（第 7 項）、Track 1 重跑（第 9 項）、`apply_traffic_light` 探針、Fix 10 截圖（第 7 項）。[verified：本次]
- **2026-12-22 06:15Z 左右（UTC）**，Fix 9 agent，在 `commercial-grade-20261211`（SpadesZ/rootmedicals-a），基於 9870c97。程式 commit 2a3cc15、SAI commit 4da1e1f（v0.1.7-proposed，A-17），CI run 50987394362 整體 success（13 success、3 個只報告的 pip-audit failure，D32）；之後只多一個補這些紀錄的本文件 commit。驗證內容：本機四組單元測試、浮窗測試（0 skipped）、瀏覽器 e2e 38 個（xvfb＋WebKitGTK，axe-core 4.14.1）、新測試在 9870c97 的先紅證據、80 張截圖（1280／390）、兩份規則檔 sha256 相同、三份 rm_ui.js 相同、推之前的 AI 署名檢查與秘密掃描。[verified]
- **2026-12-19 13:53Z 左右（UTC）**，2026-12-19 文件 agent（本次），在 `commercial-grade-20261211`（SpadesZ/rootmedicals-a），基於 9a9f1ed（CI run 50491446161 16/16 success）。只改文件：SAI v0.1.6-proposed（A-15、A-16）、本文件第 1～8、10、13、14 項、ACCEPTANCE_CRITERIA G1 的註記、`docs/commercial-grade/SHA_MAP_2026-12-14.md`、REPORT、HANDOFF；程式沒改。驗證內容：文件提到的每個 SHA 都查過（51 列改寫前→改寫後用 `git rev-parse <sha>^{tree}` 比對相等、新 SHA 都是 HEAD 的祖先；45 個舊家 commit 沒有對應）；CI run 49291366240、50490287335、50491446161 的每個 job（`gh api`）；SAI 稽核 r5 M-2、L-3 與審查 r3e H-1、H-2、M-1、M-2 的探針用 `contraindication_rules.find_unnegated`／`has_unnegated`／`find_hard_flag` 在 9a9f1ed 重跑（只讀程式，沒改）；OD-17、OD-18 照抄自 repo 外 `OWNER_DECISIONS.md` 第 24、25 行；推之前本機四組單元測試（Python 3.12）；`git log origin/main..HEAD` 的作者、提交者與訊息沒有 AI 署名；公開 repo 的秘密掃描。最後一個改程式或 SAI 的 commit 是 cbf755b（13:53:12Z 推上），CI run 50495478821 16/16 success；之後只多一個補這些紀錄的本文件 commit。附記：照 SAI PB-12 的檢查指令掃 cbf755b 的 commit 訊息，會命中訊息裡描述規則用的「Co-Authored-By」字樣與舊分支名稱；它們是規則說明與分支名稱，不是署名，作者與提交者都是 SpadesZ；已推上的 commit 不能改（不 force push），之後的 commit 訊息避開這些字。[verified]
- 2026-12-19 13:00Z 左右（UTC），改名 agent（歷史）：檢查 108 個 commit 的作者與提交者都是擁有者帳號、訊息沒有 AI 署名；開新分支 `commercial-grade-20261211`（從改寫後的 9378f36）；commit 775a491（CI run 50490287335 16/16 success）與 9a9f1ed（CI run 50491446161 16/16 success）。前一版只把這段寫在本文件開頭，沒有寫進本項（SAI 稽核 r5 H-1）。[reported：本文件開頭與 commit 訊息；CI verified：2026-12-19 文件 agent `gh api`]
- 2026-12-12 17:35Z 左右（UTC），Fix 7 agent（歷史；SHA 是改寫前的），在 `claude/commercial-grade-20261211`（當時的分支名稱；SpadesZ/rootmedicals-a），基於 7565e53。最後一個改程式或 SAI 的 commit 是 e3f5fbb（前面是程式 commit e18fbfe），CI run 49003904214 success（17:27:57Z 建立、17:30:28Z 結束）；之後只多一個補這些紀錄的本文件 commit。驗證內容：本機四組單元測試、浮窗測試（0 skipped）、瀏覽器 e2e（xvfb＋WebKitGTK，含 test_26～30）、新測試在 7565e53 的先紅後綠、審查 r3d 的全部探針與 SAI r4 的出血風險探針、Track 1 重跑（17:08Z）、Fix 7 截圖與 axe-core 4.14.1、OD-16 在 SAI 第 10、12 節與 ACCEPTANCE_CRITERIA 都還在（> 95，沒有降低）。[verified]
- 2026-12-12 15:50Z 左右（UTC），OD-16 文件 agent（歷史），在 `claude/commercial-grade-20261211`（當時的分支名稱；SpadesZ/rootmedicals-a），基於 7d65399（CI run 48992368408 success，15:35:51Z 建立）。只改文件：SAI v0.1.4-proposed（A-13）、ACCEPTANCE_CRITERIA 兩處評分規則、本文件第 1、2、4、5、7、8、13、14 項；程式沒改。最後一個改程式或 SAI 的 commit **2177fd5**（CI run 48993730089 success，15:49:20Z 建立、15:51:24Z 結束）。驗證內容：OD-16 列照抄自 repo 外 `OWNER_DECISIONS.md` 第 23 行；全 repo 搜尋「> 90／>90／低於 90／超過 90」等門檻寫法都已改成 > 95 或標成已取代（OD-08 的歷史列保留並註明被 OD-16 取代）；推之前本機四組單元測試（Python 3.12，第 7 項）；CI run 48993730089 的每個 job（`gh run view`）。之後只多一個補這些紀錄的本文件 commit。[verified]
- 2026-12-12 15:36Z 左右（UTC），Fix 6 agent（歷史），在 `claude/commercial-grade-20261211`（當時的分支名稱；SpadesZ/rootmedicals-a），最後一個改程式或 SAI 的 commit 67009ce（CI run 48991784804 success，15:30:12Z 建立）。驗證內容：本機四組測試、浮窗兩個測試檔（0 skipped）、瀏覽器 e2e 31 個（xvfb＋WebKitGTK）、新測試在 9258461 的先紅後綠、審查者 r3c 的全部探針與 SAI r3 的範圍探針、Track 1 重跑（15:26Z）、Fix 6 截圖與 axe-core 4.14.1、CI run 48984758271 與 48991784804 的每個 job（`gh api`）、SAI 與本文件的 file::test 引用都存在（自寫檢查腳本）。[verified]
- 2026-12-12 14:20Z 左右（UTC），Fix 5 agent（歷史）：最後一個改程式或 SAI 的 commit 2a6d9d5（CI run 48983927312 success），紀錄在 9258461（14:19:46Z）；前一版寫 14:05Z，早於它聲稱驗證過的 2a6d9d5（14:11:20Z），SAI 稽核 r3 L-2。[reported：SAI 稽核 r3 讀 `git log`]
- 2026-12-12 12:10Z 左右（UTC），SAI fix agent r1（歷史），程式與文件 HEAD c233e0b；9e1ed21（12:56Z）之後到 Fix 5 之前沒有驗證紀錄（SAI 稽核 r2 M-1）。[reported]
- 2026-12-12，Round 3 Fix 4 agent（歷史）：本機四組測試與瀏覽器 e2e（WebKitGTK）、CI run 48965188037、Fix 4 截圖。[reported]
- 2026-12-12 09:20Z 左右，SAI agent（歷史，v0.1.0；當時在它自己的本地分支，基於舊家 2d28e9c）：本機四組測試、Track 1 重跑、舊家 CI run 48953597696。[reported]
