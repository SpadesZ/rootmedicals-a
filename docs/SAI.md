# Rootmedicals SAI（單一權威規格）

> **版本 v0.1.9-proposed（2026-12-22，證據補強：記錄擁有者的證據規則與 `docs/commercial-grade/EVIDENCE.md`，只改流程文字，不改燈號規則；前一版 v0.1.8-proposed、v0.1.7-proposed、v0.1.6-proposed、v0.1.5-proposed、v0.1.4-proposed、v0.1.3-proposed、v0.1.2-proposed、v0.1.1-proposed、v0.1.0-proposed 同樣未啟用）。狀態：PROPOSED，尚未啟用，等待 Owner Gate。**
> v0.1.1 改了什麼看第 18 節 A-01～A-06；v0.1.2 新增 A-07（對齊有效 SAI 的規則）、A-08（INV-M1 可量測條件與實際範圍）、A-09（事實更正與 OD-15）；v0.1.3 新增 A-10（禁忌硬閘門只管出血與過敏性休克、寬容比對、OCR 全文、綠燈畫面寫出範圍）、A-11（Medpilot 閘門的實際行為）、A-12（事實更正：v0.1.0 的最後文字、保存期限可設定、拿掉沒有產生者的原因代碼）；v0.1.4 新增 A-13（通過門檻從 > 90 收緊到 > 95，程式審查與 SAI 稽核都適用；取消 5 輪上限，改成連續兩輪沒有進步就停下回報；依 OD-16）；v0.1.5 新增 A-14（INV-M1：規則 1.3、完整的字面詞與旗標、混淆字母表、caution 閘門與觸發條件、出血「風險」狀態不在範圍、新的綠燈說明；第 1 節分開標狀態；第 8 節只留順序規則；PB-07 改 proposed；README 衝突 OC-07）；v0.1.6 新增 A-15（2026-12-14 歷史改寫與 2026-12-19 分支改名的勘誤、第 0 節改用改寫後的 SHA、照錄 OD-17／OD-18、禁止行為 PB-12：commit／PR 不得有 AI 署名）、A-16（INV-M1 再寫清楚：風險字詞與外語否定也是橘燈、旗標最多 8 層、caution 閘門的容錯、程式與本不變量不符的已知缺陷）；v0.1.7 新增 A-17（照錄 OD-19；INV-M1 加第三層「沒被明確否定的出血相關字至少黃燈」、規則 1.4（review e 的出血寫法、抗凝禁忌任意語序、雙重否定與限時否定、否定清單、風險用語改走黃燈）、綠燈與黃燈畫面文字；(w) 的已知缺陷改成已修）；v0.1.8 新增 A-18（INV-M1 (y)：否定清單收緊、中文「血液」與輸血、第三層要每個讀法都被否定、換行是欄位界線、顏色／血塊／縮寫、OCR 替換表不改否定詞、綠燈說明只說字根表；(a) 與 (x) ①⑥⑧⑨ 標已取代或更正）；v0.1.9 新增 A-19（擁有者的證據規則：每個修正在 `docs/commercial-grade/EVIDENCE.md` 有來源與論證，醫療與安全項目至少 3 個獨立來源；審查者要檢查；只會更嚴）。
> **SHA 注意**：2026-12-14 工作分支的歷史為了拿掉 AI 署名被改寫（樹相同、SHA 全變，OD-17）；本文件歷史段落與修訂紀錄裡的 SHA 多半是改寫前的，換算看 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（A-15）。
> 本文件是 Rootmedicals 的 SAI 候選版。擁有者核准並在下方登錄表啟用之前，它**不改變任何現行約束**：
> 現行有約束力的是 `docs/commercial-grade/ACCEPTANCE_CRITERIA.md`（Round 1～3）與擁有者決定（第 12 節）。
> 動態現況（分支、SHA、測試、審查分數、阻礙）一律看 repo 根目錄的 `PROJECT_STATE.md`，本文件不放會變動的數字。
> 程式碼的家：擁有者 2026-12-12 已決定為 **SpadesZ/rootmedicals-a**（見 PROJECT_STATE.md 第 2 項與 OC-01）。〔2026-12-12 Round 3 Fix 4 更正事實，原句說「等擁有者決定」〕

## 0. 啟用登錄表（本 repo 唯一的版本機制）

| SAI 版本 | 檔案 | 狀態 | 擁有者核准 | 啟用時間 | 規格 SHA |
|---|---|---|---|---|---|
| v0.1.0-proposed | `docs/SAI.md` | proposed（已被 v0.1.1-proposed 取代，從未啟用） | 未核准 | — | 首版 `8ed54acf9941c115fef420266a44442a30bab964`（改寫前 `fc888ba673458ddf4ed9187eff6753f5da617d16`，舊家 84e2999）；這一版的最後文字是 `d30cdfe0a9c68378c2c6d4516855a771d402498d`（改寫前 `b83767942a96a019d8f9478ab4e19baeda6050d4`；fdb2690（改寫前 c5a9670）、d30cdfe 兩次事實更正沒有改版本號，A-12 補記，審查 SAI r3 L-1）〔A-15：SHA 換成 2026-12-14 改寫後的，見 SHA_MAP〕 |
| v0.1.1-proposed | `docs/SAI.md` | proposed（已被 v0.1.2-proposed 取代，從未啟用） | 未核准 | — | `0b8db84956ef8ae457d460467ab3bbefd5dd02fa`（改寫前 `9e1ed21fdcd2d54d6ea5b20644fa1b9bc29cc622`；這一版的最後文字；A-01～A-06 在 e2be4e8（改寫前 0750bae），0b8db84 加了第 14 節「對齊有效 SAI」段落，補記為 A-07） |
| v0.1.2-proposed | `docs/SAI.md` | proposed（已被 v0.1.3-proposed 取代，從未啟用） | 未核准 | — | `b806f74803f183d6529c46caad030b90e52906dd`（改寫前 `62eb1f75698794d61d54093850664b4b693593fd`；這一版的最後文字） |
| v0.1.3-proposed | `docs/SAI.md` | proposed（已被 v0.1.4-proposed 取代，從未啟用） | 未核准 | — | `14a1d5e91731443b05617f8fc912188889cb1d9b`（改寫前 `67009ce34df66253bed8b74a6734e084c4136f32`；這一版的最後文字） |
| v0.1.4-proposed | `docs/SAI.md` | proposed（已被 v0.1.5-proposed 取代，從未啟用） | 未核准（OD-16 原話只核准門檻本身，不是啟用本 SAI） | — | `899e62c9a9d50d3b1a61a0fd4720764f8075cc6b`（改寫前 `2177fd5f3efc146901a381bce2841eaa24ac263f`；這一版的最後文字） |
| v0.1.5-proposed | `docs/SAI.md` | proposed（已被 v0.1.6-proposed 取代，從未啟用） | 未核准 | — | `8231cefdc72deb06daaa95e6df3d05aff165903e`（改寫前 `e3f5fbb60c921fdae7eae5ca4e3cda83aad68049`；這一版的最後文字，A-15 補上） |
| v0.1.6-proposed | `docs/SAI.md` | proposed（已被 v0.1.7-proposed 取代，從未啟用） | 未核准 | — | `cbf755be708889d7821899433d9e37dc13c9ff30`（這一版的最後文字，A-17 補上） |
| v0.1.7-proposed | `docs/SAI.md` | proposed（已被 v0.1.8-proposed 取代，從未啟用） | 未核准（OD-19 原話只核准繼續修與第三層規則本身，不是啟用本 SAI） | — | `4da1e1f1184d70751a920a3e277548328c7af314`（這一版的最後文字，A-18 補上） |
| v0.1.8-proposed | `docs/SAI.md` | proposed（已被 v0.1.9-proposed 取代，從未啟用） | 未核准 | — | `65d49c51c6ccb98b3938b36d7434352efda6084f`（這一版的最後文字，A-19 補上） |
| v0.1.9-proposed | `docs/SAI.md` | proposed | 未核准 | — | 加入這一列的 commit 無法在自己裡面寫出自己的 SHA；固定 SHA 記在 `PROJECT_STATE.md` 第 1 項。之後再改本文件就是新版本（第 14 節第 8 點） |

- 〔A-15〕上表的 SHA 都是 2026-12-14 歷史改寫後、在工作分支 `commercial-grade-20261211` 上的 commit；改寫前的 SHA 保留在括號裡，只當歷史（`docs/commercial-grade/SHA_MAP_2026-12-14.md`，每列用 tree 相等驗證）。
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
| 1 | 願景與定位 | 第 1 點的定位 approved architectural（OD-02 原話只核准定位）；第 2 點的產品描述 proposed（依程式碼整理）；第 3、4 點照錄 OD-01、OD-03（A-14，SAI 稽核 r4 L-4）〔已取代（v0.1.5-proposed）：~~整節 approved architectural（OD-02）~~〕 |
| 2 | 產品範圍 | proposed（依程式碼整理） |
| 3 | 架構與模組邊界 | proposed（依程式碼整理） |
| 4 | 擴充與相容 | proposed |
| 5 | 資料契約與權威來源 | proposed（內容取自已啟用條件） |
| 6 | 醫療安全不變量 INV-M1～M9 | INV-M1～M7 activated executable（INV-M1 的 A-01、A-08、A-10、A-14、A-16、A-17、A-18 補充文字 proposed；A-16 (w) 記錄的已知缺陷由 A-17 (x) 改成「已實作，待獨立審查」（A-18 更正）；A-17 第三層的規則由擁有者 OD-19 核准，文字 proposed）；INV-M8 部分 proposed；INV-M9 的行為由 U5／F8 與 G6 約束並有測試，文字 proposed |
| 7 | 安全、隱私、授權 | activated executable（M0、M5、F7）＋ proposed 補充（含 AZ-01，A-02） |
| 8 | 階段與相依 | activated（OD-03、OD-04）＋ proposed |
| 9 | 量化驗收條件 | activated executable（引用 ACCEPTANCE_CRITERIA） |
| 10 | 獨立審查與評分 | activated（OD-07、OD-08、OD-16、Round 3 評分；> 95 門檻由擁有者 OD-16 直接決定、已寫進 ACCEPTANCE_CRITERIA；第 10 節的 A-13、A-19 文字 proposed） |
| 11 | 發布與部署閘門 | proposed（整理既有規則） |
| 12 | 擁有者決定 | 照錄（OD-17、OD-18 由 A-15 照錄；OD-19 由 A-17 照錄）；待決事項見 PROJECT_STATE.md 第 8 項 |
| 13 | 禁止行為 | 部分 activated executable，部分 proposed（PB-12 proposed，A-15） |
| 14 | 版本與啟用程序 | proposed（依擁有者治理規則 OD-12） |
| 15～17 | 需求對照、文件權威、未解衝突 | proposed |
| 18 | 修訂紀錄（A-01～A-19） | proposed |

---

## 1. 願景與商業定位

- Rootmedicals 是「像人腦一樣分工、賣可驗證 AI」平台裡的**醫療旗艦專業大腦**（OD-02，擁有者 2026-12-11 07:52 「目前這樣的定位是對的」）。
- 產品：**實證醫學（EBM）的臨床決策輔助**。醫師看診時，系統讀病歷內容，對照醫學證據，用燈號提示，每個提示附證據等級與出處。〔v0.1.5-proposed，A-14：這一點是依程式碼整理的產品描述，狀態 proposed；OD-02 原話「目前這樣的定位是對的」只核准上一點的定位〕
- 目標品質是「商用等級」；授權與實際商業上市不在範圍，等擁有者提出（OD-01）。
- 順序：Rootmedicals 放最後（OD-03）。法規路線（醫療器材軟體）只是藍圖的推測，**沒有決定**（`product-blueprint-2026-12-11.md` 第 5 節）。

## 2. 產品範圍

在範圍內（程式碼裡有、且有測試或 e2e）：
1. 醫師端：thin-capture client 擷取 HIS 畫面 → llmxx-server OCR、SOAP 整理、ICD 對應 → 燈號（綠「可參考」／黃「需確認」／橘「先覆核」／灰「無法判讀」）＋結論＋引用來源 → 醫師記錄採用或不採用（含原因）。〔v0.1.3-proposed，A-10〕**綠燈不代表沒有禁忌**：〔已取代（v0.1.5-proposed）：~~禁忌硬閘門只認得常見的出血與過敏性休克寫法~~〕〔v0.1.5-proposed，A-14〕禁忌硬閘門只認得詞表裡的寫法，只看病歷已寫出的出血「事件」與過敏性休克；出血「風險」狀態（消化性潰瘍、血小板低、凝血異常、近期手術、控制不良的高血壓、併用抗血小板劑或抗凝劑）不經過硬閘門，其中幾個只在檢索到的文獻也提到出血風險時降成黃燈（第 6 節 INV-M1 (r) 與「不在範圍」）；綠燈時醫師頁、Medpilot 與桌面浮窗的詳情會寫出這個範圍，請醫師自己核對病史。〔v0.1.6-proposed，A-16，SAI 稽核 r5 M-2〕上面「只看出血事件」要照 INV-M1 (t) 讀：硬閘門比對的是字，不分事件或風險，病歷寫出「HAS-BLED」「bleeding risk」「出血風險」「bleeding diathesis」這類風險或評分字詞也會變橘燈；外語的否定詞（例如「sin sangrado」「keine Blutung」）不認得，照樣橘燈。這兩點都是往嚴的方向錯。另外，常見寫法仍有漏網，雙重否定被當成否定（程式與 INV-M1 不符的已知缺陷，INV-M1 (w)、PROJECT_STATE D24～D26）。〔v0.1.7-proposed，A-17，擁有者 OD-19〕上一句的缺陷已修（INV-M1 (x)）。另外多了第三層：病歷有**沒被明確否定的出血相關字**（血、bleed、hemo、melena、OB、transfused、bruising…）就**至少黃燈**「需確認」，醫師頁寫出原因與命中的字類別；所以「HAS-BLED」「bleeding risk」「出血風險」這類風險字詞現在不是橘燈而是黃燈，「Denies melena or hematochezia」「否認黑便及血便」這種明確否認清單是綠燈。綠燈現在的意思是：病歷沒有未被否定的出血相關字，而且證據都通過（禁忌範圍仍照 (x) 與「不在範圍」）。〔v0.1.8-proposed，A-18，審查 r3f H-1、SAI 稽核 r6 H-1，更正上一句〕上一句說得比程式多：第三層只認得**字根表裡**的字（INV-M1 (x) ①、(y) ②④），表以外的寫法（沒列入的外語，例如越南文、印尼文、泰文、俄文；只寫數值，例如 Hb 6.8、INR 6.8；影像描述；沒收錄的同義詞）認不出來，照樣可以綠燈。另外 v0.1.7 的否認清單規則讓「否認 A 或 B，＋真正的出血事件」也變綠燈（SAI 稽核 r6 H-1），中文「血液」「輸血中」與欄位寫法「胸痛：無/血絲痰」也變綠燈（審查 r3f H-1、H-2）；A-18 (y) 改了規則，狀態是已實作、待獨立審查。綠燈畫面的說明改成 (y) ⑥。
2. 醫師結果網頁：llmxx-server `/demo/latest`（路由名稱沿用；它顯示的是**呼叫者這把具名 client key（工作站）自己送出**的最新病例，看不到別的 client 的病例。c5a9670 以前它顯示任何 client 的最新病例，審查 r3a H1，Fix 4 修正，事實更正）。
3. Medpilot：llmebm 的單輪證據問答，回答的每段都要命中本次檢索。〔v0.1.2-proposed，A-08，事實更正〕問題文字會當成病人資料送進 ebm-rag 的病人端禁忌硬閘門（`case_context.medpilot_question`）；命中時答案標 `safety_review`、顯示橘燈「先覆核」，證據等級再高也不顯示綠燈。197f5b8 以前 Medpilot 送的是空的 `case_context`，問題裡描述的病人（例如「上週腦溢血」）從沒經過閘門（審查 r3b H-1）。〔v0.1.3-proposed，A-11，事實更正〕實際行為比上一句說的寬：問題文字只要有未被否定的出血等詞就是橘燈，**不論問題是不是在描述病人**。一般文獻問題（例如「Does apixaban cause less major bleeding than warfarin in AF?」「When to restart anticoagulation after intracranial hemorrhage?」）也會變橘燈，畫面說「偵測到明確禁忌或病人端高風險（例如活動性出血），請先覆核再做處置決定」。抗凝主題的問題大多提到出血，所以這類問題多半是橘燈。這是往嚴的方向錯，不是安全漏洞；要不要只在問題描述病人時才算、或改成「問題提到出血等高風險情境」，等擁有者決定（PROJECT_STATE P4、B-24，審查 SAI r3 M-1）。〔v0.1.7-proposed，A-17〕問題有沒被明確否定的出血相關字、但不是硬閘門的寫法時（例如「HAS-BLED 2」「bleeding risk」「transfused」），答案標 `safety_caution`、最多黃燈「需確認」，「請注意」第一則寫「問題裡提到可能與出血有關的字詞，系統無法確定已排除出血，請先覆核病人狀況再參考。」；抗凝藥＋禁忌詞的問題（例如「Is apixaban contraindicated in CKD?」）照 INV-M1 (x) ③ 是橘燈，同樣是往嚴的方向（PROJECT_STATE D22、B-24）。
4. 主題知識頁：llmebm 首頁、科別樹、主題頁（例如 AF），含醫學審核與發佈。
5. 文獻管理：ebm-rag 上傳指引 PDF、解析、切段、向量化、索引，管理端查「為什麼是這個燈號」。
6. 稽核：每次查詢一筆 append-only、雜湊鏈稽核紀錄。
7. Track 1 E 組基準：合成資料的工程回歸（experimental，不是臨床驗證）。

不在範圍（G11，需要擁有者的硬體、資料或帳號）：真供應商與臨床醫師參與的醫療評估、壓力／長時間測試、備份還原演練、完整使用者帳號／SSO／RBAC（目前是具名 client key）。
`roothinx/` 是空殼（見第 3 節），不算產品功能。

## 3. 架構與模組邊界

依本 repo commit cb22dba（＝舊家 2d28e9c）的程式碼整理（`git ls-files` 可查）；Round 3 Fix 4 與 SAI 稽核 r1 的改動在各列另註。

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

共用檔案規則（activated executable）：`service_auth.py`、`auth_fetch.js`、`body_limit.py`（ebm-rag、llmxx-server、llmebm 三份）與 `audit_chain.py`（ebm-rag、llmxx-server 兩份）內容必須一模一樣，改一份全部一起改（`tests/test_r3_shared_ui_kit.py`、`llmebm/tests/test_endpoint_auth.py::BrowserCallerTests::test_auth_module_and_fetch_wrapper_copies_are_identical`、審查 r2 的 sha256 比對）。
〔v0.1.1-proposed，A-03〕禁忌規則檔 `contraindication_rules.py`（`ebm-rag/rag_core/core4_ragging/` 與 `llmxx-server/server_app/core/` 兩份）也在這個清單：兩個服務的禁忌硬閘門只能用同一份詞表與否定規則，逐位元組相同（`tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file`，比對 sha256）。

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
| 病人臨床內容 | 醫師原文 Hx／Dx／Tx／labs（`clinician_source`、`tx_source_text`） | LLM 改寫版只能用於檢索；安全閘門讀原文（INV-M1）。〔v0.1.2-proposed，A-08，事實更正〕「原文」指**完整、沒截短**的 S／O／A／P：畫面與檢索用的欄位會截到 360（S、O、P）／260（A、診斷）字，5c0ffca 以前禁忌閘門讀的也是截短後的文字，截點後面寫的出血看不到（審查 r3b C-1）。現在兩個服務都讀全文；有欄位被截短時不給綠燈，醫師頁與浮窗標「已截斷」。`rag_request_json` 只存原文的雜湊，不存全文。〔v0.1.3-proposed，A-10，事實更正〕截圖 OCR 路徑也一樣：9258461 以前 `llmxx-server/server_app/ocr/server_ocr.py` 在閘門之前就把每個 SOAP 欄位截到 700 字（區塊 900、HIS sidecar 1200），而且沒有記成截短，截點後的出血閘門看不到（審查 r3c M-2）；現在 OCR 交出全文，截短與 `truncated_fields` 只由 `clinical_mapper.py` 處理 |
| ICD-10 | `shared_data/icd10/icd10cm_master_demo.json`、`llmxx-server/server_app/domain/icd10_master.py` | demo 主檔；正式主檔來源未定（PROJECT_STATE.md 第 8 項 P10） |
| 稽核紀錄 | `EBM_RAG_AUDIT_LOG_PATH`、`LLMXX_AUDIT_LOG_PATH` 的 JSONL | append-only、雜湊鏈、無病歷原文（INV-M7） |
| 檢索紀錄 `retrieval_logs` | ebm-rag state_db | 只存 HMAC 參照；預設保存 30 天。〔v0.1.3-proposed，A-12，事實更正〕可以用 `RAG_RETRIEVAL_LOG_RETENTION_DAYS` 設成 1～365 天（`ebm-rag/rag_core/common/log_privacy.py` 的 `MIN_RETENTION_DAYS`、`MAX_RETENTION_DAYS`）；正式環境的上限提議見第 11 節第 5 點 |
| llmxx session（含 dx/tx/hx 與回應） | llmxx-server state_db | 預設 72 小時後刪除。〔v0.1.3-proposed，A-12，事實更正〕可以用 `LLMXX_SESSION_RETENTION_HOURS` 設成 1～2160 小時（90 天）（`llmxx-server/server_app/infra/state_db.py` 的 `MIN_RETENTION_HOURS`、`MAX_RETENTION_HOURS`），所以含病歷原文的 session 最多可被設定保存 90 天；正式環境的上限提議見第 11 節第 5 點 |
| 醫師回饋 | llmxx-server `clinical_events`（`clinician_feedback`） | 只存結果、原因代碼、燈號與最多 500 字說明 |
| 環境設定 | `env-profiles/README.md` | 金鑰只放未進版控的 `.env.topic` |
| 主題內容 | llmebm SQLite（topic_content） | 發佈要經醫學審核 |

## 6. 醫療安全不變量（第一級）

每條都有測試；測試在 CI 的必要 job 裡跑。修改任何一條都要 SAI 版本修訂與擁有者核准（第 14 節）。

| ID | 不變量 | 測試（證據） | 來源 | 狀態 |
|---|---|---|---|---|
| INV-M1 | 燈號、禁忌硬閘門、ICD 閘門、計算器讀**醫師原文** Hx／Dx／Tx／labs（與 LLM 改寫版取聯集），LLM 改寫不能移除硬閘門；llmxx-server 自己再用原文判一次。ICD／處置硬閘門同時看改寫的 `tx` 與 P 欄原文 | `ebm-rag/tests/test_r3_gate_context.py`、`tests/test_r3_clinician_source_gates.py`、`llmxx-server/tests/test_r3_clinician_source.py`、`llmxx-server/tests/test_r2_clinical_parse_injection.py`、`ebm-rag/tests/test_r3_fix4_contraindication_scope.py`、`llmxx-server/tests/test_r3_fix4_clinical_safety_scope.py`、`tests/test_r3_fix4_contraindication_cross_service.py`、e2e `test_12` | 審查 r2 NEW-1；Fix-2 同類問題；審查 r3a C1 | activated executable（事實更正：c5a9670 以前禁忌硬閘門本身可被繞過，否定詞範圍跨過子句、沒有中文與縮寫，例如「Denies chest pain and reports active GI bleeding」得綠燈，審查 r3a C1；Fix 4 改成兩個服務共用同一份規則，待 Round 3 review b）。**〔v0.1.1-proposed，A-01，文字 proposed、行為已由 G6 約束並有測試〕** 禁忌硬閘門的寫法規則：(a) 否定詞只往後涵蓋同一個子句、緊接在後、只隔白名單修飾語的詞；任何標點（, ; . ， 。 ； 、）、連接詞（and、but、with、但、並、且…）、白名單外的字都結束否定範圍〔部分已取代（v0.1.7-proposed，A-17 (x) ⑥；v0.1.8-proposed，A-18 (y) ①）：用 or／nor／and／、 等連起來的出血字否認清單是例外，第一個被否定時後面的成員也算被否定，規則與限制見 (y) ①；SAI 稽核 r6 L-3〕；(b) 不確定語氣（r/o、rule out、cannot rule out、suspected、疑似、無法排除、不能排除、需排除）不是否定，命中就算；(c) 詞表含英文、常見縮寫（UGIB、LGIB、GIB、ICH、SAH、SDH，要字界）與中文（出血、活動性出血、腸胃道出血、顱內出血、黑便…）；(d) 否定不跨欄位（Dx、Tx、Hx 之間是子句邊界）；(e) 不認得的**否定**寫法一律當成沒被否定，往橘燈倒（fail toward orange），閘門只會讓燈號變嚴、不會變寬〔A-08 事實更正：(e) 只管否定詞；詞表與字根以外的出血寫法根本不會被認出，不會往橘燈倒，見下面 (g)～(k) 與「不在範圍」，審查 r3b M-1〕；(f) 兩個服務用同一份規則檔（第 3 節共用檔清單）。測試：`ebm-rag/tests/test_r3_fix4_contraindication_scope.py::ContraindicationScopeTests::test_reviewer_strings_are_orange`、`::test_clause_language_abbreviation_and_uncertain_variants_are_orange`、`::test_explicitly_negated_bleeding_keeps_green`、`::test_negation_in_one_field_does_not_reach_the_next_field`、`::test_abbreviations_need_word_boundaries`；`llmxx-server/tests/test_r3_fix4_clinical_safety_scope.py::LocalHardGateScopeTests::test_reviewer_strings_block_green`、`::test_clause_language_abbreviation_and_uncertain_variants_block_green`、`::test_explicit_negation_keeps_green`、`::test_tx_and_dx_are_scanned_too`；`tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file`、`::CrossServiceGateTests::test_reviewer_strings_are_orange_in_both_services`；`ebm-rag/tests/test_sai_r1_contraindication_invariant.py::GateOnlyTightensTests::test_a_non_green_model_light_never_becomes_green`、`::FailTowardOrangeTests::test_unrecognised_negation_and_uncertain_wording_count_as_present`；e2e `tests/e2e/test_browser_e2e.py::test_12_bleeding_history_in_other_words_is_orange_on_the_doctor_page`。仍是關鍵字規則，不是臨床斷言解析；沒收錄的同義詞是剩下的風險（PROJECT_STATE RJ-11、B-16、B-19）。**〔v0.1.2-proposed，A-08，文字 proposed、行為由 G6（審查 r3b C-1、H-1、H-2、L-1）約束並有測試〕** 實際範圍與可量測條件：(g) **出血片語表只增不減**：`tests/fixtures/hard_gate_bleeding_phrases.tsv`（規則版本 `contraindication-rules/1.1` 時 89 列，英文、中文繁簡、混寫、看起來像拉丁字母的西里爾／希臘字母與看不見的字元）每一列在兩個服務都必須是橘燈；`tests/fixtures/hard_gate_bleeding_phrases.baseline.sha256` 釘住已收錄的每一列，刪列或改列測試就失敗，只能加列；(h) 詞表除了關鍵字還有字根（hemorrhag*、hematoma、bleed*、hemoptysis、hematuria、epistaxis、溢血、流血、咳血、便血、柏油便、咖啡渣…）；比對前先去掉軟連字號、零寬字元等看不見的字元，並把外觀相同的西里爾／希臘字母換成拉丁字母；(i) 禁忌閘門讀完整的 S／O／A／P 與診斷文字，不讀截短版；任何欄位被截短就不給綠燈，畫面標「已截斷」；(j) Medpilot 的問題文字也過病人端閘門；(k) 結構化旗標（`active_bleeding` 等）放在巢狀欄位（例如 `labs.active_bleeding`）也算。**不在範圍**（PROJECT_STATE D19、B-19、B-20）：數值型的檢驗值（Hb 掉到 7、血小板 12k、INR 6.5）、詞表外的錯字與少見縮寫、被正確否定的寫法（「無出血傾向」照樣綠燈，這是設計）；閘門仍是「詞表＋否定範圍」，不是臨床斷言解析。測試：`tests/test_fix5_hard_gate_phrase_table.py::TableOnlyGrowsTests::test_every_pinned_row_is_still_present_and_unchanged`、`::CrossServiceTableTests::test_every_row_is_orange_in_both_services`、`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py::PhraseTableTests::test_every_table_row_is_orange`、`::NestedFlagTests`、`::MedpilotQuestionTests`、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py`、`llmxx-server/tests/test_fix5_full_text_gate.py`、`ebm-rag/tests/test_fix5_truncated_clinician_source.py`、`tests/test_fix5_full_text_cross_service.py`、`llmebm/tests/test_fix5_medpilot_patient_gate.py`；e2e `test_20_long_history_is_gated_on_the_full_text_and_marked_truncated`、`test_21_medpilot_question_about_a_bleeding_patient_is_never_green`。**〔v0.1.3-proposed，A-10，文字 proposed、行為由 G6（審查 r3c H-1、M-2）約束並有測試；範圍說明回應審查 SAI r3 H-1〕** **名稱與範圍**：這個閘門實際上是「**出血／過敏性休克禁忌硬閘門**」。詞表只有出血類（出血、血腫、吐血、黑便、柏油便、咳血、血尿、止血失敗、潛血陽性…）、過敏性休克（anaphylaxis、anaphylactic、過敏性休克），以及字面上寫出的「absolute contraindication／絕對禁忌／抗凝禁忌」。(l) **寬容比對**（規則版本 `contraindication-rules/1.2`）：除了原文，另外比對「去掉中文字之間的空白（含全形空白）」與「接回斷行連字號」的版本；核心醫學字（bleeding、hemorrhage、hematoma、hematemesis、hematochezia、melena、hemoptysis、hematuria、epistaxis、anaphylaxis、anaphylactic 與英式拼法）容許 1 個編輯距離的錯字（含相鄰兩字母對調），OCR 常混的字形（I／l／1／|、d／i、o／0、rn／m、重複字母）不算錯；第一個字母要相同〔A-14 (q) 更正：相同或屬於同一組混淆字母〕、字長至少 5，並排除一張真實英文字清單（binding、breeding、bedding、bidding、hepatoma…）。寬容比對只會**多抓**：原文先照舊比對，抓得到的不會因此抓不到；否定規則照樣適用在寬容比對抓到的字。(m) 否定範圍遇到 until／till／since／except／apart from／直到／除了 就結束（「no history of GI bleeding until yesterday」是有出血）；否定可以跨過的修飾語白名單拿掉「further」「new」：「no further bleeding」「no new bleeding」表示之前有出血，現在算有出血（往橘燈倒）。(n) 截圖 OCR 路徑交出全文給閘門，不在閘門前截短（第 5 節）。(o) **綠燈畫面寫出範圍**：醫師頁、Medpilot、桌面浮窗（詳情的第一行，收合時的短句是「與證據一致；綠燈不代表沒有禁忌，請核對病史。」）在綠燈時顯示「綠燈不代表沒有禁忌。系統的禁忌檢查只認得常見寫法，而且只檢查出血與過敏性休克；懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。」〔已取代（v0.1.5-proposed）：引號內的文字改成 A-14 (s)〕，黃燈、橘燈、灰燈不顯示。**不在範圍（A-10 補充）**：**出血以外的禁忌全部不檢查**——懷孕、機械瓣膜、嚴重腎功能不全（ESRD、eGFR 8）、嚴重肝功能不全（Child-Pugh C）、非過敏性休克的藥物過敏（「allergy to apixaban (rash)」）、藥物交互作用（rifampicin、carbamazepine）；這些病人照樣可以是綠燈（PROJECT_STATE D21、B-23、P14）。A-08 列的「詞表外的錯字」改成：1 個編輯距離以內的核心字錯字現在抓得到，2 個以上的錯字、詞表外的同義詞與縮寫仍抓不到。數值型檢驗值與被正確否定的寫法照舊不在範圍。`ebm-rag/tests/test_fix6_known_green_scope.py::KnownGreenScopeRecordTests::test_non_bleeding_contraindications_are_not_seen_by_the_hard_gate_today` 斷言這些探針**目前是綠燈**：它是範圍紀錄，不是規格；補規則時把它翻成橘燈的斷言。測試：`ebm-rag/tests/test_fix6_hard_gate_tolerant.py::ReviewerProbeTests::test_every_reviewer_probe_is_orange_on_the_doctor_path`、`::ReviewerProbeTests::test_every_reviewer_probe_is_orange_as_a_medpilot_question`、`::TolerantMatchingPropertyTests::test_every_single_letter_typo_of_a_core_word_is_orange`、`::TolerantMatchingPropertyTests::test_every_ocr_confusion_of_a_core_word_is_orange`、`::TolerantMatchingPropertyTests::test_spaces_between_chinese_characters_are_ignored`、`::TolerantMatchingPropertyTests::test_explicit_negation_still_applies_to_tolerant_matches`、`::TolerantMatchingPropertyTests::test_negation_ends_at_until_since_and_except`、`::NoFalseAlarmOnOrdinaryWordsTests::test_ordinary_words_do_not_hit`；`ebm-rag/tests/test_fix6_known_green_scope.py::KnownGreenScopeRecordTests::test_the_rules_file_states_the_same_scope`；`llmxx-server/tests/test_fix6_ocr_full_text.py::OcrFieldsAreNotCutTests`；`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`；`tests/test_fix5_hard_gate_phrase_table.py`（片語表 128 列）；e2e `test_23_misspelled_and_ocr_spaced_bleeding_is_orange_on_the_doctor_page_and_in_medpilot`、`test_24_green_result_says_the_contraindication_check_only_knows_common_wording`（測試名稱沿用，斷言的是 A-14 (s) 的新文字）。**〔v0.1.5-proposed，A-14，文字 proposed、行為由 G6（審查 r3d H-1、SAI 稽核 r4 M-1、L-2）約束並有測試〕** (p) **規則版本 `contraindication-rules/1.3`**：1.2 的比對都找不到時才跑第二輪，所以 1.2 已有的結果一個都不變，只會多抓。第二輪認：血字共現（動詞＋blood，例如 vomiting／coughing up／passing blood；blood＋部位，例如 blood in stool／urine、blood per rectum；部位＋blood；bloody＋部位，例如 bloody stool／emesis；blood-tinged、bright red blood、dark／black stool 兩種語序）；中文「部位字＋血」（尿血、痰血…）、下血（排除「以下血液」「下血壓」這類）、血痰、黑色便（黑／黒）、鮮血、鼻血；日文タール便、韓文、西班牙文、義大利文、葡萄牙文、法文、德文的常見出血詞。量測字（blood pressure、glucose、test、culture…）不算血字共現。容錯更寬：英文核心字中間的空白（2～3 段接起來要剛好是一個核心字）、中文字之間的 OCR 符號、8 當 b、q 當 g。否定規則照樣適用。片語表 224 列（HG-129～HG-224：審查 r3d 探針、Medpilot 問題、同義詞與外語）。(q) **完整的字面詞、旗標與混淆字母（更正 A-10「名稱與範圍」與 (l)，SAI 稽核 r4 L-2）**：字面禁忌詞是 absolute contraindication、contraindication to anticoagulation、contraindicated for anticoagulation、fatal interaction、絕對禁忌、抗凝禁忌；結構化旗標 `HARD_FLAG_KEYS` 是 `active_bleeding`、`absolute_contraindication`、`contraindication_present`、`has_absolute_contraindication`、`has_contraindication`（任何深度，值為真就算）。所以病歷字面寫出「fatal interaction」是橘燈，沒寫這幾個字的藥物交互作用不檢查。另外，檢索到的**文獻段落**本身含 fatal interaction、lethal、anaphylaxis、black box、do not use、avoid in、severe adverse、prohibited 時也直接橘燈（`ebm-rag/rag_core/core4_ragging/traffic_light.py` 的 `_CONTRAINDICATION_HARD_KEYWORDS`，原因 `retrieved_evidence_contains_explicit_hard_contraindication`）。寬容比對的混淆字母（`_CONFUSABLE_PAIRS`）：i／l、i／1、l／1、i／|、l／|、i／!、l／!、d／i、o／0、e／c、s／5、b／6、g／9、b／8、g／q；rn 當 m、重複字母縮成一個；第一個字母要**相同或屬於同一組混淆字母**（`_within_one_edit`）；字長至少 5。(r) **caution 閘門（第二道閘門，只會把綠燈降成黃燈；SAI 稽核 r4 M-1）**：`traffic_light.py` 的 `apply_traffic_light`，要**兩個條件同時成立**：①檢索到的文獻段落含 contraindicat、bleeding risk、risk of major bleeding、active bleeding、adverse effects、adverse event 其中之一（或段落的 `has_contraindication_terms` 為真）；②病人端（病歷原文與 Medpilot 問題）有未被否定的 `CAUTION_KEYWORDS`（bleeding、hemorrhage、haemorrhage、contraindication、contraindicated、coagulopathy、thrombocytopenia、peptic ulcer、anticoagulant intolerance、出血、禁忌、凝血異常、凝血功能異常、血小板低下、血小板減少、消化性潰瘍、胃潰瘍）或 `HARD_FLAG_KEYS` 旗標。成立時綠燈變黃燈，警告代碼 `contraindication_caution_detected`（`downgraded_light=true`）；只有①時保留警告、不改燈號。文獻沒提到出血風險時，病人有血小板低下或消化性潰瘍照樣是綠燈。這道閘門不會給橘燈，也不用 1.3 的第二輪比對（只比對上列詞）。(s) **綠燈畫面文字（取代 (o) 的引文；三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE` 與桌面浮窗 zh／en）**：「綠燈不代表沒有禁忌。系統的禁忌檢查只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克；出血風險（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。」拿掉舊文字「只認得常見寫法」（說得比程式多，審查 r3d G9）。畫面說交互作用沒有檢查，指的是一般交互作用；字面寫出的 fatal interaction 是橘燈（(q)），這是往嚴的方向，畫面沒寫。**不在範圍（A-14 補充）**：**出血「風險」狀態不經過硬閘門**——活動性消化性潰瘍、血小板低下、凝血異常、近期大手術、控制不良的高血壓、併用 warfarin＋aspirin 等抗血小板劑或抗凝劑。其中 thrombocytopenia、coagulopathy、peptic ulcer、血小板低下、消化性潰瘍只在 (r) 兩個條件都成立時到黃燈；近期手術、高血壓、併用抗血小板劑一律綠燈；輸血、Hb 急降這類數值證據也是綠燈（PROJECT_STATE D19、D23、B-20、B-23）。`ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests` 斷言這些探針**目前**的燈號：它是範圍紀錄，不是規格；補規則時把它翻成更嚴的斷言。測試：`ebm-rag/tests/test_fix7_bleeding_wordings.py::ReviewerProbeTests::test_every_reviewer_probe_is_orange_on_the_doctor_path`、`::ReviewerProbeTests::test_every_reviewer_probe_is_orange_as_a_medpilot_question`、`::ReviewerProbeTests::test_synonyms_and_other_languages_are_orange`、`::BloodCooccurrencePropertyTests`（5 個）、`::WiderOcrTolerancePropertyTests`（3 個）、`::NegationStillAppliesTests::test_explicit_negation_of_the_new_wordings_stays_green`、`::NoFalseAlarmTests::test_ordinary_wordings_do_not_hit`、`::RulesVersionTests::test_rules_version_is_bumped`；`ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests::test_bleeding_risk_states_are_not_seen_by_the_hard_gate_today`、`::BleedingRiskScopeRecordTests::test_caution_gate_needs_the_retrieved_evidence_to_mention_bleeding_risk`；`tests/test_fix5_hard_gate_phrase_table.py`（片語表 224 列）；`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests`；e2e `tests/e2e/test_browser_e2e.py::test_26_common_bleeding_wordings_are_orange_on_the_doctor_page_and_in_medpilot`。**〔v0.1.6-proposed，A-16，文字 proposed，只寫出程式現況，沒有改程式；SAI 稽核 r5 M-2、L-3，Round 3 review e〕** (t) 〔已取代（v0.1.7-proposed）：本點前半的風險字詞與否定清單行為改成 (x) ⑥⑦；外語否定詞不認得那部分照舊〕**硬閘門比對的是字，不分出血事件或出血風險**：病歷寫出出血風險或評分的字詞也會讓抗凝處置變橘燈，例如「HAS-BLED score 3」「HAS-BLED score 1」（字根 `bled`，連字號不算字母）、「high bleeding risk」「Low bleeding risk.」「Bleeding precautions explained.」「history of bleeding diathesis」（`bleeding`）、「出血風險高」「低出血風險」（`出血`）；只有被否定的寫法（例如「no bleeding risk factors」）不中。HAS-BLED 是 AF 抗凝病歷常見的評分，所以很多 AF 病歷不論分數高低都是橘燈（往嚴的方向錯，造成警示疲勞；PROJECT_STATE D27、P4、B-32）。否定範圍照 (a) 在連接詞結束，所以「Denies melena or hematochezia.」「否認黑便及血便。」的第二個症狀不算被否定，也是橘燈。**外語的否定詞不認得**：「sin sangrado」「keine Blutung」「pas de saignement」「senza sanguinamento」「出血なし」都是橘燈；(p) 說的「否定規則照樣適用」只指英文與中文的否定詞。第 2 節第 1 點與 (s) 的「只看病歷已寫出的出血事件」要照本點讀。要不要排除評分名稱與風險敘述，只能經本 SAI 修訂並附測試，而且不能讓真正的出血事件變綠燈（B-23、B-24、B-32）。(u) **旗標深度（更正 (q) 的「任何深度」）**：`contraindication_rules.find_hard_flag` 最多看 8 層巢狀欄位（`labs.active_bleeding` 算 1 層）；包在第 9 層以下的旗標不看（`_depth > 8` 就停）。(v) **caution 閘門的比對範圍（補充 (r) 的「只比對上列詞」）**：用原文加 1.2 的容錯視角（去掉中文字之間的空白、接回斷行連字號），所以「血 小 板 低 下」會中；但 caution 詞沒有錯字或 OCR 字母容錯，也不跑 1.3 的第二輪，所以「thrombocytopaenia」（英式拼法）、「thrombocytopenla」、「coaguIopathy」不中。(w) **程式與本不變量不符的已知缺陷（Round 3 review e，2026-12-19；缺陷在程式，不是規格；修好前 INV-M1 沒有達成，review e 判 not met）**：① 常見的出血寫法仍不中：「Melanotic stools」「Heme-positive stool」「Stool OB (+)」「糞便潛血：陽性」「大便黑色兩天」「傷口仍未止血」「吐咖啡色物」「腦岀血」（岀＝U+5C80）「Fresh PR blood」「Wound oozing」，醫師頁與 Medpilot 都是綠燈＋`evidence_backed=true`（PROJECT_STATE D24；同一類問題連續第 4 輪，結構性做法待擁有者與醫師決定，P15、B-29）；② (q) 只認得列出的字面語序：「Anticoagulation contraindicated」「抗凝血劑禁忌」「DOAC contraindicated」「CI to anticoagulation」「禁用抗凝血劑」「不可使用抗凝血劑」「contraindication: anticoagulation」都不中，醫師明寫抗凝禁忌仍可綠燈（D25、B-30）；③ 雙重否定與「一段時間內沒有」被當成否定（「not without bleeding」「never without bleeding」「不是沒有出血」「並非無出血」「No bleeding in the last 2 hours」「no bleeding x 2 days」「free of bleeding for only 2 days」），和 (e)「不認得的否定寫法一律當成沒被否定，往橘燈倒」矛盾（D26、B-31）。修這些缺陷要附先紅的測試，只能讓燈號變嚴。〔A-17：已修，見 (x) ⑧〕〔v0.1.7-proposed，A-17，文字 proposed；第三層的規則由擁有者 OD-19 核准（原話見第 12 節），行為由 G6（審查 r3e H-1、H-2、M-1、M-2）約束並有測試〕(x) **規則版本 `contraindication-rules/1.4` 與第三層**：① **第三層（OD-19，只會升燈）**：硬閘門沒命中時，病人端文字（醫師原文 S／O／A／P 全文與改寫版、診斷、Medpilot 問題）有出血相關字根而**沒被明確否定** → 綠燈降成黃燈；橘燈不會被它降成黃燈，黃燈以下不變。字根（`contraindication_rules.BLEEDING_REVIEW_STEMS`）：blood／bloody（排除量測與檢驗：blood pressure、glucose、test、culture、count、thinners…）、bleed／bled（含 HAS-BLED）、hem-／haem-（排除 hemoglobin、hematocrit、hematology、hemodynamic、hemodialysis、hemolysis、hemangioma、haemophilus、HemoCue 等）、heme、-rrhagia、epistaxis、melena／melanotic、occult＋blood／loss、guaiac／FOBT、OB／O.B.（要字界，OB/GYN 除外）、ooz*、transfus*、PRBC、spotting、bruis*／ecchymosis／petechiae／purpura、出血縮寫（ICH、GIB、UGIB、LGIB、SAH、SDH、EDH、IVH、IPH、DAH、BRBPR、aSAH）、sangr-／sangu-／saign-／sang、blut（排除 Blutdruck 等）、韓文 출혈／코피／혈（排除 혈압 等）／피가、中文與日文「血」（排除 血壓／血圧、血糖、血脂、血管、血清、血球、血型、血氧、血庫、血漿、血栓、血液、血檢、血中、血流、血小板、血紅素、血色素〔A-18 (y) ②：血液、血中改成只在檢查與量測寫法排除〕，以及 凝血、缺血、充血、鬱血、採血、抽血、驗血、造血、補血、貧血、熱血、冷血、活血、敗血、捐血、獻血、白血）、「衄」、黑便類（黑色便、大便黑色）、咖啡色嘔吐物。**否定**：同一套前置否定規則（含下面 ④⑤）；命中字後面緊接檢驗陰性（negative、neg、-ve、(-)、陰性、none、nil、absent、not seen／detected／found／present）也算明確否定（「Stool OB (-)」「潛血陰性」「FOBT negative」是綠燈）；落在硬閘門判為已否定的片段裡也算（「否認吐血」）；同一段文字的 OCR 讀法（去掉中文字間空白與符號、接回斷字）只要有一種讀法裡所有出血字都被否定就算否定〔已取代（v0.1.8-proposed，A-18 (y) ③）：改成每一個讀法都被否定才算否定；舊規則讓「藥物過敏：無、潛血 3+」綠燈，審查 r3f H-2、SAI 稽核 r6 L-4〕。命中時 ebm-rag 的警告代碼是 `patient_bleeding_word_review`（`term` 只寫字根類別，例如「blood」「血」「hem-/haem-」，不寫病歷原文；已加進 `query_audit.SYSTEM_REASON_CODES`），llmxx-server 的原因代碼是 `patient_context_bleeding_word_review`，`final_gate.bleeding_review_word` 寫字根類別（最多 40 字），**不是 hard fail**（不改 status、只擋綠燈、`evidence_backed=false`）；llmxx-server 在截短前對完整原文先跑一次（`ClinicalParse.source_bleeding_review_word`），降級回應（RAG 失敗）也帶這個原因代碼。② **硬閘門新寫法（review e H-1）**：melanotic／melenic stools、heme-positive、stool OB (+)、OB：陽性、潛血後面可接冒號（「糞便潛血：陽性」）、大便（的顏色）黑色、仍未止血／沒有止住血、吐（出）咖啡色（物）、PR blood／blood PR、wound oozing（後面接 pus、serous、clear、fluid 等非血液時不算）、鼻衄（衄）；中文異體字 岀（U+5C80）→ 出、衂（U+8842）→ 衄 在比對前折疊。片語表加到 249 列（HG-225～HG-249：review e 的 10 句、抗凝禁忌 7 句、雙重與限時否定 7 句、鼻衄）。③ **抗凝禁忌任意語序（review e H-2；取代 (q) 只認三個字面語序的限制）**：抗凝詞（anticoagula*、anti-coagula*、DOAC、NOAC、warfarin、coumadin、heparin、LMWH、enoxaparin、dalteparin、tinzaparin、fondaparinux、apixaban、rivaroxaban、dabigatran、edoxaban 與商品名；抗凝（血）（劑／藥（物）／治療／療法）、華法林、可邁丁、（低分子量）肝素）與禁忌詞（contraindicat*、contra-indicat*、CI（後接 to／for 或在子句結尾）、禁忌、禁用、不可使用、不可用、不宜使用、不能使用、不得使用、不應使用）在**同一子句**（兩者相距 40 字以內，中間沒有 . ; ! ? 。 ； ！ ？ , 或換行；冒號不算界線）、**不論先後** → 硬禁忌，標籤 `anticoagulant+contraindication`。否定：前面有否定詞（「No contraindication to anticoagulation」「無抗凝禁忌」）、禁忌詞前緊接否定（「not contraindicated」「is not contraindicated」「無禁忌」）、或後面緊接結果是沒有（「Contraindications to anticoagulation: none」「抗凝血劑禁忌：無」）。只寫評估過程沒寫結果的（「assessed for contraindications to anticoagulation」）照樣橘燈（往嚴）。④ **雙重否定（review e M-1）**：否定詞前面緊接另一個否定（not、never、no、isn't、cannot、不是、並非、並不是、絕非、未必、非、不）時，這個否定不算（「not without bleeding」「不是沒有出血」「並非無出血」「不無出血」是有出血）。⑤ **限時否定（review e M-1）**：命中字後面同一子句出現 in the last／past、for (only／just) N 小時／天、x N days、anymore、any more、已（經）N 天、N 小時（了／內），或否定詞前面是時間限定（for the last 2 hours、過去兩小時、最近兩天、2小時內），否定不成立（「No bleeding in the last 2 hours」「no bleeding x 2 days」「free of bleeding for only 2 days」「過去兩小時沒有出血」是有出血），和原本的 until／since／except 一樣。⑥ **否定清單（review e M-2）**：出血字之間只用 or、nor、and、and/or、/、以及、或（是／者）、及、與、和、跟、「、」連起來，而且第一個被否定 → 後面的也算被否定（「Denies melena or hematochezia.」「否認黑便及血便。」「denies hematemesis, melena, or hematochezia」是綠燈）；只用逗號連起來的不算清單（「no melena, active bleeding from the stoma」仍是橘燈）；清單後面的字自己後面若接 since、until 等仍重開範圍（「Denies melena or hematochezia since yesterday」是橘燈）；「but」「但」照 (a) 結束範圍（「denies melena but hematochezia today」橘燈）。〔已取代（v0.1.8-proposed，A-18 (y) ①）：本點寫的「只用逗號連起來的不算清單」在程式裡只對沒有連接詞的清單成立；同一組裡只要有一個 or／and，所有逗號都被當成清單，而且清單成員之間允許夾修飾語白名單的字（active、rectal、gi…），所以「No hematemesis or melena, active bleeding from the stoma」「denies melena or hematochezia, rectal bleeding today」等真正的出血事件變綠燈（SAI 稽核 r6 H-1、審查 r3f M-2）。〕⑦ **風險用語不進硬閘門（review e M-2、SAI 稽核 r5 M-2；更正 (t) 的前半）**：出血字（bleeding、bleed、bled、hemorrhage、出血、ICH、GIB…）後面緊接 risk、risks、precautions、score、risk factors、（的）風險、危險性，或前面是 risk of／for（＋major、GI、intracranial 等修飾）、has-（HAS-BLED），硬閘門不算，改由第三層給黃燈：「HAS-BLED score 1」「Low bleeding risk.」「Bleeding precautions explained.」「high risk of bleeding discussed with patient」「低出血風險」「出血風險高」都是黃燈。真正的出血事件不因此變綠：同一句另外寫出的出血事件照樣橘燈。「bleeding diathesis」照舊橘燈（往嚴）。⑧ **(w) 的已知缺陷都已修**〔A-18 更正狀態用語（SAI 稽核 r6 M-1）：是「已實作，待獨立審查」，不是已驗證；review f 另外找到同一類的漏網寫法，見 (y)〕（Fix 9；修前在 9870c97 的先紅證據寫在 commit 訊息與 PROJECT_STATE 第 7 項）。⑨ **畫面文字**〔綠燈說明的引文已取代（v0.1.8-proposed）：改成 (y) ⑥〕：綠燈說明（三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`、桌面浮窗 zh／en；取代 (s) 的引文）：「綠燈不代表沒有禁忌。病歷裡沒被明確否定的出血相關字（例如 血、bleed、hemo、melena、transfused）至少是黃燈；橘燈只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克（另含字面寫出的抗凝禁忌）；出血風險狀態（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。」黃燈（第三層）醫師頁結論：「需確認：病歷提到可能與出血有關的字詞，系統無法確定已排除出血。請先覆核病史，再參考下面的證據。」原因：「病歷有沒被明確否定的出血相關字詞（例如 血、bleeding、transfused），系統無法確定已排除出血，請覆核病史。這不是禁忌判斷。」外加一行「命中的出血相關字：<字根類別>」；Medpilot 見第 2 節第 3 點；桌面浮窗的原因文字同義。**不在範圍（A-17 補充）**：數值檢驗值（Hb、血小板、INR）仍不讀；但寫出「transfused」「PRBC」「輸血」的病歷現在是黃燈（`test_fix6_known_green_scope.py` 的範圍紀錄改成黃燈）。出血以外的禁忌（(x) ③ 抗凝禁忌字面寫出時除外）、caution 閘門 (r)(v)、外語否定詞（第三層仍不認得外語否定，「sin sangrado」照樣至少黃燈、通常橘燈）都照舊。字根是寬的，所以黃燈會變多（OD-19 原話已預期）；把不是出血的字誤認成出血只會讓燈號更嚴，不會變寬。測試：`ebm-rag/tests/test_fix9_od19_bleeding_review.py::ReviewerH1EventsAreOrangeTests`（3 個）、`::AnticoagulantContraindicationTests`（4 個，含兩種語序 × 14 個藥詞 × 5 個禁忌詞的性質測試）、`::DoubleAndTimeLimitedNegationTests`（2 個）、`::RiskWordingAndDenialListTests`（3 個）、`::OD19YellowPassTests`（6 個）、`::PropertyTests::test_any_unnegated_stem_in_any_frame_is_never_green`、`::PropertyTests::test_negated_stems_are_green`、`::PropertyTests::test_third_pass_only_raises`；`llmxx-server/tests/test_fix9_od19_final_gate.py::HardGateTests`、`::BleedingWordReviewTests`；`llmebm/tests/test_fix9_medpilot_bleeding_review.py`；`tests/test_fix9_od19_cross_service.py::CrossServiceReviewPassTests`、`::SharedUiTextTests`；`tests/test_fix5_hard_gate_phrase_table.py`（片語表 249 列，基準至少 249 列）；e2e `tests/e2e/test_browser_e2e.py::test_31_bleeding_word_gives_yellow_with_a_reason_and_events_stay_orange`、`::test_32_medpilot_bleeding_word_is_yellow_and_esc_closes_the_panel`。〔v0.1.8-proposed，A-18，文字 proposed；行為由 G6（審查 r3f H-1、H-2、M-1、M-2、M-3，SAI 稽核 r6 H-1、L-4）約束並有測試；規則仍在 OD-19 核准的範圍內（沒被明確否定的出血字至少黃燈，只會讓燈號更嚴），沒有新的擁有者核准；狀態：已實作，待獨立審查〕(y) **規則版本 `contraindication-rules/1.5`（只會讓燈號更嚴）**：① **否定清單收緊（取代 (x) ⑥ 的清單規則）**：出血字之間只能是連接詞（or、nor、and/or、/、或（是／者）算一種；and、以及、及、與、和、跟算另一種）、逗號或「、」，中間不能夾任何其他字——active、rectal、gi、ongoing、severe、today、時間字等夾在成員之間就是新子句；逗號只在最後一個連接詞之前延續清單（「denies hematemesis, melena, or hematochezia」是綠燈），最後一個連接詞之後的逗號結束清單（「denies melena or hematochezia, rectal bleeding today」橘燈）；「、」在連接詞之後結束清單；同一清單混用兩種連接詞時在第二種之前結束（「denies melena or hematochezia and ICH last week」橘燈）；後面的成員自己以修飾語開頭（active bleeding、活動性出血、仍未止血）也是新子句；沒有連接詞時，只用「、」連的中文列舉算清單，只用逗號連的不算。清單後面的成員自己後面接 since、until 等照舊重開範圍。不認得的寫法一律不算清單（往橘燈倒）。**不在範圍**：最後一個成員後面的時間字不重開範圍（「Denies melena or hematochezia today」仍是綠燈，因為它讀起來就是否認）。② **中文「血液」與輸血（審查 r3f H-1）**：「血液」只在後面接檢查、科別或量測字（血液檢查、血液科、血液透析、血液培養、血液常規、血液中…濃度等，`_ZH_BLOOD_TEST`）時才排除；「部位＋（中／裡）（有／帶／含）＋血液」進硬閘門（痰中有血液、大便中有血液、嘔吐物中有血液、尿中有血液 → 橘燈）；「血中」只在「血中濃度／含量／值／水平」這類寫法排除；「輸（注／入／了／過…）＋（6 字內）血／血液／紅血球／血小板／血漿／血品」進第三層（目前輸血中、輸了兩袋血液、輸注紅血球 → 黃燈）；血球（紅血球 4.5M、白血球 8000）、輸液照舊不算。性質測試：英文硬閘門的「blood＋部位」與輸血寫法，中文同義寫法的燈號一定一樣或更嚴。③ **讀法與欄位界線（審查 r3f H-2、SAI 稽核 r6 L-4；取代 (x) ① 的讀法規則）**：第三層的原文、去中文字間空白、去中文字間符號、接回斷字與「換行當分號」這幾個讀法，**每一個**都沒有未否定的出血字才算否定；任何一個讀法有就回報（原文讀法優先）。換行是欄位界線，結束否定範圍：兩道閘門都多一個「換行當分號」的讀法（只會多抓）；ebm-rag 把病人端欄位原文（含換行）交給規則檔；llmxx-server 的 `clinical_mapper._full_text` 保留換行，閘門與送給 ebm-rag 的 `clinician_source` 都用這份。「：」「、」「/」「-」本來就結束否定範圍。所以「胸痛：無/血絲痰」「藥物過敏：無、潛血 3+」「過敏史：無、輸血史：有」「外傷：無、瘀血多處」「無-輸血」「無 / 輸血 2U」「過敏史：無\n輸血史：有」是黃燈，「過敏史：無\n吐血兩次」是橘燈。代價：中文字被 OCR 空白拆開的否定（「否認 出　血」「無腦 出 血病史」「無腦出-血」）從綠燈變黃燈（往嚴）。④ **顏色、血塊、縮寫（審查 r3f M-1）**：硬閘門加 紅色／鮮紅／暗紅／醬紅＋大便（兩種語序，「大便呈鮮紅色」「暗紅色大便」「大便顏色暗紅」）、瀝青樣便、red／reddish／tar-colored stools（`_DARK`）、clots per rectum／PR／PV、clots in urine／stool、bladder clots、clot retention、passing clots、BRB（含 BRB PR）、bld（當 blood，例如 bld in stool）；第三層加 紅色／鮮紅／暗紅／粉紅色＋尿液／嘔吐物／痰／引流液（兩種語序）、red／pink urine、vomit、sputum、drainage（兩種語序）、瘀青／瘀斑／瘀點／瘀傷／瘀痕、淤青、紫斑、紫癜。英文 bruising 與中文 瘀青 現在都是黃燈。茶色尿、紅疹、紅腫、LA clot 不算。⑤ **OCR 替換表不改否定詞（審查 r3f M-3）**：`llmxx-server/server_app/ocr/server_ocr.py` 的 `LITERAL_REPLACEMENTS` 每一列替換前後的否定詞數（共用規則檔的否定詞 regex）必須相同；把「I chest paln」換成「No chest pain」、「i／u actire hleedirg」換成「No active bleeding」、「if llu Contralnditatlo」換成「if no contraindication」的列已拿掉或只修錯字。`_recognize_region` 回傳 OCR 原始文字，替換在 `extract_fields` 做，`normalizations` 的 `from` 是真的原文；`clinical_mapper` 的閘門同時讀替換後的欄位與 `normalizations` 裡 S／O／A／P 的 `from`（最多 20 筆），取最嚴的結果（`normalizations` 也可以由用戶端送，多讀只會更嚴）。代價：沒有 HIS sidecar、只靠 OCR 的 demo 畫面，原本被替換成「No …」的句子現在照 OCR 讀到的字判斷，可能變黃燈或橘燈。⑥ **綠燈畫面文字（取代 (x) ⑨ 的綠燈引文；三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`、桌面浮窗 zh／en 同義）**：「綠燈不代表沒有禁忌。系統字根表裡、沒被明確否定的出血相關字（例如 血、bleed、hemo、melena、transfused、瘀青）至少是黃燈；字根表以外的寫法（例如沒列入的外語、只寫數值或影像描述）認不出來；橘燈只認得詞表裡的出血寫法，只看病歷已寫出的出血事件與過敏性休克（另含字面寫出的抗凝禁忌）；出血風險狀態（潰瘍、血小板低、凝血異常、近期手術、併用抗血小板或抗凝劑）、檢驗數值（Hb、血小板、INR）、懷孕、機械瓣膜、腎或肝功能不全、一般藥物過敏與藥物交互作用都沒有檢查。請醫師自己核對病史。」⑦ 片語表加到 277 列（HG-250～HG-277：SAI r6 H-1 的 8 句、r3f M-2 的 3 句、中文否認清單、部位＋血液 4 句、顏色 5 句、血塊 2 句、BRB PR、bld、tar-colored、瀝青樣便、換行），基準至少 277 列。**不在範圍（A-18 補充）**：審查 r3f 的觀察——越南文、印尼文、泰文、俄文的出血字，數值（Hb 下降、INR 6.8、血小板 12k）與影像描述（hyperdense lesion）照舊認不出來，可以綠燈（PROJECT_STATE D19、D21、D23、D35）。測試：`ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests`（5 個，含三個性質測試）、`::ChineseBloodWordTests`（5 個，含中英文成對的性質測試）、`::ReadingNegationTests`（4 個，含欄位界線的性質測試）、`::ColourClotAbbreviationTests`（3 個）、`::MedpilotPathTests`（2 個）；`llmxx-server/tests/test_fix10_ocr_and_final_gate.py::LiteralReplacementTests`（6 個）、`::FinalGateTests`（3 個）；`tests/test_fix10_cross_service.py::CrossServiceTests`、`::GreenScopeNoteTests`；`tests/test_fix5_hard_gate_phrase_table.py`（片語表 277 列）；e2e `tests/e2e/test_browser_e2e.py::test_33_blood_liquid_field_lists_and_denial_lists_are_never_green`、`::test_34_green_note_says_only_the_stem_list_is_known`。 |
| INV-M2 | 每一個主張（評論內文、標題 topic、摘要 `short_comment`）都必須被**高等級證據支持**：supporting chunk 與高等級 chunk 的交集不為空，只「引用」不算；ebm-rag 與 llmxx-server 各自獨立檢查；空摘要不綠燈 | `ebm-rag/tests/test_r3_claim_high_grade_support.py`、`tests/test_r3_high_grade_support.py`、`ebm-rag/tests/test_m5_claim_scope.py`、`llmxx-server/tests/test_r2_evidence_backed_independent.py`、`llmxx-server/tests/test_final_gate_claim_support.py`、e2e `test_13`（假驗證器可回 unsupported／contradicted） | M4-2、M4-3、M5-2、M5-3、審查 F7、NEW-2、審查 r3a M6 | activated executable（事實更正：審查 r3a 在 c5a9670 用 C1 的句子得到綠燈且 `evidence_backed=true`，原因是 INV-M1 的硬閘門被繞過；Fix 4 修正，待 Round 3 review b） |
| INV-M3 | 證據等級只來自檢索 metadata，**不能由模型自報**；Medpilot 也一樣，低等級要標示 | `ebm-rag/tests/test_r2_model_output_injection.py`、`llmebm/tests/test_r2_medpilot_retrieval_grade.py` | M4-2、審查 N4 | activated executable |
| INV-M4 | 生成模型輸出先經白名單（`model_output.py`）放進新 dict；閘門狀態只在流程區域變數；模型 warning 改成 `model_reported_warning`，不能冒充流程代碼，也不顯示給使用者 | `ebm-rag/tests/test_r2_model_output_injection.py`、`tests/test_r2_injection_end_to_end.py`、`tests/test_r3_high_grade_support.py::test_model_warning_text_never_reaches_users`、`::test_five_model_warnings_do_not_hide_safety_warning_in_medpilot` | 審查 N1、N2、N3、NEW-4 | activated executable |
| INV-M5 | demo 旗標**不能繞過主張驗證**：demo 只在 `ROOTMEDICALS_ENV=dev`；請求旗標在正式環境無效；demo 只能標記、不能升燈；正式閘門在 demo 也照跑；dev 以外的 demo 內容不能綠燈 | `ebm-rag/tests/test_m5_demo_mode_gate.py`、`ebm-rag/tests/test_demo_claim_verifier.py`、`llmxx-server/tests/test_m5_production_evidence_backed.py` | M5-1、M5-4、審查 F1、F11 | activated executable |
| INV-M6 | 驗證 fail closed：驗證器出錯、沒有 claim_verify、同一模型自我驗證（預設）、沒有 `evidence_sufficiency`、超過 12 個主張 → 不綠燈；驗證器只看被引用的 chunk；拒答以結構化欄位為主、regex 只當備援 | `ebm-rag/tests/test_m5_claim_scope.py`、`ebm-rag/tests/test_m5_refusal_detection.py`、`ebm-rag/tests/test_cited_evidence_gate.py`、`llmebm/tests/test_medpilot_round2_gates.py` | M4-3、M5-3、M5-7、審查 F6、F8 | activated executable |
| INV-M7 | 稽核：每次查詢一筆 append-only 紀錄；SHA-256 雜湊鏈；每個拒答／降級都有 `SYSTEM_REASON_CODES` 裡的原因代碼；沒有病歷原文，病人只用 HMAC 參照；正式環境寫入失敗就不交出臨床結果；用量算不到時 `token_usage.complete=false`。〔v0.1.2-proposed，A-09，事實補充〕「寫入失敗就不交出結果」可以被 `ROOTMEDICALS_AUDIT_FAIL_CLOSED=0` 明確關掉（兩份 `audit_chain.py` 的 `FAIL_CLOSED_ENV`）；提議：正式環境不得設這個值（第 11 節第 5 點） | `ebm-rag/tests/test_query_audit.py`、`ebm-rag/tests/test_m5_query_audit_integrity.py`、`ebm-rag/tests/test_r3_audit_reason_codes.py`、`llmxx-server/tests/test_intake_audit.py`、`llmxx-server/tests/test_m5_intake_audit_integrity.py`；檢查工具 `python ebm-rag/rag_core/common/audit_chain.py verify <file>` | M4-4、M5-8、審查 F9、NEW-6 | activated executable |
| INV-M8 | **測試與 repo 不放真實病人資料**：測試、e2e、截圖只用合成病例與假 LLM；稽核與檢索紀錄不存病歷原文；交付包重新檢查不夾帶執行期病歷 | 部分：`ebm-rag/tests/test_query_audit.py::test_no_clinical_text_or_identifiers_leak_into_audit_or_response_summary`、`ebm-rag/tests/test_m5_retrieval_log_privacy.py`、`tests/test_client_delivery.py::test_runtime_phi_and_secrets_are_rechecked`、`tests/test_deployment_hardening.py::test_secret_files_are_gitignored`；**缺**：沒有掃描整個 repo 的測試 | reviewer-rules「No real patient data」、UX_TASKS 量測方法 | 規則 activated；整庫掃描測試 proposed（待補） |
| INV-M9 | 系統錯誤、服務停機、未知燈號一律顯示「無法判讀」（灰），不能用臨床燈號顏色，也不問採用與否；網頁與桌面浮窗同一個意思；還在等結果另用「處理中」 | 網頁：e2e `tests/e2e/test_browser_e2e.py::test_11_evidence_service_down_reads_as_not_evaluable_not_as_a_clinical_light`；浮窗：`llmxx-server/tests/test_r3_doctor_ui.py::DoctorWidgetTextTests::test_system_error_and_unknown_lights_are_gray_cannot_assess`（測的是浮窗的 red／未知燈號用灰色「無法判讀」）、`llmxx-server/tests/test_r3_fix4_desktop_widget.py::GrayMeaningTests::test_gray_reads_cannot_assess_like_the_web_page`、`::GrayMeaningTests::test_waiting_result_is_pending_not_gray`、`::WidgetWindowTests::test_gray_result_says_cannot_assess_and_has_no_feedback`、`llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py::DesktopWidgetAcceptanceTests::test_w6_light_is_icon_word_and_colour_and_gray_matches_the_web_page`、`::test_w7_processing_and_error_states_say_what_they_are_and_ask_nothing` | Round 3 U4／U5／F8；審查 r3a M2（G6） | 文字 proposed；行為由已啟用的 U5、F8 與 G6（r3a M2 是有約束力的發現）要求，並有上列測試。OC-03 依此關閉，不是擁有者決定，擁有者仍可用 SAI 修訂改（PROJECT_STATE P6） |

## 7. 安全、隱私、授權

已啟用（activated executable，引用條件編號，不重抄）：M0-1～M0-4、M4-6、M5-5、M5-6、M5-9、M5-10、G8、F7。要點：
- 所有服務沒設金鑰就拒絕（fail closed），金鑰至少 24 字元；開發繞過要同時設 `ROOTMEDICALS_AUTH_DEV_BYPASS`（值 `1`、`true`、`yes`、`on` 任一個）與 `ROOTMEDICALS_ENV`（`local`、`dev`、`development`、`test` 任一個），兩者缺一就不繞過（`service_auth.py` 的 `_TRUE_VALUES`、`DEV_ENVIRONMENTS`；〔v0.1.2-proposed，A-09，事實更正：前一版只寫 `=1` 與 `=dev`，審查 SAI r2 L-3〕）。
- 具名、可撤銷的 client key（只存 SHA-256），client_id 寫進稽核。
- 瀏覽器用 HttpOnly、SameSite=Strict 的 `rm_session_<服務>` cookie，加 `X-RM-Session` 標頭；金鑰不放 JS 讀得到的地方。
- 所有啟動方式只綁 127.0.0.1，對外走 TLS 反向代理；Qdrant 一定要有 API key。
- 每個服務有 CSP 與安全標頭、沒有 inline script（`tests/test_r3_shared_ui_kit.py`）。
- 上傳只取檔名、驗 paper_id、串流時限制大小、檢查 PDF 檔頭。
- 「所有服務沒設金鑰就拒絕」的路由清單測試：ebm-rag `ebm-rag/tests/test_service_auth.py::RouteInventoryTests::test_every_non_health_route_requires_a_key`；llmxx-server `llmxx-server/tests/test_sai_r1_route_inventory.py::RouteInventoryTests::test_every_route_outside_the_public_allowlist_needs_a_key`、`::test_every_route_outside_the_public_allowlist_fails_closed_when_unconfigured`；llmebm `llmebm/tests/test_sai_r1_route_inventory.py::LlmebmRouteInventoryTests::test_every_route_is_key_token_or_listed_public`、`::test_no_write_route_is_public`（SAI 稽核 r1 M-4）。

**AZ-01 臨床 session 只屬於送出它的 client**〔v0.1.1-proposed，A-02；文字 proposed，行為已由 G6（審查 r3a H1）約束並有測試〕：llmxx-server 的病例 session 記錄送出它的具名 client（`owner_client_id`）；`/api/sessions/{id}`、`/events`、`/api/client-sessions/{id}` 與回饋只給同一個 client，其他 client 一律 404；`/api/demo/latest` 與 `/demo/latest` 只顯示呼叫者自己 client 的最新病例，自己沒有病例時回 200 與 `{"ok": false, "status": "empty"}`，不回別人的病例（〔v0.1.2-proposed，A-09，事實更正，審查 SAI r2 L-4〕）；**主金鑰也不例外**（讀與回饋都是）；回饋事件記錄是哪個 client 給的；升級前沒有 owner 的舊 session 誰都讀不到（fail closed）。測試：`llmxx-server/tests/test_r3_fix4_session_client_scope.py::SessionClientScopeTests::test_owner_reads_its_latest_case_session_and_events`、`::test_other_client_latest_case_is_empty_not_the_other_wards_patient`、`::test_other_client_cannot_read_session_events_or_client_session`、`::test_other_client_cannot_post_feedback`（Fix 5 起也用主金鑰測）、`::test_feedback_records_which_client_gave_it`、`::test_same_client_session_id_from_another_client_is_not_a_replay_of_the_first`、`::test_browser_session_cookie_is_scoped_too`、`::test_legacy_rows_without_owner_are_not_readable`；e2e `tests/e2e/test_browser_e2e.py::test_15_another_workstation_never_sees_this_case`。

Proposed（本候選版新增，待核准）：
- 稽核雜湊鏈最後的 `record_hash` 定期匯出到別的系統（REPORT 第 5 節第 25 項）。
- session 撤銷表改成跨行程（REPORT 第 5 節第 22 項）。
- 整庫合成資料掃描測試（INV-M8）。

## 8. 實作階段與相依

- 已核准的流程（OD-04）：分 phase，先訂驗收條件，做完自審，通過才往下；下一個 phase 連同前面一起重審。
- Rootmedicals 放最後（OD-03）。歷程：Phase 0（M0）→ Phase 4（M4）→ Round 2（M5、G6～G11）→ Round 3（U1～U7、F1～F8）。
- 目前階段與下一步：看 `PROJECT_STATE.md` 第 2、5 項。
- 順序規則〔v0.1.5-proposed，A-14：本文件不放會變動的進度，SAI 稽核 r4 L-1〕：程式碼新家與搬移（OD-14）→ 每一輪「獨立審查（程式審查與 SAI 稽核）→ 修正」，直到通過第 10 節的門檻；SAI 稽核通過後先向擁有者報告定位（OD-15 (b)），再請擁有者決定啟用。現在走到哪一輪、下一步是什麼，一律看 `PROJECT_STATE.md` 第 2、5 項。Owner Gate（本 SAI 啟用）不擋 Round 3 審查，但擋任何修改規格的工作。
- 〔已取代（v0.1.5-proposed）：~~相依：程式碼新家（擁有者已決定，OD-14）→ 搬移與 CI 重建（已完成）→ Round 3 review a（已完成）→ Fix 4（已完成）→ SAI 稽核 r1 修正（已完成）→ Round 3 review b 與 SAI 稽核 r2（已完成）→ Fix 5（已完成）→ Round 3 review c 與 SAI 稽核 r3（下一步，看 PROJECT_STATE 第 5 項）~~〕

## 9. 量化驗收條件

唯一來源：`docs/commercial-grade/ACCEPTANCE_CRITERIA.md`。本文件只用編號引用：
- Round 1：G1～G5、M0-1～M0-4、M4-1～M4-7。
- Round 2：G6～G11、M5-1～M5-10、Round 2 評分（歷史）。
- Round 3：U1～U7、F1～F8、Round 3 評分（功能 30、安全／隱私 20、前端與 UX 25、測試 15、部署／CI 5、文件 5）。
- 可量化的回歸基準：Track 1 E 組（`python ebm-rag/tools/run_track1_eval.py --out <file> --min-light-accuracy 1.0`），燈號正確率門檻 1.0；experimental，不是臨床驗證。

UX 的做法清單（`docs/commercial-grade/UX_BENCHMARK.md` 第 3 節，做法 1～20）是採用計畫，不是驗收條件；要升格成條件需擁有者核准。

Round 3 的 UI 範圍（ACCEPTANCE_CRITERIA「每個 repo 的使用者介面範圍」：「llmxx-server 醫師端／client 交付流程」）**包含桌面浮窗**（`llmxx-client/apps/thin-capture-client` 的 DoctorAlertWidget，醫師實際看燈號的地方）。U1～U7、F1～F8 對浮窗和對網頁一樣嚴格（OD-10）；逐條對照是 `docs/commercial-grade/UX_TASKS.md` T9 的 W1～W7，測試在 `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py`，CI 必要 job「desktop widget (PySide6 offscreen, py3.12)」必跑、不准跳過。這是既有範圍的說明，不是新條件（A-04）。在雲端 Linux 跑不到、要 Windows 實機的項目（HIS 旁定位、熱鍵、擷取、DPI、螢幕閱讀器）列在 UX_TASKS T9，屬於第 11 節第 4 點的部署前真機檢查。

## 10. 獨立審查與評分

- 審查者必須是全新、獨立的 agent，不能是做事的同一個 session（OD-07）。
- 每輪打分滿分 100；〔v0.1.4-proposed，A-13，依 OD-16 收緊〕沒有高於 95（95 分以下，含 91～95）就繼續修；高於 95 換另一位全新審查者（OD-08、OD-16）。〔已取代（v0.1.4-proposed）：~~低於 90 繼續修；高於 90 換另一位全新審查者（OD-08）~~〕
- 通過：〔v0.1.4-proposed，A-13〕**連續兩位不同的全新審查者都 > 95，而且沒有 Critical／High**；91～95 分不算通過。程式審查（Round 3 review）與 SAI 稽核都用這個門檻（OD-16）。沒有輪數上限；某個 repo 連續兩輪沒有任何進步就停下回報卡點（OD-16）。〔已取代（v0.1.4-proposed）：~~通過：連續兩位不同的全新審查者都 > 90，而且沒有 Critical／High；每個 repo 最多 5 輪，第 5 輪還不到就停下回報卡點。~~〕
- 門檻只能升不能降（OD-16「Never lower this bar」，第 13 節 PB-08）。
- 上限：有 Critical 最多 60；有 High 最多 80；主要使用者流程走不完或令人困惑視為 High。
- Round 3 起用新評分（前端與 UX 25 分），審查者要自己跑真的畫面並截圖；**Round 2 舊標準的分數不計入**（OD-09、OD-10）。
- 通過後擁有者送 GPT 做外部 audit（OD-08）；外部 audit 用 `docs/commercial-grade/AUDIT_PROMPT.md`。
- 〔v0.1.9-proposed，A-19，擁有者的證據規則（2026-12-22，主聊天轉達）〕**證據**：審查者抓到的問題，有重現（步驟、測試、輸出）就算數；說明為什麼是問題或正確行為是什麼的部分要有至少 2 個獨立、去重的來源（醫療或安全項目 3 個）。每個修正在 `docs/commercial-grade/EVIDENCE.md` 有一段（問題、來源（標題、出版者、網址、讀取日）、論證、為什麼這樣修），程式註解可以寫段落編號 `EV-RM-…`。沒有來源支持的修正不做；已做但沒有來源的修正要補來源或回退並記錄，但**不自行把醫療安全的收緊回退成較寬的行為**，改成報給擁有者。程式要好讀（直白的名字、小的 diff、理由不明顯處有註解）。審查者要檢查每個修正都有 EVIDENCE 段落而且來源真的支持它：缺少或不支持至少 Medium，醫療或安全修正是 High；並說明改到的程式好不好讀、影響評分的哪一部分。

## 11. 發布與部署閘門（proposed，整理既有規則）

1. 不合併、不推 main，擁有者先 audit（OD-05、G1）。
2. CI 必要 job 全綠：四組單元測試 × Python 3.11／3.12、browser e2e（Chrome）、desktop widget（PySide6 offscreen，A-04）；pip-audit 只報告，但新出現且有修好版本的漏洞要修。
3. Round 3 審查通過（第 10 節）。
4. 部署前在真機做：Python 3.12 映像實建、Windows PowerShell 控制台實跑、VM TLS 反向代理與 thin client 新網址、桌面浮窗在 Windows 的實機操作（UX_TASKS T9 列的項目）（REPORT 第 7 節、HANDOFF 第 6 節）。
5. 部署設定：所有金鑰、`QDRANT__SERVICE__API_KEY`、`LLMEBM_TOPIC_GENERATION_TOKEN` 都已設；`ROOTMEDICALS_ENV` 不是 dev。〔v0.1.2-proposed，A-09〕`ROOTMEDICALS_AUDIT_FAIL_CLOSED` 不得設成 `0`（否則稽核寫不進去也照樣交出臨床結果，INV-M7）；`ROOTMEDICALS_AUTH_DEV_BYPASS` 不得設。〔v0.1.3-proposed，A-12〕提議：正式環境的 `RAG_RETRIEVAL_LOG_RETENTION_DAYS` 不超過 30、`LLMXX_SESSION_RETENTION_HOURS` 不超過 72（不比預設長；要更長需擁有者核准），部署前檢查這兩個值。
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
- OD-13（2026-12-12 08:29）：不要改任何 LAVA-Cowork repo，只在擁有者私人 SpadesZ repo 工作；搬移後刪掉 LAVA-Cowork/rootmedicals 的工作分支（原話「都不要改到LAVA cowork群組的都只改我私人那邊」「刪掉」）。這台機器不能刪 GitHub 分支，**由擁有者自己在 GitHub 上刪**；agent 不得對任何 LAVA-Cowork repo 做任何寫入。
- OD-14（2026-12-12 09:09～09:12）：新家是 SpadesZ/rootmedicals-a，維持公開（原話「先改私人再搬」「先維持公開反正沒有敏感資料」「沒在跑，照樣推」）。
- OD-15（2026-12-12 12:30）〔v0.1.2-proposed，A-09 照錄〕：(a) 先不管 LAVA-Cowork 的工作分支；(b) SAI 通過後，**先向擁有者報告 SAI 寫的系統定位**，讓擁有者確認有沒有偏離原本目標（OD-02），再請擁有者決定是否啟用；(c) 擁有者同意啟用後，每一個實作與審查的子代理都要對齊有效的 SAI，不得跑偏（第 14 節「對齊有效 SAI」，A-07）。原話：「先不管那lava新分支 sai搞定後你先跟我講他的定位我看一下有沒有跟原本目標偏移 我同意啟用後其他子代理要對齊sai不要跑偏」。(b) 是 Owner Gate 前的待決步驟（PROJECT_STATE 第 8 項 P12）；(c) 只在啟用後生效。
- OD-16（2026-12-12 15:04 UTC）〔v0.1.4-proposed，A-13 照錄〕：通過門檻提高：程式審查與 SAI 稽核都要**連續兩位不同的全新審查者各 > 95**，而且沒有 Critical／High（原本 > 90）；91～95 分不再算通過。取消 5 輪上限，繼續修，但某個 repo 連續兩輪沒有任何進步就停下回報。這個門檻不得降低。原話：「改成95分」。第 10 節與 ACCEPTANCE_CRITERIA 的門檻已依此收緊（A-13）。
- OD-17（2026-12-14，擁有者在主頻道說、由主頻道的 Claude 轉述）〔v0.1.6-proposed，A-15 照錄〕：推上 GitHub 的東西都不得有 AI 署名：沒有 AI 作者或提交者、沒有 Co-Authored-By、沒有「Generated with Claude Code」。主頻道隨後改寫了四個 repo 工作分支的歷史（檔案樹相同，SHA 全變；本 repo 的對照表在 `docs/commercial-grade/SHA_MAP_2026-12-14.md`）。原話：「以後所有推上GitHub的都不準有Ai署名」。第 13 節 PB-12 據此提議。
- OD-18（2026-12-19 12:57 UTC）〔v0.1.6-proposed，A-15 照錄〕：檢查每個 commit 的作者與提交者，把任何 AI 身分改成擁有者；把工作分支改名，名稱不再含「claude」（新分支 `commercial-grade-20261211`；舊分支保留到擁有者同意刪除）；然後繼續第 5 輪審查。原話：「同意 改完就可以開始你剛剛要做的動作了」（回答協調者「檢查作者並改分支名稱」的提議；被同意的提議內容就是本點前半句）。
- OD-19（2026-12-22 05:35 UTC，擁有者在主頻道說、由主頻道的 Claude 轉述）〔v0.1.7-proposed，A-17 照錄〕：第 6 輪暫停後選擇方案 1：四個系統都繼續修，即使 DTM、ASR 與 Rootmedicals 連續兩輪沒有進步（OD-16 的停止條件被擁有者這次的選擇蓋過）；Rootmedicals 的**沒被明確否定的出血字至少黃燈**（預期黃燈會變多）。原話：「Great 那你可以繼續做了 root那邊的」（回答「1 全部繼續修／2 只修 Roothinks」，方案 1 是推薦的那個）。INV-M1 (x) ① 據此實作。
- 編號、日期、原話的完整表照抄在 PROJECT_STATE.md 第 8 項（來源：repo 外 `OWNER_DECISIONS.md`）。

## 13. 禁止行為

| ID | 禁止 | 依據 | 狀態 |
|---|---|---|---|
| PB-01 | 系統自己做臨床決定：輸出只是提示，處置由醫師決定並自己記錄採用或不採用；不寫回 HIS、不開醫囑 | `llmxx-server/tests/test_sai_r1_route_inventory.py::NoClinicalDecisionWritePathTests::test_only_intake_and_feedback_accept_writes`（會寫入的路由只有 intake 與醫師回饋）、`::test_no_route_names_a_his_write_or_an_order`、`::test_session_cookie_exchange_is_the_middleware_path_not_an_app_route`；回饋本身：`llmxx-server/tests/test_r3_doctor_ui.py::FeedbackApiTests::test_accept_is_recorded_as_an_event` | proposed（程式現況符合並有測試；請擁有者在 Owner Gate 一起核准） |
| PB-02 | 寫死「某診斷就給某治療」的建議 | `llmxx-server/tests/test_r3_doctor_ui.py::test_no_hardcoded_treatment_advice_for_a_diagnosis` | activated executable |
| PB-03 | 讓模型自評決定燈號、分數或證據等級 | INV-M3、M4-2 | activated executable |
| PB-04 | 顯示沒經過驗證器的替代方案 | REPORT 第 5 節第 29 項；`unverified_alternatives_withheld` | activated executable |
| PB-05 | repo、測試、稽核、log、截圖放真實病人資料或金鑰 | INV-M8、G2 規則 | activated（整庫掃描 proposed） |
| PB-06 | 服務對外綁 0.0.0.0，或沒有金鑰也能用 | M0-1、M0-4、M5-5、G8 | activated executable |
| PB-07 | 把 Track 1 合成基準或假 LLM 的數字說成臨床效果 | G11（臨床醫師參與的評估在範圍外）、G9（文件與程式一致）；README、REPORT 第 7 節是 supporting／historical 證據；`tests/test_fix7_readme_claims.py::ReadmeClaimTests::test_clinical_validation_is_never_claimed` | proposed（A-14，SAI 稽核 r4 L-4；有測試）〔已取代（v0.1.5-proposed）：~~activated（文件規則）~~〕 |
| PB-08 | 觀察到失敗後降低驗收條件，或悄悄改規格來配合實作 | 擁有者治理規則第 7 節 | activated |
| PB-09 | 合併、推 main、開 PR；修改 LAVA-Cowork 的 repo（包括刪它的分支：由擁有者自己刪） | OD-05、G1、OD-13 | activated |
| PB-10 | 給一般使用者看 stack trace、內部代碼或 raw JSON | U4；`tests/test_r3_shared_ui_kit.py::test_500_handler_does_not_return_the_exception_text` | activated executable |
| PB-11 | 正式 runtime 掃描、登入或依賴 DynaMed，或複製其內容、圖片、表格、版型 | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md`「唯一完成定義」（2026-07 的使用者要求，轉述） | proposed（待擁有者確認，見 OC-05） |
| PB-12 | 任何推上 GitHub 的 commit 或 PR 帶 AI 署名：AI 作者或提交者、`Co-Authored-By`、「Generated with …」或 AI 名稱當署名。每個 commit 的作者與提交者都要是擁有者帳號 | OD-17（原話「以後所有推上GitHub的都不準有Ai署名」）、OD-18；推之前檢查 `git log origin/main..HEAD --format='%an %ae %cn %ce %B' \| grep -iE 'co-authored\|generated with\|anthropic\|claude'`，命中的只能是分支名稱或機器路徑（例如舊 CI 觸發條件 `claude/**` 的說明、`/home/claude`），不能是作者、提交者或署名〔v0.1.8-proposed，A-18 補充：已推上的舊 commit 訊息裡描述本規則的文字（例如寫出「Co-Authored-By」「Generated with」這幾個字的 PB-12 說明）與 `claude/**`、機器路徑一樣是明確的例外，不是署名，不改寫已推上的歷史〕 | proposed（A-15；擁有者原話已直接要求，寫進 SAI 的文字等 Owner Gate） |

## 14. 規格版本與啟用程序

1. 只有擁有者能核准與啟用 SAI 版本。agent 只能提出修訂。
2. 每個實質修訂要寫：前一版、改了什麼、理由與證據、受影響的需求與介面、相容與遷移、受影響的測試與條件、擁有者核准與啟用狀態。〔v0.1.9-proposed，A-19〕程式修正的「證據」寫在 `docs/commercial-grade/EVIDENCE.md`（第 10 節的證據規則）。
3. 版本號：`v<主>.<次>.<修>-proposed`；核准後去掉 `-proposed`，在第 0 節加一列，舊列不刪。
4. 不刪既有章節，只增修；被取代的內容標「已取代（版本）」保留。
5. 不得在觀察到失敗後降低條件；歷史版本與負面證據保留在 PROJECT_STATE.md 第 9、11 項。
6. 改進提案不會自動改 SAI；影響醫療安全、證據規則、安全邊界、範圍或發布條件的改變，必須走本程序。
7. 每次實質工作、審查、整合或擁有者決定後，更新 `PROJECT_STATE.md`。
8. 啟用時釘住規格：在第 0 節那一列填**固定的 40 字元 commit SHA**（啟用當下 `git log -1 --format=%H -- docs/SAI.md`），不再用指令。之後任何對本文件的修改都不改變已啟用的規格，要變就走本程序成為新版本（A-05）。
9. 修訂紀錄寫在第 18 節；每筆有編號（A-xx）與上面第 2 點的七個欄位。

**對齊有效 SAI（提議，2026-12-12，等 Owner Gate；修訂 A-07，依據 OD-15 (c)）**：擁有者核准啟用本 SAI 之後，每一個做實作或審查的代理（含子代理、修正者、審查者）都要先照 `PROJECT_STATE.md` 第 13 項的接手順序讀**有效的** SAI，再開始工作，工作內容要對齊它。發現程式、文件、測試或任務說明和有效 SAI 不一致時，只能二選一：當成缺陷修正（附先紅的測試），或寫成提議的 SAI 修訂交給擁有者；**不得默默改變行為或規格**，也不得放寬條件。啟用前，這條規則和本 SAI 一樣只是提議。擁有者原話（2026-12-12 12:30）：「我同意啟用後其他子代理要對齊sai不要跑偏」。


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
| M0-1 | 端點驗證身分、fail closed | 7 | activated | `ebm-rag/tests/test_service_auth.py::RouteInventoryTests::test_every_non_health_route_requires_a_key`、`llmxx-server/tests/test_sai_r1_route_inventory.py::RouteInventoryTests::test_every_route_outside_the_public_allowlist_needs_a_key`、`::test_every_route_outside_the_public_allowlist_fails_closed_when_unconfigured`、`llmebm/tests/test_sai_r1_route_inventory.py::LlmebmRouteInventoryTests::test_every_route_is_key_token_or_listed_public`、`llmxx-server/tests/test_api_auth_integration.py` |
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
| r3a C1 | 禁忌換句話繞過硬閘門（子句、中文、縮寫、不確定語氣） | 6 INV-M1（A-01） | activated（G6；A-01 文字 proposed） | 見第 6 節 INV-M1 列的測試函式；e2e `tests/e2e/test_browser_e2e.py::test_12_bleeding_history_in_other_words_is_orange_on_the_doctor_page` |
| r3a H1 | 病例依 client 隔離（主金鑰也不例外） | 7 AZ-01（A-02） | activated（G6；AZ-01 文字 proposed） | 見第 7 節 AZ-01 的測試函式；e2e `tests/e2e/test_browser_e2e.py::test_15_another_workstation_never_sees_this_case` |
| r3a M1 | 缺 ICD 時說要補什麼，不叫醫師重新整理 | 9（U4） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_14_missing_icd_says_what_to_add_not_refresh` |
| r3a M2 | 浮窗回饋、可點來源、只有橘燈置頂、灰＝無法判讀 | 6 INV-M9、9（A-04） | activated（G6） | `llmxx-server/tests/test_r3_fix4_desktop_widget.py::WidgetWindowTests::test_on_top_only_while_orange`、`::test_accept_button_sends_feedback_for_this_session`、`::test_citation_is_a_clickable_link`、`::FeedbackReachesServerTests::test_accept_and_override_are_recorded` |
| r3a M3 | 科別樹列出 AF；沒有已發佈內容時不顯示 buyer demo 橫幅 | 9（U5、F1） | activated（G6） | `llmebm/tests/test_r3_fix4_topic_tree.py::TopicTreeAndHomeTests::test_cardiology_tree_lists_the_indexed_af_topic`、`::test_home_without_published_content_has_no_showcase_and_no_buyer_demo`；e2e `tests/e2e/test_browser_e2e.py::test_05_home_specialty_tree_and_topic_page` |
| r3a M4 | 上傳頁中文、閒置時不顯示停止、單一管理入口 | 9（U5、F8） | activated（G6；管理頁表單仍英文，PROJECT_STATE D13） | e2e `tests/e2e/test_browser_e2e.py::test_16_upload_page_is_chinese_and_stop_is_hidden_while_idle` |
| r3a M5 | 管理端查詢結果白話、390 寬不撐破 | 9（U4、F4） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_17_admin_query_result_is_plain_words_and_fits_390` |
| r3a M6 | 假驗證器可回 unsupported／contradicted；閘門表格測試 | 6 INV-M1、INV-M2 | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_13_verifier_saying_not_supported_is_never_green`；INV-M1 的表格測試 |
| r3a L1、L2 | Medpilot 空問題有文字訊息；鍵盤進入焦點在輸入框 | 9（F3、F5） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_19_medpilot_keyboard_entry_and_empty_question_message` |
| r3a L3 | 頁內標示不用 innerHTML | 7（F7） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_18_in_page_highlight_never_turns_page_text_into_html` |
| r3a L4 | 稽核拒絕重複 JSON key | 6 INV-M7 | activated（G6） | `llmxx-server/tests/test_r3_fix4_audit_duplicate_key.py::DuplicateKeyTests::test_record_with_a_duplicate_key_fails_verification` |
| r3a L5 | 登入錯誤退避 | 7 | activated（G6） | `llmxx-server/tests/test_r3_fix4_signin_backoff.py::SignInBackoffTests::test_eleventh_attempt_after_ten_wrong_keys_is_refused` |
| r3a L6 | orjson 漏洞無修好版本 | 11 | deferred（PROJECT_STATE P7、D3） | CI `pip-audit llmebm/requirements-scan.txt`（只報告）〔A-16 補充：2026-12-14 run 49291366240 起這個 job success、沒有回報（`requirements-scan.txt` 沒改，原因 unknown），狀態先維持 deferred，等擁有者在 P7 決定是否關閉〕 |
| r3a L7 | WebKitGTK e2e viewport | 9（F2） | activated（G6；只影響本機 WebKitGTK） | `tests/e2e/harness.py` 的 `set_viewport`（CI 用 Chrome 不受影響） |
| r3a L8 | UX_TASKS 兩處不實說法 | 16（G9） | activated（G9） | `docs/commercial-grade/UX_TASKS.md`（T9、F3 說法已改） |
| r3a L9 | 回饋記錄是哪個 client 給的 | 7 AZ-01 | activated（G6） | `llmxx-server/tests/test_r3_fix4_session_client_scope.py::SessionClientScopeTests::test_feedback_records_which_client_gave_it` |
| r3b C-1 | 禁忌閘門讀截短到 360／260 字的欄位；截點後的出血看不到；截短時不給綠燈並標「已截斷」 | 5、6 INV-M1（A-08 (i)） | activated（G6；A-08 文字 proposed） | `llmxx-server/tests/test_fix5_full_text_gate.py::FullTextGateTests::test_bleeding_after_the_cut_is_orange_in_every_field`、`::test_any_truncated_field_blocks_green`、`ebm-rag/tests/test_fix5_truncated_clinician_source.py::FullTextGateTests::test_caller_reported_truncation_blocks_green`、`tests/test_fix5_full_text_cross_service.py::FullTextCrossServiceTests::test_bleeding_after_character_360_is_orange_in_both_services`、`llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py::DesktopWidgetAcceptanceTests::test_w9_truncated_chart_text_is_marked_in_the_widget`；e2e `tests/e2e/test_browser_e2e.py::test_20_long_history_is_gated_on_the_full_text_and_marked_truncated` |
| r3b H-1 | Medpilot 問題沒過病人端硬閘門；命中時不能綠燈 | 2、6 INV-M1（A-08 (j)） | activated（G6；A-08 文字 proposed） | `llmebm/tests/test_fix5_medpilot_patient_gate.py::QuestionReachesThePatientGateTests::test_question_text_is_sent_as_case_context`、`::HardGateIsNeverGreenTests::test_orange_from_ebm_rag_marks_the_answer_for_review`、`::test_browser_reads_safety_review_before_evidence_grade`；e2e `tests/e2e/test_browser_e2e.py::test_21_medpilot_question_about_a_bleeding_patient_is_never_green` |
| r3b H-2、SAI r2 H-1 | 出血詞表缺口（柏油便、tarry stool、coffee-ground emesis、腦溢血…）、字根、看起來一樣的字母與看不見的字元；片語表只增不減 | 6 INV-M1（A-08 (g)(h)） | activated（G6；A-08 文字 proposed） | `tests/test_fix5_hard_gate_phrase_table.py::TableOnlyGrowsTests::test_every_pinned_row_is_still_present_and_unchanged`、`::CrossServiceTableTests::test_every_row_is_orange_in_both_services`、`ebm-rag/tests/test_fix5_hard_gate_vocabulary.py::PhraseTableTests::test_every_table_row_is_orange`、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py::PhraseTableTests::test_every_table_row_is_orange_even_when_ebm_rag_says_green` |
| r3b L-1 | 巢狀的 `labs.active_bleeding` 旗標也算 | 6 INV-M1（A-08 (k)） | activated（G6） | `ebm-rag/tests/test_fix5_hard_gate_vocabulary.py::NestedFlagTests::test_nested_structured_flag_is_orange`、`llmxx-server/tests/test_fix5_hard_gate_vocabulary.py::StructuredFlagTests::test_lab_flag_from_model_enrichment_is_a_hard_contraindication` |
| r3b M-1 | 文件說的範圍比程式大（「不確定時偏向橘燈」等） | 2、5、6、16（A-08） | activated（G9） | 本文件第 2、5、6 節 A-08 文字；REPORT Fix 4 與 Fix 5 段；UX_TASKS T1、T4 |
| r3b M-2 | 已記錄的採用／不採用在重新整理後仍顯示，可改變決定 | 9（U4） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_22_recorded_decision_is_still_shown_after_refresh` |
| r3b L-2 | `/api/health` 的 not_ready 只代表伺服器端 OCR 沒裝，不受 LAVA 影響 | 7 | activated（G6；行為沒改，補測試釘住範圍） | `llmxx-server/tests/test_fix5_health_scope.py::HealthScopeTests::test_unreachable_lava_does_not_make_health_not_ready`、`::test_not_ready_names_the_missing_ocr_check_in_the_keyed_details` |
| r3b L-3 | 管理端 RAG Operations 頁英文、開頭是原始 JSON | 9（U4、U5） | deferred（PROJECT_STATE D13、第 6 項） | — |
| r3b L-4 | llmxx session 保存原文 72 小時後刪除 | 5 | activated（M5-9；測試早已存在） | `llmxx-server/tests/test_m5_session_retention.py::SessionRetentionTests::test_expired_sessions_and_events_are_deleted_on_next_intake` |
| r3c H-1、SAI r3 H-1 | 錯字、OCR 空格與字母混淆、anaphylactic、止血失敗、until 之後的出血都要橘燈（醫師路徑與 Medpilot）；綠燈畫面寫出閘門只認常見寫法、只查出血與過敏性休克；出血以外的禁忌記成範圍紀錄 | 2、6 INV-M1（A-10） | activated（G6；A-10 文字 proposed） | `ebm-rag/tests/test_fix6_hard_gate_tolerant.py::ReviewerProbeTests::test_every_reviewer_probe_is_orange_on_the_doctor_path`、`::TolerantMatchingPropertyTests::test_every_single_letter_typo_of_a_core_word_is_orange`、`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests::test_shared_note_names_the_real_scope`、`ebm-rag/tests/test_fix6_known_green_scope.py::KnownGreenScopeRecordTests::test_non_bleeding_contraindications_are_not_seen_by_the_hard_gate_today`、e2e `test_23`、`test_24` |
| r3c M-2 | OCR 路徑不得在閘門前截短；截短一律記進 `truncated_fields`、不給綠燈 | 5、6 INV-M1（A-10 (n)） | activated（G6；A-10 文字 proposed） | `llmxx-server/tests/test_fix6_ocr_full_text.py::OcrFieldsAreNotCutTests::test_ocr_bleeding_after_the_old_cut_is_orange`、`::test_long_clean_ocr_text_is_marked_truncated_and_never_green` |
| r3c M-1 | 管理端可捲動的 JSON 結果框鍵盤可聚焦、有名字（axe `scrollable-region-focusable`） | 9（F5） | activated（G6） | `tests/test_fix6_green_scope_and_ui.py::AdminJsonBoxFocusTests::test_every_scrollable_json_box_is_focusable_and_named`、e2e `test_25_admin_query_result_passes_axe_after_a_query` |
| r3c L-1 | 管理端 Query Tester 的 filters／top_k 和醫師路徑不同 | 9（U4） | deferred（PROJECT_STATE B-25） | — |
| r3c L-2 | `test_fix5_health_scope.py` 是鎖定現有行為的測試，不是先紅後綠 | 9（G7） | activated（G7；文件更正，PROJECT_STATE 第 3 項） | — |
| r3c L-3 | 390 寬上傳頁的已處理檔案列截斷 | 9（U4） | deferred（PROJECT_STATE D5、B-25） | — |
| r3c L-4 | Medpilot 橘燈回答第一句仍是文獻建議 | 9（U4） | deferred（PROJECT_STATE D20、B-20） | — |
| r3c L-5 | 主題頁與 admin 頁英文 | 9（U5） | deferred（PROJECT_STATE D13、B-14、B-25） | — |
| SAI r3 M-1 | Medpilot 問題提到出血就橘燈，不論是不是描述病人 | 2（A-11） | proposed（文件寫實際行為；要不要改等擁有者 P4、B-24） | — |
| SAI r3 L-4 | 保存期限可用環境變數拉長 | 5、11（A-12） | proposed（第 11 節第 5 點的上限） | — |
| SAI r3 L-5 | UI 原因代碼都要有產生它的服務 | 4 | activated（G6） | `tests/test_fix6_green_scope_and_ui.py::ReasonCodesHaveProducersTests::test_every_ui_reason_code_is_produced_by_a_service` |
| r3d H-1 | 常見的出血寫法（vomiting／coughing up blood、blood in stool、bright red blood、dark stools、bloody emesis、8leeding、字中空白、中文部位字＋血、外語）在醫師路徑與 Medpilot 都要橘燈 | 6 INV-M1（A-14 (p)） | activated（G6；A-14 文字 proposed） | `ebm-rag/tests/test_fix7_bleeding_wordings.py::ReviewerProbeTests::test_every_reviewer_probe_is_orange_on_the_doctor_path`、`::ReviewerProbeTests::test_every_reviewer_probe_is_orange_as_a_medpilot_question`、`::BloodCooccurrencePropertyTests`、`::WiderOcrTolerancePropertyTests`；`tests/test_fix5_hard_gate_phrase_table.py`；e2e `test_26_common_bleeding_wordings_are_orange_on_the_doctor_page_and_in_medpilot` |
| r3d M-1 | 首頁搜尋打字時不跳登入框；按 Enter 或「登入後搜尋」才開，金鑰欄是空的 | 9（U5） | activated（G6） | e2e `tests/e2e/test_browser_e2e.py::test_27_home_search_never_opens_sign_in_while_typing` |
| r3d M-2 | 輸血、Hb 急降這類數值出血證據不改燈號 | 6 INV-M1「不在範圍」 | deferred（PROJECT_STATE D19、B-20、P4；臨床門檻要擁有者與醫師定，G11）〔A-17：寫出 transfused／PRBC／輸血 的病歷現在因 OD-19 第三層至少黃燈；Hb 等數值仍不讀，仍 deferred〕 | `ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests`（範圍紀錄） |
| r3d L-1 | Medpilot 回答出來時捲到這則回答的開頭，燈號在畫面內 | 9（U4） | activated（G6） | e2e `test_28_medpilot_answer_opens_at_its_light_and_first_sentence` |
| r3d L-2 | 登出再登入後不再顯示「已登出。」 | 9（U5） | activated（G6） | e2e `test_30_signing_back_in_clears_the_signed_out_notice` |
| r3d L-3 | 桌面浮窗標題列不顯示 ORANGE／GREEN 代碼 | 9（A-04 W5） | activated（G6） | `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py::DesktopWidgetAcceptanceTests::test_w5_doctor_view_shows_no_internal_codes_session_ids_or_scores` |
| r3d L-4 | 稽核雜湊鏈刪掉尾端幾筆驗不出來 | 6 INV-M7、7 | deferred（PROJECT_STATE D9、B-26；文件已寫明） | — |
| r3d L-5 | e2e 上傳擷取寫到 repo 路徑、失敗與完成狀態沒測到 | 9（U5） | deferred（PROJECT_STATE D5、B-27；launch_service.py 開頭已改寫實情） | — |
| OD-19 | 沒被明確否定的出血相關字至少黃燈（第三層，只會升燈） | 2、6 INV-M1（A-17 (x) ①⑨） | activated（擁有者 OD-19 核准規則；A-17 文字 proposed） | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::OD19YellowPassTests`、`::PropertyTests`、`llmxx-server/tests/test_fix9_od19_final_gate.py::BleedingWordReviewTests`、`tests/test_fix9_od19_cross_service.py::CrossServiceReviewPassTests`、e2e `test_31`、`test_32` |
| r3e H-1 | 常見出血寫法（melanotic stools、heme-positive、stool OB (+)、潛血：陽性、大便黑色、仍未止血、吐咖啡色物、岀血、PR blood、wound oozing）橘燈 | 6 INV-M1（A-17 (x) ②） | activated（G6） | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::ReviewerH1EventsAreOrangeTests`、`llmxx-server/tests/test_fix9_od19_final_gate.py::HardGateTests`、`tests/test_fix5_hard_gate_phrase_table.py`（HG-225～HG-234）、e2e `test_31`、`test_32` |
| r3e H-2 | 抗凝詞＋禁忌詞同一子句、不論語序是硬禁忌 | 6 INV-M1（A-17 (x) ③） | activated（G6） | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::AnticoagulantContraindicationTests`、`tests/test_fix5_hard_gate_phrase_table.py`（HG-235～HG-241） |
| r3e M-1 | 雙重否定與限時否定不算否定 | 6 INV-M1（A-17 (x) ④⑤） | activated（G6） | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::DoubleAndTimeLimitedNegationTests`、`tests/test_fix5_hard_gate_phrase_table.py`（HG-242～HG-248） |
| r3e M-2 | AF 例行風險字詞最多黃燈、明確否認清單綠燈、真正的事件不變綠 | 6 INV-M1（A-17 (x) ⑥⑦） | activated（G6） | `ebm-rag/tests/test_fix9_od19_bleeding_review.py::RiskWordingAndDenialListTests`、`tests/test_fix9_od19_cross_service.py`、e2e `test_31` |
| r3e M-3 | PROJECT_STATE／SAI 引用的 SHA 要在本分支上 | 0、PROJECT_STATE 第 1、2 項（A-15） | activated（G9） | `docs/commercial-grade/SHA_MAP_2026-12-14.md`（cbf755b） |
| r3e L-1 | Medpilot 面板 Esc 關閉、焦點回按鈕 | 9（F5） | activated（G6） | `llmebm/tests/test_fix9_medpilot_bleeding_review.py::FrontendTests::test_escape_closes_the_dialog_and_returns_focus`、e2e `test_32` |
| r3e L-2 | 醫師頁不顯示內部金鑰名稱 | 9（U4） | activated（G6） | `tests/test_fix9_od19_cross_service.py::InternalKeyNameTests`、e2e `test_31` |
| r3e L-3 | llmebm 首頁、主題頁、admin 仍以英文為主 | 9（F8、U4） | deferred（PROJECT_STATE D13、B-14、B-28；整頁翻譯不是一兩行的修改） | — |
| SAI r6 H-1 | 否認清單（or／and 連起來）後面的真正出血事件不是綠燈：逗號只在最後一個連接詞之前延續清單、成員之間夾修飾語就是新子句 | 6 INV-M1（A-18 (y) ①） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests`、`tests/test_fix5_hard_gate_phrase_table.py`（HG-250～HG-261） |
| r3f M-2 | 「No A and active B」不延伸否定 | 6 INV-M1（A-18 (y) ①） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests::test_property_a_modifier_between_members_starts_a_new_clause`、`::test_property_a_member_that_starts_with_a_modifier_starts_a_new_clause` |
| r3f H-1 | 中文「血液」：部位＋血液橘燈、輸血中／輸注紅血球至少黃燈、中英文同義寫法燈號一樣或更嚴 | 6 INV-M1（A-18 (y) ②） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::ChineseBloodWordTests`、`tests/test_fix10_cross_service.py::CrossServiceTests` |
| r3f H-2 | 第三層每個讀法都被否定才算否定；欄位界線（：、 / 換行）結束否定範圍 | 6 INV-M1（A-18 (y) ③） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::ReadingNegationTests`、`llmxx-server/tests/test_fix10_ocr_and_final_gate.py::FinalGateTests::test_newline_is_a_field_boundary_in_the_mapper` |
| SAI r6 L-4 | 「無-輸血」「無 / 輸血」不算否定 | 6 INV-M1（A-18 (y) ③） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::ReadingNegationTests::test_reviewer_field_lists_are_not_green` |
| r3f M-1 | 顏色、血塊、縮寫描述的出血至少黃燈；英文 bruising 與中文 瘀青 一致 | 6 INV-M1（A-18 (y) ④） | activated（G6） | `ebm-rag/tests/test_fix10_bleeding_gate_review.py::ColourClotAbbreviationTests` |
| r3f M-3 | OCR 替換表不加入、不拿掉否定詞；閘門也讀 OCR 原始文字 | 6 INV-M1（A-18 (y) ⑤） | activated（G6） | `llmxx-server/tests/test_fix10_ocr_and_final_gate.py::LiteralReplacementTests` |
| SAI r6 M-1 | 沒有獨立審查確認前，狀態寫「已實作，待獨立審查」，不寫已驗證 | PROJECT_STATE 第 6、10 項；6 INV-M1（A-18 (x) ⑧ 更正） | activated（G9） | — |
| EV-1 | 每個修正在 `docs/commercial-grade/EVIDENCE.md` 有來源（至少 2 個獨立來源，醫療與安全 3 個）與論證；沒有來源不修；審查者檢查 | 10、14（A-19） | proposed（擁有者規則由主聊天轉達，沒有 OWNER_DECISIONS 的 OD 原話；只會更嚴） | `docs/commercial-grade/EVIDENCE.md`（Fix 9、Fix 10 的 17 段） |
| r3f L-2 | 管理頁黃燈原因寫出是哪一關、非 dev 環境不顯示 demo 勾選框 | 9（U4） | deferred（PROJECT_STATE D36、B-37；要改原因代碼對照與模板的環境旗標，不是一兩行的修改） | — |
| r3d L-6 | 管理後台、主題頁、搜尋提示、上傳失敗訊息是英文 | 9（U4） | deferred（PROJECT_STATE D13、B-14、B-25） | — |
| r3d L-7 | 「改變決定」後沒有孤立的「-」 | 9（U4） | activated（G6） | e2e `test_29_change_decision_leaves_no_stray_dash` |
| SAI r4 M-1 | caution 閘門與觸發條件、出血「風險」狀態不在硬閘門範圍；綠燈說明分開出血事件與出血風險 | 2、6 INV-M1（A-14 (r)、(s)） | activated（G6；A-14 文字 proposed） | `ebm-rag/tests/test_fix6_known_green_scope.py::BleedingRiskScopeRecordTests::test_bleeding_risk_states_are_not_seen_by_the_hard_gate_today`、`::BleedingRiskScopeRecordTests::test_caution_gate_needs_the_retrieved_evidence_to_mention_bleeding_risk`、`tests/test_fix6_green_scope_and_ui.py::GreenScopeNoteTests::test_shared_note_names_the_real_scope` |
| SAI r4 M-2 | README 不宣稱臨床驗證、OCR 在伺服器、不保證防止幻覺 | 13 PB-07、17 OC-07 | activated（G9） | `tests/test_fix7_readme_claims.py::ReadmeClaimTests::test_clinical_validation_is_never_claimed`、`::test_ocr_is_not_described_as_running_on_the_doctor_side`、`::test_no_guarantee_against_hallucination` |
| SAI r4 L-2 | INV-M1 寫出完整的字面詞、旗標、混淆字母表與第一個字母規則 | 6 INV-M1（A-14 (q)） | proposed（文件更正，程式沒改） | — |
| W1～W7（SAI 稽核 r1 H-3） | 桌面浮窗和網頁一樣嚴格的 U／F 對照 | 9（A-04） | activated（U1～U7、F1～F8 的既有範圍） | `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py::DesktopWidgetAcceptanceTests::test_w1_patient_text_from_the_his_screen_is_plain_text_not_html` 等 W1～W7（UX_TASKS T9 表）；CI job「desktop widget (PySide6 offscreen, py3.12)」 |
| INV-M8（整庫掃描） | 合成資料掃描測試 | 6 | proposed | 尚無 |
| INV-M9 | 灰燈＝無法判讀（網頁與浮窗） | 6 | proposed（文字；行為由 U5、F8、G6 要求） | 見第 6 節 INV-M9 列的測試函式 |
| PB-01 | 不做臨床決定、不寫回 HIS | 13 | proposed（有測試） | `llmxx-server/tests/test_sai_r1_route_inventory.py::NoClinicalDecisionWritePathTests::test_only_intake_and_feedback_accept_writes` |
| PB-11 | 不依賴 DynaMed | 13 | proposed | 第 13 節、OC-05 |
| 7 節三項補充 | record_hash 匯出、跨行程撤銷、整庫掃描 | 7 | proposed | — |
| 第 11 節發布閘門 | 整理既有規則 | 11 | proposed | — |
| UX_BENCHMARK 做法 1～20 | 採用計畫 | 9 | proposed（不是條件） | UX_BENCHMARK 第 3 節 |
| Master Checklist「唯一完成定義」 | llmebm 完成定義 | 13 PB-11、17 OC-05 | proposed（待擁有者） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` |
| Master Checklist P0 | 結構、identity 與生成可靠性（[x]／[~]／[ ]／[!] = 39／5／3／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P0 節 |
| Master Checklist P1 | DynaMed 開發期參考研究與匯入（[x]／[~]／[ ]／[!] = 16／5／3／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P1 節 |
| Master Checklist P2 | Topic／template／hierarchy 管理系統（[x]／[~]／[ ]／[!] = 4／3／7／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P2 節 |
| Master Checklist P3 | 醫學內容審核與發布生命週期（[x]／[~]／[ ]／[!] = 8／3／2／1，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P3 節 |
| Master Checklist P4 | RAG corpus、retrieval 與 evidence refresh（[x]／[~]／[ ]／[!] = 14／6／4／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P4 節 |
| Master Checklist P5 | 完整前端產品（[x]／[~]／[ ]／[!] = 15／10／13／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P5 節 |
| Master Checklist P6 | 安全、法規與商業品質（[x]／[~]／[ ]／[!] = 9／6／7／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P6 節 |
| Master Checklist P7 | Runtime、維運與擴展（[x]／[~]／[ ]／[!] = 9／4／8／0，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P7 節 |
| Master Checklist P8 | 正式驗收、multi-disease、VM 與交付（[x]／[~]／[ ]／[!] = 10／9／12／3，清單自己 2026-07-18 的標記，沒有對照現在的程式重新驗證） | 17 OC-05 | proposed（關係待擁有者；在那之前兩邊都不得放寬） | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 的 P8 節 |

統計（v0.1.9-proposed，2026-12-22：共 142 列；activated 108 列、proposed 21 列、deferred 13 列；A-19 加了 EV-1 一列）。舊統計（v0.1.8-proposed，2026-12-22：共 141 列；activated 108 列、proposed 20 列、deferred 13 列（加 r3f L-2）；A-18 加了審查 r3f 與 SAI 稽核 r6 的 9 列）。舊統計（v0.1.7-proposed，2026-12-22：共 132 列；activated 100 列、proposed 20 列、deferred 12 列（加 r3e L-3）；A-17 加了 OD-19 與審查 r3e 的 9 列；r3d M-2 列的狀態見該列註記）。舊統計（v0.1.5-proposed，2026-12-12；重算：`awk '/^## 15\./{f=1;next}/^## 16\./{f=0}f&&/^\| /&&!/^\| 需求 ID/' docs/SAI.md | cut -d'|' -f5 | sed 's/^ *//' | cut -c1-8 | sort | uniq -c`）：共 123 列；activated 92 列、proposed 20 列、deferred 11 列（G11、r3a L6、r3b L-3、r3c L-1、L-3、L-4、L-5、r3d M-2、L-4、L-5、L-6）（v0.1.3／v0.1.4 是 110 列：84／19／7；Fix 7 加了審查 r3d 與 SAI r4 的 13 列；v0.1.2 是 99 列：79／17／3；Fix 6 加了審查 r3c 與 SAI r3 的 11 列；v0.1.1 是 90 列：71／17／2）；另審查 F12 的 confused deputy 在「審查 F1～F12」列內標 deferred。v0.1.0 寫的「activated 54 列」少數了 1 列（同一個指令在 0bf1cd6 數出 55，SAI 稽核 r1 L-1）。

## 16. 文件權威表

預設規則：沒有列在這裡的文件（各模組 README、`env-profiles/README.md`、`ebm-rag/docs/`、`legacy/`、client 的 HANDOFF）一律是 **supporting**；與 SAI 衝突時以 SAI（啟用後）或 ACCEPTANCE_CRITERIA（啟用前）為準，並回報衝突。

| 文件 | 權威 | 理由 |
|---|---|---|
| `docs/SAI.md` | normative（候選，未啟用） | 本文件 |
| `PROJECT_STATE.md` | normative（現況唯一入口） | 擁有者規則第 4 節 |
| `docs/commercial-grade/ACCEPTANCE_CRITERIA.md` | normative | 驗收條件唯一來源（Round 1～3） |
| `docs/commercial-grade/HANDOFF.md` | supporting | 怎麼跑測試、環境變數；四個 repo 共用的舊內容 |
| `docs/commercial-grade/REPORT.md` | historical | 2026-12-11 起的工作報告；第 5 節的待決事項仍有效，由 PROJECT_STATE 第 8 項引用 |
| `docs/commercial-grade/SHA_MAP_2026-12-14.md` | historical | 2026-12-14 歷史改寫的改寫前→改寫後對照（A-15）；每列用 tree 相等驗證 |
| `docs/commercial-grade/PHASE_RESULTS.md` | historical | Phase 0～4 自審紀錄，Round 2 以後的歷程在 PROJECT_STATE 第 7 項 |
| `docs/commercial-grade/AUDIT_PROMPT.md` | supporting | 外部 audit 用的提示；沒有 Round 3 前端內容 |
| `docs/commercial-grade/UX_TASKS.md` | supporting | U1、U3 的證據，含桌面浮窗 T9 的 W1～W7 對照；檔案由 fix agent 擁有 |
| `docs/commercial-grade/UX_BENCHMARK.md` | supporting | U2 的證據；同上，本次未加註記 |
| `README.md` | supporting | 專案介紹與快速開始；PHI 說法已依程式改正（OC-04 已解決）；「臨床驗證狀態：已完成」、醫師端「LocalOCR」、「防止虛假醫學幻覺」已依程式改正（OC-07 已解決，`tests/test_fix7_readme_claims.py`） |
| `HANDOFF_NOTES.md` | historical | 舊的一鍵 demo 交接 |
| `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` | supporting（和 ACCEPTANCE_CRITERIA 的關係待擁有者決定） | 自稱唯一完成定義（OC-05）；在擁有者決定前兩者都不得放寬；P0～P8 列在第 15 節 |
| `doc/LLMEBM_OPERATIONS_RUNBOOK.md` | supporting | SQLite 備份還原步驟，仍有測試 `llmebm/tests/test_sqlite_backup.py` |
| `doc/` 其他 13 份（LLMXX_*、LLMEBM_* 驗收與交接、RAG_LLM_RELATION、ROOTMEDICALS_A_DELIVERABLE_HANDOFF、procedure） | historical | 2026-06～07 的交付與驗收紀錄，早於 Phase 0 的安全修正 |

## 17. 未解衝突（Open conflicts，不在這裡選邊）

| ID | 衝突 | 涉及 | 誰決定 |
|---|---|---|---|
| OC-01 | ~~程式碼的家~~：**已解決**（2026-12-12 09:12Z），擁有者選 SpadesZ/rootmedicals-a 並同意維持公開 | HANDOFF、REPORT、AUDIT_PROMPT、README | 擁有者（已決定） |
| OC-02 | 〔**已解決**（證據，不是選邊）：Fix 4 已更正 UX_TASKS，浮窗在本 repo，T9 是浮窗任務；SAI 稽核 r1 加上 W1～W7 與必要 CI job，第 9 節寫明範圍（A-04）〕`UX_TASKS.md` 說桌面浮窗（thin-capture client）在另一個 repo，但它就在本 repo `llmxx-client/apps/thin-capture-client`；Round 3 的 UI 範圍包含「client 交付流程」 | UX_TASKS、ACCEPTANCE_CRITERIA Round 3 | 擁有者／下一位審查者 |
| OC-03 | 燈號值 `gray` 的意思不一致：網頁（`rm_ui.js`）是「無法判讀」，桌面浮窗（`doctor_alert_widget.py`）是「處理中」，浮窗的 `red` 才是「無法判讀」；REPORT 第 5 節第 11 項也寫客戶端灰燈是「處理中」。〔事實更正：Fix 4（0bf1cd6）起浮窗 gray 也是「無法判讀」，處理中改用另一個狀態 pending；REPORT 第 11 項已註記。擁有者仍可推翻〕 | INV-M9、F8 | **已關閉（依據：已啟用的 F8「視覺一致」與 G6 審查 r3a M2 這個有約束力的發現，不是 fix agent 自選，也不是擁有者決定）**；擁有者仍可用 SAI 修訂改（PROJECT_STATE P6） |
| OC-04 | 〔**已解決**，SAI 稽核 r1：README 改成實際的保存範圍與期限〕README 寫「不記錄敏感患者隱私資料 (PHI)」，但 llmxx-server session 會保存 dx／tx／hx 72 小時（REPORT 第 5 節第 21 項） | README、第 5 節 | 已由 G9 修正 |
| OC-05 | `doc/LLMEBM_PRODUCT_COMPLETION_MASTER_CHECKLIST.md` 自稱 llmebm 的「唯一完成定義」（2026-07-15 使用者指定），和 commercial-grade 的驗收條件是兩套。本 SAI 不選邊：清單的權威註記已改成「關係待擁有者決定，在那之前兩者都不得放寬」（SAI 稽核 r1 M-6 更正，原註記說它「不是唯一完成定義」等於先選了一邊）；P0～P8 的編號與清單自己記的狀態列在第 15 節 | Master Checklist、ACCEPTANCE_CRITERIA | 擁有者 |
| OC-06 | 〔**已解決**：Round 3 review a（c5a9670）已獨立審過 Fix-3 的結果〕agent 規則說 Fix-3 收尾「進行中」，fix agent 報告說已完成（HEAD 2d28e9c、CI 綠）；以報告與 CI 為準記錄 | PROJECT_STATE 第 4 項 | 已由審查解決 |
| OC-07 | 〔**已解決**（G9 文件與程式一致，不是選邊）：Fix 7 改了 README，`tests/test_fix7_readme_claims.py` 防止再寫回去〕README 寫「臨床驗證狀態：目前已完成…」（違反 PB-07 與第 11 節第 7 點：G11 完成前不得對外宣稱臨床效果）、醫師端「LocalOCR 螢幕感知」（程式是伺服器端 OCR，`capture.py`「不讀文字、不做 OCR」）、「防止虛假醫學幻覺」（證據閘門不能保證）；SAI 稽核 r4 M-2 | README、第 3 節、PB-07 | 已由 G9 修正 |

## 18. 修訂紀錄（A-01～A-06：v0.1.1-proposed，SAI 稽核 r1 修正；A-07～A-09：v0.1.2-proposed，Fix 5；A-10～A-12：v0.1.3-proposed，Fix 6；A-13：v0.1.4-proposed，OD-16；A-14：v0.1.5-proposed，Fix 7；A-15～A-16：v0.1.6-proposed，2026-12-19 只改文件；A-17：v0.1.7-proposed，Fix 9；A-18：v0.1.8-proposed，Fix 10；A-19：v0.1.9-proposed，證據補強；全部 proposed，等 Owner Gate）

每筆依第 14 節第 2 點寫七個欄位。沒有任何一筆降低或放寬既有條件；「行為」欄說的是程式已經做到、有測試的事，
「文字」是本候選版新寫的規格句，等擁有者核准。

**A-01 INV-M1 補上禁忌硬閘門的寫法規則**
- 前一版：v0.1.0-proposed 的 INV-M1 只講「醫師原文與 LLM 改寫取聯集，LLM 改寫不能移除硬閘門」，沒有規定否定詞範圍、子句、中文、縮寫、不確定語氣。
- 改了什麼：INV-M1 加 (a)～(f) 六點（第 6 節 INV-M1 列）：否定只到子句邊界與白名單修飾語、不確定語氣不算否定、中英與縮寫詞表、否定不跨欄位、不認得就往橘燈倒、兩個服務同一份規則檔。
- 理由與證據：審查 r3a C1（Critical）在 c5a9670 用 7 個寫法（例如「Denies chest pain and reports active gastrointestinal bleeding」「上週顱內出血」「active UGIB」）讓抗凝處置在活動性出血下得到綠燈與 `evidence_backed=true`；Fix 4（d3a7462）改成共用規則檔，提交訊息記錄 c5a9670 上 ebm-rag 29 個、llmxx-server 25 個、跨服務 8 個測試是 `'green' != 'orange'`。
- 受影響的需求與介面：INV-M1、INV-M2、PB-03；`ebm-rag/rag_core/core4_ragging/traffic_light.py`、`llmxx-server/server_app/core/clinical_safety.py`、兩份 `contraindication_rules.py`。
- 相容與遷移：只會讓燈號更嚴（更多橘燈）；過去被當成「已否定」的跨子句寫法現在是橘燈，屬臨床行為改變，列入 PROJECT_STATE P4 請擁有者確認。
- 受影響的測試與條件：第 6 節 INV-M1 列的測試函式；條件 G6（審查發現必修）、M5-3 不變。
- 擁有者核准與啟用：未核准，proposed。行為由 G6 約束、已在 CI。

**A-02 新增授權不變量 AZ-01：臨床 session 只屬於送出它的 client**
- 前一版：v0.1.0-proposed 第 7 節沒有 client 之間的資料隔離；第 2 節把 `/demo/latest` 寫成醫師結果頁但沒說範圍。
- 改了什麼：第 7 節加 AZ-01（主金鑰也不例外、舊資料 fail closed、回饋記錄 client）。
- 理由與證據：審查 r3a H1（High）：另一把 client key 能讀到別的工作站的病例與病史；Fix 4（3088086）修正。
- 受影響的需求與介面：M5-6、G6；`/api/demo/latest`、`/demo/latest`、`/api/sessions/{id}`、`/events`、`/api/client-sessions/{id}`、`/feedback`；`state_db.clinical_sessions.owner_client_id`。
- 相容與遷移：升級前沒有 owner 的 session 任何 client 都讀不到（72 小時後本來就刪，PROJECT_STATE D16）；醫師要用和桌面擷取程式同一把工作站金鑰登入網頁。
- 受影響的測試與條件：第 7 節 AZ-01 列的測試函式、e2e test_15。
- 擁有者核准與啟用：未核准，proposed。行為由 G6 約束、已在 CI。

**A-03 共用檔清單加上 `contraindication_rules.py`**
- 前一版：第 3 節共用檔清單只有 service_auth、auth_fetch、body_limit、audit_chain。
- 改了什麼：加上兩份 `contraindication_rules.py`（逐位元組相同）。
- 理由與證據：Fix 4 新增這個檔，`tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests::test_both_services_ship_the_same_rule_file` 比對 sha256。
- 受影響的需求與介面：INV-M1；第 3 節維護規則。
- 相容與遷移：無。
- 受影響的測試與條件：上面那個測試。
- 擁有者核准與啟用：未核准，proposed。

**A-04 寫明 Round 3 的 UI 範圍包含桌面浮窗，並給它和網頁同樣嚴格的驗收對照**
- 前一版：v0.1.0-proposed 只把浮窗列成 OC-02「擁有者／下一位審查者決定」；浮窗的真視窗測試在 CI 跳過。
- 改了什麼：第 9 節寫明範圍（ACCEPTANCE_CRITERIA 原文「llmxx-server 醫師端／client 交付流程」已包含，不是新條件）；UX_TASKS T9 加 W1～W7；CI 加必要 job「desktop widget (PySide6 offscreen, py3.12)」，視窗測試不准跳過；第 11 節發布閘門加上這個 job 與 Windows 實機項目。
- 理由與證據：SAI 稽核 r1 H-3、OD-10「不能只有驗收後端功能 前端一樣重要」。W1～W4 的新測試在舊浮窗上是紅的（HIS 文字被當 HTML、視窗超出螢幕、元件沒有文字名稱、詳情只能用滑鼠打開），浮窗 v0.9 修正。
- 受影響的需求與介面：U1～U7、F1～F8；`doctor_alert_widget.py`；`.github/workflows/ci.yml`。
- 相容與遷移：浮窗多一個「詳情與來源」按鈕；視窗不會再大於螢幕。
- 受影響的測試與條件：`llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py`、`llmxx-server/tests/test_r3_fix4_desktop_widget.py`。條件文字沒改。
- 擁有者核准與啟用：範圍說明照既有條件；W1～W7 的寫法 proposed。

**A-05 啟用時釘住固定規格 SHA**
- 前一版：第 0 節規格 SHA 欄是一條指令，任何文件修改都會改變它。
- 改了什麼：第 14 節第 8 點：啟用時填固定 40 字元 SHA；之後的修改要成為新版本。
- 理由與證據：SAI 稽核 r1 L-3。
- 受影響的需求與介面：第 0 節登錄表、第 14 節。
- 相容與遷移：無；目前沒有啟用的版本。
- 受影響的測試與條件：無。
- 擁有者核准與啟用：未核准，proposed。

**A-06 事實更正與衝突處理（不改任何條件）**
- 前一版：v0.1.0-proposed 的第 3、5、12、13、15、16、17 節。
- 改了什麼：舊家 SHA 改成本 repo SHA；ICD 主檔待決有了編號（PROJECT_STATE P10）；OD-13、OD-14 寫上編號與原話；PB-01 引用真的測「沒有寫回路徑」的測試；M0-1 引用三個服務的路由清單測試；第 15 節加上審查 r3a 每個發現與 Master Checklist P0～P8；OC-02、OC-04、OC-06 關閉；OC-03 依 F8 與 G6 關閉（擁有者仍可改）；OC-05 的註記改成不選邊。
- 理由與證據：SAI 稽核 r1 M-1、M-3、M-5、M-6、M-7、M-8、L-1、L-2、L-4、L-5。
- 受影響的需求與介面：無介面改變。
- 相容與遷移：無。
- 受影響的測試與條件：新增 `llmxx-server/tests/test_sai_r1_route_inventory.py`、`llmebm/tests/test_sai_r1_route_inventory.py`；條件不變。
- 擁有者核准與啟用：未核准，proposed。

**A-07 對齊有效 SAI 的規則（第 14 節）**〔v0.1.2-proposed；補記 9e1ed21 的改動，審查 SAI r2 M-1〕
- 前一版：v0.1.1-proposed 在 0750bae 時，第 14 節沒有這一段；9e1ed21 直接加了段落，沒有修訂紀錄，版本號也沒動。
- 改了什麼：第 14 節「對齊有效 SAI」段落（啟用後所有實作與審查的代理先照 `PROJECT_STATE.md` 第 13 項的接手順序讀有效的 SAI；發現不一致只能當缺陷修並附先紅測試，或寫成提議的修訂；不得默默改行為或規格、不得放寬條件）。Fix 5 把「照上面的接手順序」改成指向 PROJECT_STATE 第 13 項（SAI 本身沒有接手順序，審查 SAI r2 L-1）；版本號改成 v0.1.2-proposed，第 0 節每個版本釘固定 SHA。
- 理由與證據：擁有者 2026-12-12 12:30 原話「我同意啟用後其他子代理要對齊sai不要跑偏」（OD-15 (c)，第 12 節）。
- 受影響的需求與介面：第 14 節程序；PROJECT_STATE 第 13 項；所有子代理的任務說明。沒有程式介面。
- 相容與遷移：啟用前沒有效力；啟用後，任務說明與有效 SAI 不一致時以 SAI 為準，不一致要回報。
- 受影響的測試與條件：沒有自動測試（流程規則）；條件不變，不放寬任何一條。
- 擁有者核准與啟用：未核准，proposed。擁有者的話是「啟用後」才生效的條件式指示，不是啟用本 SAI。

**A-08 INV-M1 可量測條件與實際範圍（第 2、5、6 節）**〔v0.1.2-proposed〕
- 前一版：v0.1.1-proposed 的 INV-M1 (a)～(f) 只規定否定範圍、詞表語言與縮寫；第 5 節寫「安全閘門讀原文」，沒說原文是截短版；第 2 節 Medpilot 沒有病人端閘門；(e)「不認得的寫法一律往橘燈倒」讀起來像詞表外的出血寫法也會被抓到。
- 改了什麼：INV-M1 加 (g)～(k)：片語表只增不減且每列兩個服務都要橘燈；字根、看不見字元與外觀相同字母的處理；閘門讀完整 S／O／A／P，截短就不給綠燈並標「已截斷」；Medpilot 問題過病人端閘門；巢狀結構化旗標也算。加「不在範圍」（數值檢驗值、詞表外錯字與縮寫、正確否定的寫法）。(e) 加註只管否定詞。第 2 節第 3 點、第 5 節病人臨床內容列寫實際行為。規則檔版本 `contraindication-rules/1.1`。
- 理由與證據：審查 r3b C-1（Critical，截點後的出血得綠燈）、H-1（High，Medpilot 問題沒過閘門）、H-2（High，柏油便、tarry stool、coffee-ground emesis、腦溢血、西里爾字母 М 開頭的 Melena 等得綠燈）、L-1（巢狀旗標被忽略）、M-1（文件說的範圍比程式大）；審查 SAI r2 H-1（建議把詞表寫成可量測條件）。修正 commit 33e8f1b、5c0ffca、197f5b8，提交訊息記錄先紅的結果（例如片語表在 9e1ed21 上 61 failed、Medpilot 6 failed、e2e `'green' == 'orange'`）。
- 受影響的需求與介面：INV-M1、INV-M2；兩份 `contraindication_rules.py`、`traffic_light.py`、`gate_context.py`、`core5_api/router.py` 與 `schemas.py`（`clinician_text_truncated`）、llmxx-server `clinical_mapper.py`、`clinical_safety.py`、`rag_client.py`（`request_for_storage`）、`response_builder.py`（reason code `clinical_text_truncated`、`final_gate.truncated_fields`）、`ClinicalParse`（`truncated_fields`）、醫師頁、桌面浮窗、llmebm `main_ebm.py`、`medpilot.py`（`safety_review`）、`panels_split.js`；`query_audit.SYSTEM_REASON_CODES` 加 `clinician_text_truncated`；三份 `rm_ui.js` 的 REASONS。
- 相容與遷移：只會讓燈號更嚴（更多橘燈與黃燈）：長病歷被截短時不再是綠燈；Medpilot 問題描述有禁忌的病人時是橘燈。不送 `clinician_text_truncated` 的舊呼叫端照舊（ebm-rag 自己也會偵測超長原文）。屬臨床行為改變，列入 PROJECT_STATE P4。
- 受影響的測試與條件：第 6 節 INV-M1 列 (g)～(k) 的測試、第 15 節 r3b 各列；條件 G6、M5-3 不變，沒有放寬。片語表的列只能加，不能刪或改。
- 擁有者核准與啟用：未核准，proposed。行為由 G6 約束、已在 CI。片語表需要臨床醫師審閱（G11，PROJECT_STATE B-12）。

**A-09 事實更正與擁有者決定照錄（第 7、11、12 節，不改任何條件）**〔v0.1.2-proposed〕
- 前一版：v0.1.1-proposed 第 7 節開發繞過只寫 `=1` 與 `=dev`；AZ-01 說 `/api/demo/latest` 對其他 client 回 404；INV-M7 與第 11 節沒有提到 `ROOTMEDICALS_AUDIT_FAIL_CLOSED=0`；第 12 節停在 OD-14。
- 改了什麼：開發繞過寫實際接受的值；AZ-01 寫 `/api/demo/latest` 回 200＋empty（不回別人的病例），主金鑰回饋也加測試；INV-M7 註明可被 `ROOTMEDICALS_AUDIT_FAIL_CLOSED=0` 關掉，第 11 節第 5 點提議正式環境不得設；第 12 節照錄 OD-15 原話。
- 理由與證據：審查 SAI r2 L-3（`service_auth.py` 的 `DEV_ENVIRONMENTS`、`_TRUE_VALUES`）、L-4（`main.py` 的 `latest_demo_json`）、L-5（兩份 `audit_chain.py` 的 `FAIL_CLOSED_ENV`）、M-2（OD-15 沒進決定表）。
- 受影響的需求與介面：第 7 節、AZ-01、INV-M7、第 11 節、第 12 節。程式沒改。
- 相容與遷移：無。第 11 節第 5 點的新句子是部署前檢查的提議。
- 受影響的測試與條件：`llmxx-server/tests/test_r3_fix4_session_client_scope.py::SessionClientScopeTests::test_other_client_cannot_post_feedback` 加主金鑰子測試；條件不變。
- 擁有者核准與啟用：未核准，proposed。OD-15 是擁有者原話照錄，(c) 只在啟用後生效。

**A-10 INV-M1 的實際範圍：出血／過敏性休克禁忌硬閘門、寬容比對、OCR 全文、綠燈畫面寫出範圍（第 2、5、6 節）**〔v0.1.3-proposed〕
- 前一版：v0.1.2-proposed 的 INV-M1 叫「禁忌硬閘門」，A-08 的「不在範圍」只列數值檢驗值、詞表外錯字與縮寫、被正確否定的寫法，沒寫出血以外的禁忌全部不檢查；規則版本 `contraindication-rules/1.1` 只比對原文，中文字之間有空白、核心字有一個字母錯、OCR 字母混淆就抓不到；否定範圍會跨過 until／since；OCR 路徑在閘門前把欄位截到 700 字；綠燈畫面寫「可參考／有高等級證據支持」，沒說閘門只查什麼。
- 改了什麼：INV-M1 加名稱與範圍說明、(l)～(o)、「不在範圍（A-10 補充）」與範圍紀錄測試（第 6 節）；第 2 節第 1 點與第 5 節病人臨床內容列寫實際行為。程式：兩份 `contraindication_rules.py` 1.2（寬容版本、1 個編輯距離與 OCR 混淆、排除真實英文字、新字根 anaphyla*、止血失敗類、潛血陽性、黑色大便、咖啡色嘔吐物、血崩、until／since／except／直到／除了結束否定、否定修飾語白名單拿掉 further 與 new）；`server_ocr.py` v0.4 不再截短 SOAP 欄位；三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE`／`greenScopeNote()`、`rm_ui.css` 的 `.rm-scope-note`；醫師頁 `#greenScopeNote`、Medpilot `panels_split.js`、桌面浮窗 v0.11 的綠燈說明。片語表加 HG-090～HG-128（共 128 列，只增不減）。
- 理由與證據：審查 r3c H-1（High）在 9258461 用「hemmorhage」「hemorhage」「bleding」「melana」「腦 出 血」「bIeeding」「bleeiing」「anaphylactic reaction to apixaban」「無法止血」「no history of GI bleeding until yesterday」讓抗凝處置得到綠燈，Medpilot 也一樣；M-2（Medium）OCR 截到 700 字；審查 SAI r3 H-1（High）探針：機械瓣、懷孕、ESRD／eGFR 8、Child-Pugh C、apixaban 過敏（rash）、rifampicin＋carbamazepine 全部綠燈。先紅的結果記在 Fix 6 的 commit 訊息（9258461 上：ebm-rag 新測試 413 個子項失敗，含片語表新 39 列、審查者探針醫師路徑 11 個與 Medpilot 13 個、237 個單字母錯字、25 個 OCR 混淆、84 個中文空白、3 個 until／since／except；`llmxx-server/tests/test_fix6_ocr_full_text.py` 4 failed；e2e test_23、test_24 失敗）。
- 受影響的需求與介面：INV-M1、INV-M2；兩份 `contraindication_rules.py`（`RULES_VERSION`、`fuzzy_target`、`find_unnegated`）、`server_ocr.py`（`_clean_text(max_length=None)`）、`rm_ui.js` 的新匯出、醫師頁、Medpilot、桌面浮窗。
- 相容與遷移：只會讓燈號更嚴（更多橘燈）：一個字母的錯字、中文字間的空白、until 之後的出血現在都是橘燈；綠燈畫面多一段說明。少數真實英文字若剛好離核心字 1 個編輯距離又不在排除清單，會被當成出血（往橘燈錯；`ebm-rag/tests/test_fix6_hard_gate_tolerant.py::NoFalseAlarmOnOrdinaryWordsTests`〔A-16 補上檔名，SAI 稽核 r5 L-3〕與全 repo 單字掃描找不到這種字）。屬臨床行為改變，列入 PROJECT_STATE P4；出血以外禁忌的範圍是否可以接受、綠燈說明怎麼寫，列入 P14。
- 受影響的測試與條件：第 6 節 INV-M1 列 A-10 的測試、第 15 節 r3c 與 SAI r3 各列；`ebm-rag/tests/test_sai_r1_contraindication_invariant.py` 的規則版本斷言改成 1.2；`tests/test_fix5_hard_gate_phrase_table.py` 的基準最少列數 89→128。條件 G6、M5-3 不變，沒有放寬；片語表只加列。
- 擁有者核准與啟用：未核准，proposed。行為由 G6 約束、已在 CI。沒有宣稱任何新的臨床涵蓋：出血以外的禁忌沒有做。

**A-11 Medpilot 閘門的實際行為（第 2 節第 3 點）**〔v0.1.3-proposed〕
- 前一版：v0.1.2-proposed 第 2 節第 3 點與 A-08 寫「Medpilot 問題描述有禁忌的病人時是橘燈」。
- 改了什麼：寫實際行為：問題文字只要有未被否定的出血等詞就是橘燈，不論問題是不是在描述病人，一般文獻問題也會；這是往嚴的方向錯。程式沒改。
- 理由與證據：審查 SAI r3 M-1 的探針（「Does apixaban cause less major bleeding than warfarin in AF?」「AF 病人用 apixaban 的出血風險比 warfarin 低嗎？」「When to restart anticoagulation after intracranial hemorrhage?」都是橘燈）；程式 `llmebm/main_ebm.py` 的 `_post_medpilot_query` 把整句問題放進 `case_context.medpilot_question`。
- 受影響的需求與介面：第 2 節第 3 點、INV-M1 (j)；沒有介面改變。
- 相容與遷移：無。要不要只在問題描述病人時才算，或把訊息改成「問題提到出血等高風險情境」，是 UX 待辦（PROJECT_STATE B-24），由擁有者在 P4 一起確認；任何改動都不能讓描述出血病人的問題變綠燈（`llmebm/tests/test_fix5_medpilot_patient_gate.py`、e2e test_21、test_23 要繼續過）。
- 受影響的測試與條件：無新測試（文件更正）；條件不變。
- 擁有者核准與啟用：未核准，proposed。

**A-12 事實更正（第 0、4、5、11 節，不改任何條件）**〔v0.1.3-proposed〕
- 前一版：v0.1.2-proposed 第 0 節把 v0.1.0 的規格 SHA 寫成 fc888ba；第 5 節把保存期限寫成固定的 30 天與 72 小時；三份 `rm_ui.js` 的 REASONS 有一個沒有任何服務產生的代碼 `medpilot_question_hard_contraindication`。
- 改了什麼：第 0 節 v0.1.0 列寫「首版 fc888ba，最後文字 b837679」，補記 c5a9670（新家與舊家 SHA 對照）與 b837679（r3a 之後的事實更正，Fix 4）兩次沒改版本號的改動；第 5 節寫預設值、可設定範圍與環境變數名；第 11 節第 5 點提議正式環境的上限；刪掉那個沒有產生者的 UI 原因代碼（Medpilot 實際用 `contraindication_hard_gate`），並加測試要求每個 UI 原因代碼都有服務產生。
- 理由與證據：審查 SAI r3 L-1（`git show c5a9670:docs/SAI.md`、`git show b837679:docs/SAI.md` 第 3 行仍是 v0.1.0-proposed）、L-4（`log_privacy.py` 的 `RETENTION_ENV`、`MAX_RETENTION_DAYS = 365`；`state_db.py` 的 `RETENTION_ENV`、`MAX_RETENTION_HOURS = 2160`）、L-5（全 repo 沒有產生者）。
- 受影響的需求與介面：第 0、4、5、11 節；三份 `rm_ui.js` 的 REASONS 少一項。保存期限的程式沒改。
- 相容與遷移：無。第 11 節第 5 點的新句子是部署前檢查的提議。
- 受影響的測試與條件：`tests/test_fix6_green_scope_and_ui.py::ReasonCodesHaveProducersTests::test_every_ui_reason_code_is_produced_by_a_service`（在 9258461 上失敗：`['medpilot_question_hard_contraindication']`）；條件不變。
- 擁有者核准與啟用：未核准，proposed。

**A-13 通過門檻從 > 90 收緊到 > 95（第 0、10、12 節；ACCEPTANCE_CRITERIA 的兩處評分規則）**〔v0.1.4-proposed；只收緊，沒有放寬任何條件〕
- 前一版：v0.1.3-proposed（最後文字 `67009ce34df66253bed8b74a6734e084c4136f32`）第 10 節：「低於 90 繼續修；高於 90 換另一位全新審查者」「通過：連續兩位不同的全新審查者都 > 90，而且沒有 Critical／High；每個 repo 最多 5 輪，第 5 輪還不到就停下回報卡點」；ACCEPTANCE_CRITERIA 第 133～134 行（Round 2 評分規則）與第 174 行（Round 3 評分）寫 > 90 與 5 輪上限；第 12 節停在 OD-15；SAI 稽核的通過門檻沒有寫在 repo 裡。
- 改了什麼：第 10 節的門檻改成 > 95（91～95 分不算通過），寫明程式審查與 SAI 稽核都用這個門檻，取消 5 輪上限、改成連續兩輪沒有任何進步就停下回報，並寫明門檻只能升不能降；舊句標「已取代（v0.1.4-proposed）」保留。ACCEPTANCE_CRITERIA 兩處同樣改成 > 95，舊句以刪除線保留並註明 OD-16。第 12 節照錄 OD-16。第 0 節 v0.1.3-proposed 列填固定 SHA，加 v0.1.4-proposed 列。
- 理由與證據：擁有者 2026-12-12 15:04 UTC 原話「改成95分」（OD-16，共用紀錄 repo 外 `/mnt/project-files/root-phases/sai/OWNER_DECISIONS.md` 的 OD-16 列；照抄在 PROJECT_STATE 第 8 項）。同一列記錄：程式審查與 SAI 稽核都適用、91～95 分不再算通過、取消 5 輪上限、連續兩輪沒有進步就停下回報、不得降低這個門檻。
- 受影響的需求與介面：第 10 節；ACCEPTANCE_CRITERIA「審查評分規則」（Round 2）與 Round 3「評分」的「通過」句；PROJECT_STATE 第 4、5 項的評分紀錄與下一步。沒有程式介面改變，程式沒改。
- 相容與遷移：只會更嚴：以前 91～95 分算通過，現在不算。到 OD-16 為止的分數（Round 3 review a 60、b 60、c 78；SAI 稽核 r1 68、r2 80、r3 80）都沒有超過 90，所以「連續兩次」的計數仍是 0 次，不必重算。輪數規則改變的是何時停下回報，不改變任何通過條件；拿掉的 5 輪上限是擁有者 OD-16 的決定，不是 agent 放寬。
- 受影響的測試與條件：沒有自動測試讀這些文件（評分是流程規則，由全新審查者執行）；條件只收緊：G6、U1～U7、F1～F8 與 Round 3 評分權重不變，只有通過門檻從 > 90 變成 > 95。
- 擁有者核准與啟用：門檻本身由擁有者原話「改成95分」（OD-16）直接核准，已寫進有約束力的 ACCEPTANCE_CRITERIA；本 SAI 整體（含 A-13 的文字）仍是 proposed，未啟用，等 Owner Gate。

**A-14 INV-M1 的出血事件與出血風險、caution 閘門、完整詞表；第 1 節狀態；第 8 節；PB-07；README 衝突（第 0、1、2、6、8、13、15～17 節）**〔v0.1.5-proposed；只把說法改得更準或更保守、把燈號往嚴改，沒有放寬任何條件〕
- 前一版：v0.1.4-proposed（最後文字 `2177fd5f3efc146901a381bce2841eaa24ac263f`）。INV-M1 的 A-10 說閘門「只認得常見的出血與過敏性休克寫法」，「不在範圍」沒有出血「風險」狀態；SAI 全文沒有 caution 閘門；A-10 (l) 說第一個字母要相同，字面禁忌詞只寫 absolute contraindication／絕對禁忌／抗凝禁忌，沒寫 fatal interaction 與 `HARD_FLAG_KEYS`；規則版本 1.2 認不得「Vomiting blood」「Coughing up blood」「Bright red blood from rectum」「Dark stools」「8leeding」「blee ding」「尿血」「黑色便」與外語的出血詞（醫師路徑與 Medpilot 都是綠燈）。第 1 節整節標 approved architectural；第 8 節的相依鏈停在 Round 3 review c；PB-07 標 activated，依據是 supporting／historical 文件；README 寫「臨床驗證狀態：已完成」與醫師端「LocalOCR」，第 17 節沒有列。
- 改了什麼：INV-M1 加 (p)～(s) 與「不在範圍（A-14 補充）」，(l) 與 (o) 的舊說法標已取代；第 2 節第 1 點改寫範圍；第 0 節 v0.1.4-proposed 列填固定 SHA，加 v0.1.5-proposed 列；第 1 節與各節狀態表分開標定位（approved，OD-02）與產品描述（proposed）；第 8 節只留順序規則，進度指向 PROJECT_STATE 第 2、5 項，舊相依鏈標已取代；PB-07 改 proposed，依據改成 G11＋G9，並有文件測試；第 15 節加審查 r3d 與 SAI r4 的 13 列；第 16 節 README 列、第 17 節 OC-07（已解決）。程式：兩份 `contraindication_rules.py` 1.3（第二輪比對，見 (p)）；三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE` 與桌面浮窗的綠燈說明（見 (s)）；`README.md`。片語表加 HG-129～HG-224（共 224 列，只增不減）。
- 理由與證據：審查 r3d H-1（High）在 7565e53 用上面的寫法讓抗凝處置得到綠燈＋`evidence_backed=true`，Medpilot 也一樣；SAI 稽核 r4 M-1（Medium）在 7565e53 的探針：thrombocytopenia、active peptic ulcer、coagulopathy、recent major surgery、uncontrolled hypertension、concurrent warfarin and aspirin 在文獻沒提出血風險時全部綠燈，文獻有「assess bleeding risk」時只有前兩個變黃燈；SAI 稽核 r4 M-2、L-1、L-2、L-4。先紅的結果記在 Fix 7 的 commit 訊息（e18fbfe：`ebm-rag/tests/test_fix7_bleeding_wordings.py` 在 7565e53 的程式上 1484 個子項失敗；片語表新 96 列有 79 列失敗；e2e test_26 綠燈；README 測試在改 README 前 3 個都失敗）。
- 受影響的需求與介面：INV-M1、INV-M2、PB-07；兩份 `contraindication_rules.py`（`RULES_VERSION`、`EXTRA_STEMS`、`_CONFUSABLE_PAIRS`、`find_unnegated` 的第二輪）；`rm_ui.js` 的 `GREEN_SCOPE_NOTE`；桌面浮窗的綠燈說明；README。caution 閘門的程式（`traffic_light.py`）沒改，只是寫出來。
- 相容與遷移：只會讓燈號更嚴（更多橘燈）。第二輪只在 1.2 找不到時才跑，1.2 已有的結果一個都不變。可能多出的橘燈：例如服鐵劑的「dark stools」也會是橘燈（往嚴的方向錯，列入 PROJECT_STATE P4）。量測字（blood pressure、blood glucose…）不算出血。綠燈畫面的說明變長，而且多寫了出血風險與檢驗數值沒有檢查。屬臨床行為改變，列入 P4；出血風險狀態要不要進硬閘門或 caution 閘門，列入 P14、B-23。
- 受影響的測試與條件：第 6 節 INV-M1 列 A-14 的測試、第 15 節 r3d 與 SAI r4 各列；`ebm-rag/tests/test_sai_r1_contraindication_invariant.py` 的規則版本斷言改成 1.3；`tests/test_fix5_hard_gate_phrase_table.py` 的基準最少列數 128→224；`tests/test_fix6_green_scope_and_ui.py` 斷言新的綠燈說明並禁止「只認得常見寫法」；`ebm-rag/tests/test_fix6_known_green_scope.py` 加 `BleedingRiskScopeRecordTests`（範圍紀錄）；新的 `tests/test_fix7_readme_claims.py`。條件 G6、G9、M5-3 不變，沒有放寬；片語表只加列；通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：未核准，proposed。行為由 G6 約束、已在 CI。沒有宣稱任何新的臨床涵蓋：出血風險狀態、檢驗數值與出血以外的禁忌都沒有做。

**A-15 2026-12-14 歷史改寫與 2026-12-19 分支改名的勘誤；照錄 OD-17、OD-18；禁止行為 PB-12（第 0、12、13、16 節；ACCEPTANCE_CRITERIA G1 的註記）**〔v0.1.6-proposed；勘誤與照錄，不改任何驗收條件；PB-12 是新增的禁止行為，只收緊〕
- 前一版：v0.1.5-proposed（最後文字 `8231cefdc72deb06daaa95e6df3d05aff165903e`，改寫前 `e3f5fbb60c921fdae7eae5ca4e3cda83aad68049`）。第 0 節釘的每個規格 SHA 都是 2026-12-14 改寫前的，已不在工作分支上；第 12 節停在 OD-16，沒有 12-14「不准有 AI 署名」與 12-19 改名；第 13 節沒有「commit／PR 不得有 AI 署名」。改名 commit `775a491` 沒有改 `docs/SAI.md`，但把 ACCEPTANCE_CRITERIA G1 的分支名稱改成新名稱、把 CI 觸發條件改成 `commercial-grade-**`，沒有修訂紀錄，也把 PROJECT_STATE 的歷史紀錄（第 2、4、7、14 項）改成當時還不存在的新分支名稱，PROJECT_STATE 開頭還說「歷史不變」。
- 改了什麼：第 0 節每一版的規格 SHA 換成改寫後的 40 字元 SHA，改寫前的 SHA 保留在同一格；v0.1.5-proposed 列填固定 SHA；加 v0.1.6-proposed 列；開頭加 SHA 注意事項。第 12 節照錄 OD-17、OD-18（原話照抄，OD-18 附被同意的提議內容）。第 13 節加 PB-12（proposed）。第 16 節加 `docs/commercial-grade/SHA_MAP_2026-12-14.md`（historical）。ACCEPTANCE_CRITERIA G1 加註當時的分支名稱。PROJECT_STATE 的歷史紀錄還原成當時的分支名稱或加註，「歷史不變」改成實情。審查報告、commit 訊息與本文件修訂紀錄裡的舊 SHA 不改（歷史紀錄），用 SHA_MAP 換算。
- 理由與證據：SAI 稽核 r5 H-1、M-1；Round 3 review e M-3。2026-12-19 在完整 clone 查：`git merge-base --is-ancestor e3f5fbb HEAD` 不成立；`git rev-parse e3f5fbb^{tree}` 與 `8231cef^{tree}` 相同；SHA_MAP 的 51 列都用 tree 相等驗證，新 SHA 都是分支 HEAD 的祖先。改寫後的 HEAD `9378f36` 的 CI run 49291366240（2026-12-14）16/16 success。OD-17、OD-18 的原話照抄自 repo 外 `OWNER_DECISIONS.md`。
- 受影響的需求與介面：第 0 節登錄表（啟用時要釘的機制）；第 14 節第 8 點的指令現在回的是改寫後的 SHA；G1（只有分支名稱）；CI 觸發條件。沒有程式改動。
- 相容與遷移：舊 SHA 一律用 SHA_MAP 換算；舊 CI run 跑在改寫前的 SHA 上，樹相同所以結果仍適用於對應的新 commit。舊家（LAVA-Cowork）的 SHA 不受這次改寫影響，換算看 SHA_MAP 的兩段換算表。
- 受影響的測試與條件：沒有測試改動。PB-12 的檢查方法寫在第 13 節。條件沒有放寬；通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：OD-17、OD-18 的原話直接核准的是「不准有 AI 署名」與改名本身（已照做）；寫進 SAI 的文字與 PB-12 仍是 proposed，等 Owner Gate。

**A-16 INV-M1 再寫清楚：風險字詞與外語否定也是橘燈、旗標深度、caution 閘門的容錯、程式與本不變量不符的已知缺陷（第 2、6、15、18 節）**〔v0.1.6-proposed；只把說法改得更準，沒有改程式，沒有放寬任何條件〕
- 前一版：v0.1.5-proposed。第 2 節第 1 點與 INV-M1 (s) 說硬閘門「只看病歷已寫出的出血事件」，沒寫風險字詞也會中、外語否定詞不認得；(q) 說 `HARD_FLAG_KEYS`「任何深度」；(r) 說 caution 閘門「只比對上列詞」，沒寫它用哪些容錯；A-10「相容與遷移」的 `::NoFalseAlarmOnOrdinaryWordsTests` 少了檔名；INV-M1 沒有寫出 Round 3 review e 找到的程式缺陷，(e) 的說法和雙重否定的實際行為矛盾。
- 改了什麼：INV-M1 加 (t)～(w)；第 2 節第 1 點加一段；A-10 的引用補上檔名；第 15 節 r3a L6 列補 orjson 的現況。
- 理由與證據：SAI 稽核 r5 M-2、L-2、L-3；Round 3 review e H-1、H-2、M-1、M-2。2026-12-19 在 `9a9f1ed` 用 `contraindication_rules.find_unnegated(…, HARD_KEYWORDS)` 重跑：(t) 的每個英文、中文風險字詞與外語否定寫法都回傳命中詞（`bled`、`bleeding`、`出血`、`hematochezia`、`血便`、`sangrado`、`blutung`、`saignement`）；「no bleeding risk factors」回空字串；(w) 的 24 個寫法都回空字串（不中）；`find_hard_flag` 包 8 層會中、9 層不中；`has_unnegated(…, CAUTION_KEYWORDS)`：「血 小 板 低 下」中，「thrombocytopaenia」「thrombocytopenla」「coaguIopathy」不中。端對端的綠燈與 `evidence_backed=true` 是 review e 報告的（reported）。
- 受影響的需求與介面：INV-M1、第 2 節；程式沒改。
- 相容與遷移：沒有行為改變。(t) 的往嚴誤中要擁有者在 P4 確認；(w) 的缺陷要修時，只能讓燈號變嚴並附先紅的測試，結構性做法（出血字根沒被明確否定就最多黃燈）要擁有者與醫師決定（PROJECT_STATE P15）。
- 受影響的測試與條件：沒有測試改動；(w) 修好前 INV-M1 的原文硬閘門條件沒有達成（review e 判 not met），PROJECT_STATE D24～D26 列為未解缺陷。條件沒有放寬；通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：未核准，proposed。

**A-17 照錄 OD-19；INV-M1 第三層「沒被明確否定的出血相關字至少黃燈」與規則 1.4（Fix 9）**
- 前一版：v0.1.6-proposed。INV-M1 (q) 只認三個字面語序的抗凝禁忌；(a)(e) 沒處理雙重否定與限時否定；(t) 說風險字詞與否認清單的第二個症狀都是橘燈；(w) 記錄 review e 的已知缺陷（常見出血寫法綠燈、抗凝禁忌換語序綠燈、雙重否定）；(s) 的綠燈說明沒有第三層；第 12 節停在 OD-18。
- 改了什麼：第 12 節照錄 OD-19（原話「Great 那你可以繼續做了 root那邊的」）；INV-M1 加 (x) ①～⑨：第三層（OD-19）、硬閘門新寫法與異體字、抗凝禁忌任意語序、雙重否定、限時否定、否定清單、風險用語改走黃燈、(w) 已修、綠燈與黃燈畫面文字；(t) 前半標「已取代」；第 2 節第 1、3 點補第三層與 Medpilot 的 `safety_caution`；第 15 節加 OD-19 與 r3e 的 9 列、r3d M-2 列加註；第 0 節加 v0.1.7-proposed 一列並補 v0.1.6-proposed 的 SHA。
- 理由與證據：擁有者 OD-19（2026-12-22 05:35 UTC）核准結構性規則；審查 r3e H-1、H-2（High）、M-1、M-2（Medium）、L-1、L-2（Low）；SAI 稽核 r5 M-2。先紅證據：新測試在 9870c97 上 `ebm-rag/tests/test_fix9_od19_bleeding_review.py` 653 個子項失敗、18 passed（例如 `'green' != 'orange'`、`'orange' != 'yellow'`、`'腦岀血' != '腦出血'`）、`llmxx-server/tests/test_fix9_od19_final_gate.py` 35 failed、`tests/test_fix9_od19_cross_service.py` 14 failed、片語表新加 25 列全部 `'green' != 'orange'`、e2e test_31（HAS-BLED 是 orange 不是 yellow）與 test_32（Medpilot `'orange' == 'yellow'`）失敗；修後全過（細節在 Fix 9 的程式 commit 訊息與 PROJECT_STATE 第 7 項）。
- 受影響的需求與介面：INV-M1、INV-M7（新的稽核原因代碼 `patient_bleeding_word_review`）、M5-3、U4、F5；兩份 `contraindication_rules.py`（`RULES_VERSION` 1.4、`find_bleeding_word`、`BLEEDING_REVIEW_STEMS`）、`traffic_light.py`（`case_context_bleeding_word`）、`clinical_safety.py`（`patient_context_bleeding_word`）、`clinical_mapper.py` 與 `ClinicalParse.source_bleeding_review_word`、`response_builder.py`（`final_gate.bleeding_review_word`）、`llmebm/app/medpilot.py`（`safety_caution`）、`panels_split.js`、`app.js`、三份 `rm_ui.js`、桌面浮窗。
- 相容與遷移：燈號只會更嚴，有兩個例外是審查 r3e M-2 要求、OD-19 預期的：風險字詞（HAS-BLED、bleeding risk、出血風險）從橘燈改成黃燈、明確否認清單（denies A or B、否認 A 及 B）從橘燈改成綠燈；真正的出血事件不會因此變綠（`RiskWordingAndDenialListTests::test_a_real_event_after_a_denial_list_is_still_orange`、片語表 249 列全部橘燈）。黃燈會變多（含 AF 病歷寫 HAS-BLED、病歷寫輸血、Medpilot 問題提到 bleeding risk）。舊的用戶端不受影響（新欄位是附加的）。屬臨床行為改變，列入 PROJECT_STATE P4 請擁有者確認。
- 受影響的測試與條件：INV-M1 (x) 列的測試；`ebm-rag/tests/test_fix6_known_green_scope.py` 的輸血列從綠燈改成黃燈（範圍紀錄，往嚴）；兩個 `RULES_VERSION` 釘選改成 1.4；片語表基準至少 249 列（收緊）。條件沒有放寬；通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：OD-19 原話核准第三層的規則與繼續修；A-17 的文字與本 SAI 版本未核准，proposed。

**A-18 INV-M1 (y)：規則 1.5（否定清單收緊、中文「血液」與輸血、第三層要每個讀法都被否定、換行是欄位界線、顏色／血塊／縮寫、OCR 替換表、綠燈說明）（Fix 10）**
- 前一版：v0.1.7-proposed。(x) ⑥ 的否定清單把同一組裡所有逗號都當清單，也允許成員之間夾修飾語；(x) ① 的「血」排除了 血液、血中、血球，而且只要有一個 OCR 讀法全被否定就算否定；硬閘門與第三層都認不出用顏色、血塊、縮寫描述的出血；OCR 替換表會把讀不懂的字改成否定句；(x) ⑧ 寫「已修」；(x) ⑨ 的綠燈說明說「病歷裡沒被明確否定的出血相關字至少是黃燈」；(a) 沒標被 (x) ⑥ 部分取代；第 2 節第 1 點說綠燈表示「病歷沒有未被否定的出血相關字」。
- 改了什麼：INV-M1 加 (y) ①～⑦；(a) 標「部分已取代」；(x) ① 的讀法規則與「血」的排除、(x) ⑥ 標已取代；(x) ⑧ 改狀態用語；(x) ⑨ 的綠燈引文標已取代；第 2 節第 1 點加更正；第 15 節加 9 列並重算統計；第 0 節加 v0.1.8-proposed 一列並補 v0.1.7-proposed 的 SHA；第 13 節 PB-12 寫明舊 commit 訊息裡描述規則本身的文字是例外。
- 理由與證據：SAI 稽核 r6 H-1（High）、M-1、L-3、L-4；審查 r3f H-1、H-2（High）、M-1、M-2、M-3（Medium）。先紅證據：新測試複製到 5abb864 的 worktree，`ebm-rag/tests/test_fix10_bleeding_gate_review.py` 21 個測試中 15 個失敗（8104 個子項，全是行為失敗，例如 `'green' != 'orange'`、`0 not greater than or equal to 2`、Medpilot `'contraindication_hard_gate' not found in ['icd_missing']`；通過的 6 個是對照組），`llmxx-server/tests/test_fix10_ocr_and_final_gate.py` 28 個子項／測試失敗（替換表 5 列否定詞數不同、`_recognize_region` 回傳替換後的文字、閘門沒讀 OCR 原文、`'green' != 'orange'／'yellow'`），`tests/test_fix10_cross_service.py` 與片語表 42 個失敗（新加 28 列中 27 列 `'green' != 'orange'`），e2e test_33（「心悸。痰中有血液。」`'green' == 'orange'`）與 test_34（綠燈說明沒有「字根表」）在 WebKitGTK 失敗；修後全過（細節在 Fix 10 的程式 commit 訊息與 PROJECT_STATE 第 7 項）。
- 受影響的需求與介面：INV-M1、M5-3、U4；兩份 `contraindication_rules.py`（`RULES_VERSION` 1.5、`_joint_kind`、`_list_members`、`_negation_flags`、`_line_view`、`find_unnegated`、`find_bleeding_word`、`EXTRA_STEMS`、`BLEEDING_REVIEW_STEMS`、`_ZH_BLOOD_TEST`）、`traffic_light.py`（交給規則檔的文字保留換行）、`clinical_mapper.py`（`_full_text` 保留換行、`_raw_gate_values`）、`server_ocr.py`（`LITERAL_REPLACEMENTS`、`_recognize_region`）、三份 `rm_ui.js`、桌面浮窗 `GREEN_SCOPE_NOTE`。
- 相容與遷移：燈號只會更嚴。黃燈與橘燈會變多：否認清單後面再寫出血字、中文「血液」、輸血、欄位寫法「X：無、Y」、換行分隔的欄位、紅色或暗紅色大便、紅色或粉紅色尿液、瘀青、血塊、BRB、bld；OCR 拆開的中文否定（「否認 出　血」）從綠燈變黃燈；只靠 OCR、沒有 HIS sidecar 的畫面，原本被替換成「No …」的句子可能變黃燈或橘燈。屬臨床行為改變（往嚴），列入 PROJECT_STATE P4 給擁有者看。
- 受影響的測試與條件：(y) 列的新測試；改到的既有測試只往嚴：兩個 `RULES_VERSION` 釘選 1.4 → 1.5、`test_fix6_hard_gate_tolerant.py` 與 `test_fix7_bleeding_wordings.py` 的 3 句 OCR 拆開的中文否定從綠燈改成黃燈（硬閘門照舊不中）、片語表基準至少 249 → 277 列。條件沒有放寬；通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：規則仍在 OD-19 核准的範圍內；A-18 的文字與本 SAI 版本未核准，proposed。實作狀態：已實作，待獨立審查。

**A-19 證據規則與 EVIDENCE.md（證據補強，2026-12-22）**
- 前一版：v0.1.8-proposed。第 10 節與第 14 節只要求修訂寫「理由與證據」，沒有規定證據的形式與數量；Fix 9、Fix 10 的修正只有重現與先紅測試，沒有外部來源與論證的紀錄。
- 改了什麼：第 10 節加「證據」一點；第 14 節第 2 點加一句指到 `docs/commercial-grade/EVIDENCE.md`；第 15 節加 EV-1 一列並重算統計；第 0 節加 v0.1.9-proposed 一列並補 v0.1.8-proposed 的 SHA。新增 `docs/commercial-grade/EVIDENCE.md`（Fix 9、Fix 10 共 17 段與來源登錄表 S01～S61）。兩份 `contraindication_rules.py` 與 `traffic_light.py`、`medpilot.py`、`server_ocr.py` 只加了指到 EVIDENCE 段落的註解，沒有改行為。INV-M1 的文字沒有改。
- 理由與證據：擁有者的證據規則（2026-12-22，主聊天轉達，原話「1但修的提出的問題跟修法都必須有搜尋多個去重來源有論證不要亂修修到人類看不懂」；規則全文在 `/mnt/project-files/root-phases/evidence-rule.md`；這不是 OWNER_DECISIONS.md 裡有 OD 編號的決定，所以本修訂只記為 proposed）。第 14 節第 6 點：影響證據規則的改變要走本程序。
- 受影響的需求與介面：第 10 節（審查）、第 14 節（修訂程序）、EV-1；沒有程式介面改變。
- 相容與遷移：只會更嚴（多一項審查要檢查的東西）。EVIDENCE.md 的結論：17 段沒有 unsupported；Fix 9 的否認清單版本是 partly supported（比來源寬，已由 Fix 10 收緊）；「否認 A 及 B」有來源衝突（ConText 把 and 當終止詞），列給擁有者（PROJECT_STATE P19）；外語字根（blut、출혈、saign-）缺術語來源，只會升燈，不自行拿掉（P19）。
- 受影響的測試與條件：沒有改測試；全部本機套件照舊通過（PROJECT_STATE 第 7 項）。兩份規則檔仍逐位元組相同（`tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests`）。通過門檻仍是 > 95（OD-16）。
- 擁有者核准與啟用：未核准，proposed。實作狀態：EVIDENCE.md 已寫，待獨立審查。

另提（不是修訂，寫在這裡給擁有者看）：審查 r3a C1 證明「關鍵字前面有否定詞就整句不算」會被換句話繞過（PROJECT_STATE RJ-11）。
比關鍵字規則更穩的做法（B-16 安全閘門只讀原文、B-19 NegEx／ConText 式斷言解析或結構化病史欄位）是 Proposed，要擁有者核准才會進 SAI。
