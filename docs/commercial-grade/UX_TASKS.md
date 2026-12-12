# Rootmedicals 主要任務（UX_TASKS）

更新：2026-12-12（Round 3 Fix 3）。對應驗收 U1（主要任務）與 U3（實際操作截圖）。
同類產品研究與採用的做法在 `UX_BENCHMARK.md`。

## 怎麼量的

- 用真的 app 跑：三個 FastAPI 服務（ebm-rag、llmebm、llmxx-server）都是真的路由、真的前端檔案。
  只有外部依賴換成假的：LLM、Qdrant 檢索、claim verifier、OCR 套件（`tests/e2e/launch_service.py`）。
  病例與文獻都是合成資料，沒有真實病人資料，也沒有呼叫真的 LLM。
- 步驟數 = 使用者要做的點擊與輸入，數字來自瀏覽器 e2e 測試實際做的動作（`tests/e2e/test_browser_e2e.py`），
  不是讀程式碼推算。等待時間不算步驟。
- 截圖：`xvfb-run -a python tests/e2e/capture_screens.py <資料夾>`，每個狀態有 1280×800 與 390×844 兩張，
  檔名 `<nn>-<任務>-<狀態>-<寬度>.png`，存在 `/mnt/project-files/root-review/ux/rootmedicals/`（不進 git）。
  下面只寫狀態名，例如 `01-doctor-orange` 代表 `01-doctor-orange-1280.png` 與 `01-doctor-orange-390.png`。
- 每一頁在兩種寬度下都有自動檢查：沒有橫向捲動、axe-core 4.14.1 沒有 critical／serious 問題、沒有 JS 錯誤
  （`test_08_main_screen_quality`、`test_09_dialog_states_quality`）。CI 的 `browser e2e (Chrome, py3.12)` 是必要 job。
- 範圍：本 repo 的醫師端是 llmxx-server 的結果頁 `/demo/latest`。桌面浮窗（llmxx-client 的 thin-capture client）
  在另一個 repo，不在這份清單。

## 任務總表

| # | 角色 | 任務 | 實測步驟 | 成功畫面 | e2e 測試 |
|---|---|---|---|---|---|
| T1 | 醫師 | 看這個處置有沒有證據支持 | 0（第一次使用先登入 2 步） | `01-doctor-orange`、`01-doctor-green` | test_01、test_02 |
| T2 | 醫師 | 打開一個主張的來源，看被引用的原文 | 1 | `01-doctor-citation` | test_01 |
| T3 | 醫師 | 記錄採用或不採用（含原因） | 採用 1；不採用 3 | `02-feedback-accept-saved`、`02-feedback-override-saved` | test_01、test_02、test_03 |
| T4 | 醫師 | 資料缺漏或系統出問題時知道下一步 | 0 看到原因；恢復後 1（重新整理） | `03-doctor-missing-icd`、`03-doctor-service-down` | test_11 |
| T5 | 醫師 | 在 Medpilot 問一個證據問題並核對來源 | 3（開面板、輸入、送出）＋1 看來源；第一次先登入 2 步 | `04-medpilot-answer`、`04-medpilot-citation` | test_04、test_10、test_11 |
| T6 | 醫師 | 讀一個主題頁（例如 AF） | 首頁 1 步選科別，再逐層展開科別樹到主題；可直接開主題網址 | `05-home-tree`、`05-topic-af` | test_05 |
| T7 | 管理員 | 上傳一份指引 PDF 並建立索引 | 上傳頁 4（選檔、挑檔、Extract、確認）；再到 Admin 填來源欄位並 Index | `06-upload-idle`、`07-admin-rag-operations` | test_06、test_07 |
| T8 | 管理員 | 查「這個問題為什麼是這個燈號」 | 5（切到 RAG Operations、填問題、ICD、處置、Run） | `07-admin-query-result` | test_07 |

下面逐項寫步驟、各種狀態的截圖，以及還沒做到的地方。

## T1 醫師看結果（0 步）

1. 打開 `/demo/latest`。第一次使用時，頁面內的登入表單（不是瀏覽器彈窗）說明要輸入什麼：輸入金鑰 → 按「登入」（2 步）。
   金鑰錯誤時，錯誤寫在欄位旁邊，表單不關閉。
2. 最新一筆病例自動顯示：燈號（圖示＋文字＋顏色）、一句結論、為什麼是這個燈號、文獻怎麼說、判讀用的資料。
   新病例進來時按「重新整理」（1 步）。

成功畫面：橘燈 `01-doctor-orange`（整頁 `01-doctor-orange-full`）、綠燈 `01-doctor-green`。
其他狀態：需要登入 `01-doctor-signin`、登入錯誤 `01-doctor-signin-error`、還沒有病例 `01-doctor-empty`。

## T2 打開來源（1 步）

1. 點主張後面的 `[n]`。對話框顯示：指引名稱、為什麼引用（支持哪一句主張）、被引用的原文、年份、期刊、
   證據強度（白話，不顯示 `Level_1` 這類代碼）、DOI 連結、文獻編號。Esc 或「關閉」回到原處。

成功畫面：`01-doctor-citation`。
本輪修正：真正的檢索結果把標題、期刊、年份放在 `payload` 裡，結果頁原本讀不到，只顯示內部編號（例如 `SYN_AF`）。
現在讀 `payload`（`llmxx-server/static/js/app.js` v0.9），test_01 會檢查對話框與 `[n]` 的說明文字都是指引名稱。

## T3 採用或不採用（採用 1 步；不採用 3 步）

- 採用：按「採用」（1 步）→ 顯示「已記錄：採用」。
- 不採用：按「不採用…」→ 選一個原因 → 按送出（3 步，說明欄選填）。
  沒選原因就送出時，錯誤寫在原因欄旁邊，什麼都不會送出。server 也做同樣的檢查（缺原因回 422 與欄位錯誤，test_03）。

成功畫面：`02-feedback-accept-saved`、`02-feedback-override-saved`。錯誤狀態：`02-feedback-override-error`。
差距：對標建議是 2 次點擊完成不採用（`UX_BENCHMARK.md` 做法 8）；現在是 3 次。

## T4 資料缺漏或系統出問題（0 步看懂；恢復後 1 步）

- 缺 ICD-10：判讀用的資料在 ICD-10 那一欄標「缺：請補 ICD-10」，原因清單也寫要補上後重送（`03-doctor-missing-icd`）。
  這個合成病例的病史有活動性出血，所以即使缺 ICD，病史的安全規則仍給橘燈「先覆核」。
  修正要回 HIS 改病歷、等下次擷取；在頁面上直接改再重送還沒做（屬於桌面浮窗，另一個 repo）。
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

其他狀態：證據不足時是灰色獨立狀態，不引用來源，列出「你可以這樣做」（`04-medpilot-insufficient`）；
空白問題的錯誤寫在輸入框旁（`04-medpilot-empty-question`）；證據服務連不上時寫「暫時無法使用」並有「再試一次」，
不顯示 Traceback 或 raw JSON（`04-medpilot-service-down`）。問題與病歷文字一律當純文字顯示（test_10）。
本輪修正：「請注意」區不再在每個回答下面顯示「沒有 ICD-10 診斷碼（自由問答時正常）」（警示疲勞，
`llmebm/tests/test_r3_medpilot_warning_noise.py`）；證據服務停機不再被說成「伺服器尚未設定金鑰」。

## T6 主題頁

1. 首頁選科別（1 步，`05-home-specialties`）→ 科別樹逐層展開（`05-home-tree`）→ 點主題。
2. 主題頁顯示狀態徽章（這個測試環境沒有產生內容，所以是「No content」），沒有內容的段落明說還沒產生（`05-topic-af`）。

差距：從首頁到主題的步驟數依科別樹深度而定，e2e 只量到選科別與直接開主題網址；
對標建議「搜尋或最近／追蹤進入 ≤2 步」（做法 16）還沒有驗證。

## T7 管理員上傳指引並建立索引

1. 打開 ebm-rag 上傳頁；第一次使用時頁面內登入（2 步，`06-upload-signin`）。
2. 按「Choose PDF」→ 在檔案視窗挑檔 → 按「Extract」→ 確認對話框按「Start extraction」（4 步，`06-upload-idle`）。
   沒選檔就按 Extract 時，錯誤寫在檔案欄旁（`06-upload-no-file-error`）。處理分五個階段顯示，可以中途停止（有確認）。
3. 到 Admin → RAG Operations：填 Citation、DOI、年份、科別、疾病等欄位，按 Index（`07-admin-rag-operations`）。
   額外的 `external_meta` JSON 變成選填。文獻清單在 `07-admin-literature`，系統狀態在 `07-admin-system`。

差距：e2e 環境沒有 OCR／版面模型，所以沒有實際跑完五個階段，也沒有處理中的截圖；整個流程的實測步驟數還沒量。

## T8 管理員查燈號原因（5 步）

1. Admin → 切到 RAG Operations 分頁（1 步；分頁可用鍵盤左右鍵切換）。
2. Query Tester 填問題、ICD-10、處置（3 步）→ 按 Run（1 步）。
3. 結果有帶文字的燈號徽章、主張表格，以及給工程師看的原始 JSON（`07-admin-query-result`）。
   欄位錯誤（空白問題、ICD 格式錯）寫在欄位旁，什麼都不會送出（`07-admin-query-field-error`）。

差距：`case_context` 與 `filters` 仍是 JSON 文字框（有預設值，可以不改）；對標的「從病例紀錄點『為什麼』2 步看完」
還沒做；表格仍顯示 `Level_1` 這類代碼（這是工程頁）。

## 其他畫面

- 醫學審核（llmebm `/admin`）：`08-review-admin`。重新產生與核准都用頁面內確認框。
  e2e 沒有種草稿，所以審核流程（對標約 6 步）沒有實測。
- LAVA 設定（營運設定頁）：`09-llm-setup`。

## 截圖清單（33 個狀態 × 2 種寬度 = 66 張）

01-doctor-signin、01-doctor-signin-error、01-doctor-empty、01-doctor-orange、01-doctor-orange-full、01-doctor-citation、
01-doctor-green、02-feedback-override-error、02-feedback-override-saved、02-feedback-accept-saved、03-doctor-missing-icd、
03-doctor-service-down、04-medpilot-open、04-medpilot-signin、04-medpilot-service-down、04-medpilot-answer、
04-medpilot-citation、04-medpilot-loading、04-medpilot-insufficient、04-medpilot-empty-question、05-home-specialties、
05-home-tree、05-topic-af、06-upload-signin、06-upload-idle、06-upload-no-file-error、07-admin-literature、
07-admin-rag-operations、07-admin-query-field-error、07-admin-query-result、07-admin-system、08-review-admin、09-llm-setup。
