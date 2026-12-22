# Rootmedicals 主要任務（UX_TASKS）

更新：2026-12-12（Round 3 Fix 4；SAI 稽核 r1 修正：T9 桌面浮窗加 W1～W7 驗收項）。對應驗收 U1（主要任務）與 U3（實際操作截圖）。
同類產品研究與採用的做法在 `UX_BENCHMARK.md`。

## 怎麼量的

- 用真的 app 跑：三個 FastAPI 服務（ebm-rag、llmebm、llmxx-server）都是真的路由、真的前端檔案。
  只有外部依賴換成假的：LLM、Qdrant 檢索、claim verifier、OCR 套件（`tests/e2e/launch_service.py`）。
  病例與文獻都是合成資料，沒有真實病人資料，也沒有呼叫真的 LLM。
- 步驟數 = 使用者要做的點擊與輸入，數字來自瀏覽器 e2e 測試實際做的動作（`tests/e2e/test_browser_e2e.py`），
  不是讀程式碼推算。等待時間不算步驟。
- 截圖：`xvfb-run -a python tests/e2e/capture_screens.py <資料夾>`，每個狀態有 1280×800 與 390×844 兩張，
  檔名 `<nn>-<任務>-<狀態>-<寬度>.png`，存在 `/mnt/project-files/root-review/ux/rootmedicals/`（不進 git）。
  Fix 4 之後的截圖在 `.../rootmedicals/fix4/`（網頁 36 個狀態 × 2 種寬度，加上桌面浮窗 5 張）。
  下面只寫狀態名，例如 `01-doctor-orange` 代表 `01-doctor-orange-1280.png` 與 `01-doctor-orange-390.png`。
- 每一頁在兩種寬度下都有自動檢查：沒有橫向捲動、axe-core 4.14.1 沒有 critical／serious 問題、沒有 JS 錯誤
  （`test_08_main_screen_quality`、`test_09_dialog_states_quality`）。CI 的 `browser e2e (Chrome, py3.12)` 是必要 job。
- 範圍：醫師端有兩個畫面，都在這個 repo：
  1. llmxx-server 的網頁結果頁 `/demo/latest`（路由名稱是歷史留下的，它就是正式的醫師結果頁）。
     它只顯示「用同一把工作站金鑰送出的病例」；用別的金鑰登入看不到（Fix 4，審查 H1）。
     部署時醫師要用和桌面擷取程式同一把工作站金鑰登入。
  2. 桌面浮窗：`llmxx-client/apps/thin-capture-client`（PySide6，Windows）。這裡無法在 Windows 上實際操作，
     截圖是用 Qt offscreen 繪出的真實浮窗（`10-desktop-*`、`w-*`），行為由 `llmxx-server/tests/test_r3_fix4_desktop_widget.py`
     與 `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py` 測；CI 的 `desktop widget (PySide6 offscreen, py3.12)`
     是必要 job，視窗測試不准跳過。浮窗和網頁用同一套 U／F 標準（OD-10），見 T9 的 W1～W7。

## 任務總表

| # | 角色 | 任務 | 實測步驟 | 成功畫面 | e2e 測試 |
|---|---|---|---|---|---|
| T1 | 醫師 | 看這個處置有沒有證據支持 | 0（第一次使用先登入 2 步） | `01-doctor-orange`、`01-doctor-green` | test_01、test_02 |
| T2 | 醫師 | 打開一個主張的來源，看被引用的原文 | 1 | `01-doctor-citation` | test_01 |
| T3 | 醫師 | 記錄採用或不採用（含原因） | 採用 1；不採用 3 | `02-feedback-accept-saved`、`02-feedback-override-saved` | test_01、test_02、test_03 |
| T4 | 醫師 | 資料缺漏或系統出問題時知道下一步 | 0 看到原因；缺 ICD 要回 HIS 補上後重新擷取；服務恢復後 1（重新整理） | `03-doctor-missing-icd`、`03-doctor-service-down` | test_11、test_14 |
| T5 | 醫師 | 在 Medpilot 問一個證據問題並核對來源 | 3（開面板、輸入、送出）＋1 看來源；第一次先登入 2 步 | `04-medpilot-answer`、`04-medpilot-citation` | test_04、test_10、test_11 |
| T6 | 醫師 | 讀一個主題頁（例如 AF） | 2（首頁點 Cardiology → 點 Atrial Fibrillation） | `05-home-tree`、`05-topic-af` | test_05 |
| T7 | 管理員 | 上傳一份指引 PDF 並建立索引 | 上傳頁 4（選檔、挑檔、Extract、確認）；再到 Admin 填來源欄位並 Index | `06-upload-idle`、`07-admin-rag-operations` | test_06、test_07 |
| T8 | 管理員 | 查「這個問題為什麼是這個燈號」 | 5（切到 RAG Operations、填問題、ICD、處置、Run） | `07-admin-query-result` | test_07、test_17 |
| T9 | 醫師 | 在桌面浮窗看結果、點來源、回饋採用／不採用 | 採用 1；不採用 3（不採用、選原因、送出）；打開詳情 1（點浮窗或「詳情與來源」按鈕）；點文獻名稱 1 開網頁結果頁 | `10-desktop-orange-expanded`、`10-desktop-orange-override`、`w-orange-details-keyboard` | test_r3_fix4_desktop_widget、test_sai_r1_desktop_widget_acceptance（Qt offscreen，非瀏覽器） |

下面逐項寫步驟、各種狀態的截圖，以及還沒做到的地方。

## T1 醫師看結果（0 步）

1. 打開 `/demo/latest`。第一次使用時，頁面內的登入表單（不是瀏覽器彈窗）說明要輸入什麼：輸入金鑰 → 按「登入」（2 步）。
   金鑰錯誤時，錯誤寫在欄位旁邊，表單不關閉。
2. 最新一筆病例自動顯示：燈號（圖示＋文字＋顏色）、一句結論、為什麼是這個燈號、文獻怎麼說、判讀用的資料。
   新病例進來時按「重新整理」（1 步）。

   結論下面一行寫病例時間、送出的工作站與病人代號末 6 碼，請醫師確認是自己的病人。
   病史用別的寫法寫出血（例如「No fever and active bleeding」、「目前活動性腸胃道出血」、「s/p ICH」、「active UGIB」）
   一樣是橘燈「先覆核」（Fix 4，審查 C1；`01-doctor-orange-bleeding-words`，test_12）。**範圍**（Fix 5 更正，審查 r3b M-1）：
   這只對詞表與字根收錄的寫法成立（片語表 `tests/fixtures/hard_gate_bleeding_phrases.tsv`，例如柏油便、tarry stool、
   coffee-ground emesis、腦溢血、hemoptysis 都在表裡，Fix 5 才加上）；詞表外的寫法、錯字與數值型的檢驗值（Hb、血小板、INR）
   不會被認出（PROJECT_STATE D19）。Fix 6（審查 r3c H-1）：1 個字母的錯字（hemmorhage）、OCR 的中文空白（「腦 出 血」）與字形混淆（bIeeding）
   也是橘燈（`fix6-02～04-doctor-orange-*`，test_23）；**出血以外的禁忌（懷孕、機械瓣、腎／肝功能不全、一般藥物過敏、交互作用）不檢查**
   （PROJECT_STATE D21），所以綠燈時結論下面固定寫「綠燈不代表沒有禁忌……請醫師自己核對病史。」（`fix6-01-doctor-green-scope-note`，test_24；
   截圖在 repo 外 fix6 資料夾）。
   Fix 9（擁有者 OD-19、審查 r3e）：病歷有沒被明確否定的出血相關字（血、bleeding、transfused、HAS-BLED…）時是黃燈「需確認」，結論寫「病歷提到可能與出血有關的字詞……請先覆核病史，再參考下面的證據」，原因列出命中的字類別（`01-doctor-yellow-bleeding-word`，test_31）；
   「Melanotic stools」等 review e 的寫法是橘燈（`01-doctor-orange-melanotic`）；「Denies melena or hematochezia」是綠燈。工作站名稱不再顯示內部金鑰名稱。
   Medpilot 同樣：問題提到出血相關字最多黃燈，第一則提醒說明原因（`04-medpilot-yellow-bleeding-word`，test_32）；面板按 Esc 關閉、焦點回到按鈕。截圖在 repo 外 fix9 資料夾。
   Fix 10（審查 r3f、SAI 稽核 r6；已實作，待獨立審查）：上一段說的「沒被明確否定的出血相關字」只指**系統字根表裡的字**，表以外的寫法（沒列入的外語、只寫數值或影像描述）認不出來，綠燈說明現在寫出這一點（test_34）。「心悸。痰中有血液。」與「No hematemesis or melena, active bleeding from the stoma」是橘燈（`01-doctor-orange-sputum-blood-zh`、`01-doctor-orange-after-denial-list`，test_33）；「胸痛：無/血絲痰」這種前一欄寫「無」的欄位寫法是黃燈並列出命中的字類別（`01-doctor-yellow-field-list-zh`）；Medpilot 問「痰中有血液」是橘燈、「大量瘀青」是黃燈（`04-medpilot-orange-sputum-blood-zh`、`04-medpilot-yellow-bruise-zh`）。截圖在 repo 外 fix10 資料夾。
   病歷欄位太長、畫面只顯示前段時，那一欄標「已截斷：只顯示前段」並在值後加「…」；禁忌檢查讀全文，但這次不給綠燈，
   原因寫「病歷有欄位太長…請核對完整病歷」（Fix 5，審查 r3b C-1；`fix5-c1-doctor-truncated-*`，test_20，截圖在 repo 外 fix5 資料夾）。

成功畫面：橘燈 `01-doctor-orange`（整頁 `01-doctor-orange-full`）、綠燈 `01-doctor-green`。
其他狀態：需要登入 `01-doctor-signin`、登入錯誤 `01-doctor-signin-error`、還沒有病例 `01-doctor-empty`、
用別台工作站的金鑰登入時看不到這些病例 `01-doctor-other-workstation`（test_15）。

## T2 打開來源（1 步）

1. 點主張後面的 `[n]`。對話框顯示：指引名稱、為什麼引用（支持哪一句主張）、被引用的原文、年份、期刊、
   證據強度（白話，不顯示 `Level_1` 這類代碼）、DOI 連結、文獻編號。Esc 或「關閉」回到原處。

成功畫面：`01-doctor-citation`。
本輪修正：真正的檢索結果把標題、期刊、年份放在 `payload` 裡，結果頁原本讀不到，只顯示內部編號（例如 `SYN_AF`）。
現在讀 `payload`（`llmxx-server/static/js/app.js` v0.9），test_01 會檢查對話框與 `[n]` 的說明文字都是指引名稱。

## T3 採用或不採用（採用 1 步；不採用 3 步）

- 採用：按「採用」（1 步）→ 顯示「已記錄：採用」。
- 不採用：按「不採用…」→ 選一個原因 → 按送出（3 步，說明欄選填）→ 顯示「已記錄：不採用（病人狀況不同）」。
- 記錄後採用／不採用按鈕收起，只留「改變決定」；按「重新整理」或重開頁面仍顯示已記錄的決定（從伺服器的回饋紀錄讀回，
  最新一筆為準）。按「改變決定」再選一次（Fix 5，審查 r3b M-2；`fix5-m2-doctor-recorded-after-refresh`、
  `fix5-m2-doctor-change-decision`，test_22）。
  沒選原因就送出時，錯誤寫在原因欄旁邊，什麼都不會送出。server 也做同樣的檢查（缺原因回 422 與欄位錯誤，test_03）。

成功畫面：`02-feedback-accept-saved`、`02-feedback-override-saved`。錯誤狀態：`02-feedback-override-error`。
差距：對標建議是 2 次點擊完成不採用（`UX_BENCHMARK.md` 做法 8）；現在是 3 次。

## T4 資料缺漏或系統出問題（0 步看懂；恢復後 1 步）

- 缺 ICD-10：灰色「無法判讀」，結論直接寫「病歷沒有可對應的 ICD-10 診斷碼…請在病歷補上診斷碼後，重新擷取送出」，
  不再叫醫師按「重新整理」（Fix 4，審查 M1；`03-doctor-missing-icd`，test_14）。判讀用的資料在 ICD-10 那一欄標「缺：請補 ICD-10」。
  （病史若有活動性出血，即使缺 ICD，安全規則仍給橘燈「先覆核」。）
  修正要回 HIS 改病歷、再按一次擷取；在頁面或浮窗上直接改再重送還沒做。
- 證據服務連不上：灰色「無法判讀」，原因寫「證據服務暫時無法連線」，說明這不是臨床判讀，
  並說下一步「請稍後按「重新整理」再試；持續發生請聯絡系統管理員」。灰燈時不問採用／不採用（`03-doctor-service-down`）。
  服務恢復後按「重新整理」（1 步）。

## T5 Medpilot 問答（3 步＋1 步看來源）

1. 在首頁按 Medpilot 按鈕打開面板（1 步，`04-medpilot-open`）。
2. 輸入問題（1 步）→ Enter 或「送出問題」（1 步）。第一次使用時，頁面內登入表單出現（`04-medpilot-signin`），
   登入後問題自動重送。
3. 等待時顯示目前階段與「取消」按鈕（`04-medpilot-loading`）。
4. 回答：燈號、一句結論、分段說明，每段有 `[n]` 與白話證據確定性（`04-medpilot-answer`）。
   點 `[n]` 看指引名稱與原文（1 步，`04-medpilot-citation`）。

問題裡描述的病人有出血等禁忌時（例如「心房顫動病人上週腦溢血，現在可以開 apixaban 嗎？」），回答是橘燈「先覆核」，
「請注意」第一條是禁忌警示，證據等級再高也不顯示綠燈「可參考」（Fix 5，審查 r3b H-1；`fix5-h1-medpilot-answer-top`，test_21）。
差距：回答第一句仍是文獻建議的原文，沒有改寫成「這位病人不適用」（PROJECT_STATE D20）。
綠燈回答下面也有同一段範圍說明（Fix 6，`fix6-05-medpilot-green-scope-note`，test_24）。差距：問題只要提到出血，連一般文獻問題也會是橘燈並說偵測到病人端禁忌
（SAI 稽核 r3 M-1，PROJECT_STATE D22、B-24，等擁有者在 P4 確認）。
其他狀態：證據不足時是灰色獨立狀態，不引用來源，列出「你可以這樣做」（`04-medpilot-insufficient`）；
空白問題時輸入框下寫「請先輸入問題。」，並用 aria-describedby 連到輸入框（Fix 4 前只有紅框；`04-medpilot-empty-question`，test_19）；證據服務連不上時寫「暫時無法使用」並有「再試一次」，
不顯示 Traceback 或 raw JSON（`04-medpilot-service-down`）。問題與病歷文字一律當純文字顯示（test_10）。
鍵盤：首頁第一個 Tab 是「跳到 Medpilot 證據問答」，按 Enter 直接打開並把焦點放進輸入框；關閉時焦點回到按鈕（test_19）。
Fix 3 修正：「請注意」區不再在每個回答下面顯示「沒有 ICD-10 診斷碼（自由問答時正常）」（警示疲勞，
`llmebm/tests/test_r3_medpilot_warning_noise.py`）；證據服務停機不再被說成「伺服器尚未設定金鑰」。

## T6 主題頁

1. 首頁點 Cardiology（1 步，`05-home-specialties`）→ 科別樹列出 Atrial Fibrillation（`05-home-tree`）→ 點它（1 步）。
   科別樹和搜尋讀同一份主題索引（Fix 4，審查 M3）；e2e test_05 走完整條路。
2. 主題頁顯示狀態徽章（這個測試環境沒有產生內容，所以是英文的「No content」），沒有內容的段落明說還沒產生（`05-topic-af`）。
3. 首頁的「已有實證內容的主題」卡只在主題真的有已發布內容時出現；測試環境沒有，所以不顯示
   （原本的「Featured buyer demo … evidence-backed AF topic」橫幅已拿掉）。

差距：搜尋要先登入（M4-6 的設計）；主題頁的狀態字樣仍是英文；「最近／追蹤」入口還沒做。

## T7 管理員上傳指引並建立索引

1. 打開 ebm-rag 上傳頁；第一次使用時頁面內登入（2 步，`06-upload-signin`）。
2. 按「選擇 PDF」→ 在檔案視窗挑檔 → 按「開始擷取」→ 確認對話框按「開始擷取」（4 步，`06-upload-idle`）。
   沒選檔就按「開始擷取」時，錯誤寫在檔案欄旁（`06-upload-no-file-error`）。處理分五個階段顯示，可以中途停止（有確認）；
   沒有在處理時不顯示「停止處理」（Fix 4，審查 M4；test_16）。上傳頁與頁首已改成中文，頁首只有一個「管理後台」入口。
3. 到 Admin → RAG Operations：填 Citation、DOI、年份、科別、疾病等欄位，按 Index（`07-admin-rag-operations`）。
   額外的 `external_meta` JSON 變成選填。文獻清單在 `07-admin-literature`，系統狀態在 `07-admin-system`。

差距：e2e 環境沒有 OCR／版面模型，所以沒有實際跑完五個階段，也沒有處理中的截圖；整個流程的實測步驟數還沒量。
Admin 頁（ebm-rag `/admin`）的分頁、表單與欄位錯誤仍是英文，只有查詢結果摘要改成中文。

## T8 管理員查燈號原因（5 步）

1. Admin → 切到 RAG Operations 分頁（1 步；分頁可用鍵盤左右鍵切換）。
2. Query Tester 填問題、ICD-10、處置（3 步）→ 按 Run（1 步）。
3. 結果：帶文字的燈號徽章與白話說明、「這次回答有 N 條證據主張、M 個需要注意的地方」、提醒的白話原因、
   主張表格（主題、證據強度用白話、引用段落；表格在自己的捲動框裡，390 px 時整頁不會被撐寬），
   `status=`、分數、查詢計畫、驗證器與原始代碼收進預設收合的「技術細節（維運用）」（Fix 4，審查 M5；
   `07-admin-query-result`、整頁 `07-admin-query-result-full`，test_17 在查詢之後量寬度）。
   下面仍有給工程師看的原始 JSON 框。
   欄位錯誤（空白問題、ICD 格式錯）寫在欄位旁，什麼都不會送出（`07-admin-query-field-error`）。

差距：`case_context` 與 `filters` 仍是 JSON 文字框（有預設值，可以不改）；對標的「從病例紀錄點『為什麼』2 步看完」
還沒做；表單文字仍是英文；引用段落欄顯示的是段落編號（例如 `SYN_AF:chunk:000001`）。

## T9 桌面浮窗（llmxx-client/apps/thin-capture-client）

1. 醫師在 HIS 按 Ctrl+Alt+G；浮窗顯示燈號（圖示＋文字＋顏色）、診斷、ICD、處置與一句結論；點一下浮窗、
   或用 Tab 走到「詳情與來源」按 Enter／空白鍵，展開詳情（SAI 稽核 r1 H-3 新增按鈕，`w-orange-details-keyboard`）。
2. 只有橘燈「先覆核」時浮窗才 always-on-top；綠／黃／灰是一般視窗，不擋 HIS（Fix 4，審查 M2）。
3. 灰色和網頁同一個意思：「○ 無法判讀」；送出後還在等結果時另顯示「… 處理中」（`10-desktop-gray`、`10-desktop-pending`）。
4. 展開區的文獻名稱是連結，點了打開網頁版結果頁（`/demo/latest`，同一把工作站金鑰）看引用原文（1 步）。
   浮窗本身不顯示原文段落。
5. 綠／黃／橘燈時下方有「採用」（1 步）與「不採用」→ 選原因 → 「送出不採用」（3 步）；原因和網頁相同，
   選「其他」要寫說明；送到伺服器的回饋 API（`10-desktop-orange-override`）。灰燈與處理中不問採用。

### T9 的驗收項（和網頁同樣嚴格；SAI 稽核 r1 H-3）

網頁的 U／F 條件逐條對到浮窗。測試都在 `llmxx-server/tests/test_sai_r1_desktop_widget_acceptance.py`（下表寫函式名），
用真的 `DoctorAlertWidget` 視窗（Qt offscreen），CI job「desktop widget (PySide6 offscreen, py3.12)」必跑、不准跳過。

| 項 | 對應網頁條件 | 要求 | 測試 | 截圖（`sai-fix-r1/`） |
|---|---|---|---|---|
| W1 | F7 | HIS 畫面 OCR 來的 Dx／Tx 一律當純文字顯示，不會被畫成 HTML（圖片、連結、粗體都不生效） | `test_w1_patient_text_from_the_his_screen_is_plain_text_not_html` | — |
| W2 | F4 | 任何字級（A－～A＋）、收合或展開、打開「不採用」列，視窗都在螢幕可用範圍內，各列不重疊、按鈕不被截斷；放不下時詳情區自己捲動 | `test_w2_window_fits_the_available_screen_at_every_zoom_collapsed_and_expanded`、`test_w2_jump_to_largest_text_while_details_are_open_still_fits_without_overlap`、`test_w2_override_row_fits_at_every_zoom` | `w-green-max-zoom-expanded`、`w-orange-override-no-reason` |
| W3 | F5 | 每個按鈕、選單、輸入框都能用 Tab 走到，而且有讀得出來的名稱（A－／A＋有「縮小字／放大字」） | `test_w3_every_control_is_reachable_by_tab_and_has_a_readable_name` | — |
| W4 | F5 | 詳情與文獻來源可以只用鍵盤打開與收合 | `test_w4_details_and_sources_open_from_the_keyboard` | `w-orange-details-keyboard` |
| W5 | U4 | 醫師看得到的字沒有系統原因代碼、session id、分數 | `test_w5_doctor_view_shows_no_internal_codes_session_ids_or_scores` | `w-orange`、`w-yellow` |
| W6 | F8 | 燈號是圖示＋文字＋顏色；四個燈號的圖示與字和網頁 `rm_ui.js` 相同（灰＝○ 無法判讀） | `test_w6_light_is_icon_word_and_colour_and_gray_matches_the_web_page` | `w-green`、`w-gray-cannot-assess` |
| W7 | U5 | 處理中與流程錯誤各有自己的字，兩者都不問採用與否 | `test_w7_processing_and_error_states_say_what_they_are_and_ask_nothing` | `w-pending`、`w-error` |

既有的浮窗測試（`test_r3_fix4_desktop_widget.py`）照舊：只有橘燈置頂、灰燈沒有回饋、文獻名稱是跳脫過的連結、
採用與不採用真的送到伺服器、沒選原因不送出。截圖重產：`QT_QPA_PLATFORM=offscreen python tests/e2e/capture_widget_screens.py <資料夾>`。

在這裡跑不到、要 Windows 實機（不是放寬條件，是環境限制，部署前要做，SAI 第 11 節第 4 點）：
浮窗貼在 HIS 視窗旁的定位、Ctrl+Alt+G 熱鍵、真的螢幕擷取與 OCR、Windows DPI 縮放、工作列最小化與還原、
螢幕閱讀器（NVDA、朗讀程式）實際朗讀、醫師實測計時（UX_BENCHMARK B-07）。

差距：上面這些 Windows 項目沒有實機操作過；回饋是同步送出（最多等 5 秒）；收合時「不採用」列的說明欄只顯示
「說明（選…」，完整提示要展開或放大視窗才看得到（選「其他」沒寫說明時會在下方顯示錯誤）。

## 其他畫面

- 醫學審核（llmebm `/admin`）：`08-review-admin`。重新產生與核准都用頁面內確認框。
  e2e 沒有種草稿，所以審核流程（對標約 6 步）沒有實測。
- LAVA 設定（營運設定頁）：`09-llm-setup`。

## 截圖清單（Fix 4：網頁 36 個狀態 × 2 種寬度 = 72 張，加桌面浮窗 5 張；SAI 稽核 r1 再加浮窗 9 張）

01-doctor-signin、01-doctor-signin-error、01-doctor-empty、01-doctor-orange、01-doctor-orange-full、01-doctor-citation、
01-doctor-orange-bleeding-words、01-doctor-yellow-bleeding-word、01-doctor-orange-melanotic（Fix 9）、01-doctor-other-workstation、
01-doctor-green、02-feedback-override-error、02-feedback-override-saved、02-feedback-accept-saved、03-doctor-missing-icd、
03-doctor-service-down、04-medpilot-open、04-medpilot-signin、04-medpilot-service-down、04-medpilot-answer、
04-medpilot-citation、04-medpilot-yellow-bleeding-word、04-medpilot-orange-melanotic（Fix 9）、04-medpilot-loading、04-medpilot-insufficient、04-medpilot-empty-question、05-home-specialties、
05-home-tree、05-topic-af、06-upload-signin、06-upload-idle、06-upload-no-file-error、07-admin-literature、
07-admin-rag-operations、07-admin-query-field-error、07-admin-query-result、07-admin-query-result-full、07-admin-system、
08-review-admin、09-llm-setup。

桌面浮窗（單張，浮窗本身的大小）：10-desktop-orange-expanded、10-desktop-orange-override、10-desktop-green、
10-desktop-gray、10-desktop-pending。

SAI 稽核 r1 的浮窗截圖（`/mnt/project-files/root-review/ux/rootmedicals/sai-fix-r1/`，Qt offscreen 800×800 螢幕）：
w-green、w-yellow、w-orange、w-orange-details-keyboard、w-orange-override-no-reason、w-gray-cannot-assess、
w-pending、w-error、w-green-max-zoom-expanded。
