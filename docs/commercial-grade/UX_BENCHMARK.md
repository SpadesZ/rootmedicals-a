# Rootmedicals 同類產品研究（UX_BENCHMARK）

更新：2026-12-12（Round 3 Fix 3）。對應驗收 U2。
內容整理自 2026-12-11 的 UX 對標報告（`/mnt/project-files/root-review/ux/rootmedicals-benchmark.md`）。
那份報告只引用實際打開過的網頁；網頁沒寫到的地方寫「頁面未說明」。下面的網址全部照抄那份報告，沒有新增來源。
主要任務與截圖在 `UX_TASKS.md`。

## 1. 同類產品（8 個）

| 產品 | 來源 | 值得借的做法 |
|---|---|---|
| UpToDate（含 Expert AI、Interactions） | https://www.wolterskluwer.com/en/solutions/uptodate/policies-legal/grading-guide ；https://www.wolterskluwer.com/en-nz/expert-insights/reimagine-trust-for-todays-healthcare-with-uptodate-expert-ai ；https://www.wolterskluwer.com/en/solutions/uptodate/resources/facts-comparisons/drug-interactions | 用文字措辭表達建議強度（"We recommend" 強、"We suggest" 弱）；一條建議一個等級；交互作用警示分級並可篩選 |
| OpenEvidence | https://www.openevidence.com/news/new-feature-why-was-this-source-cited ；https://www.techtarget.com/healthtechanalytics/news/366645822/OpenEvidence-adds-real-time-evidence-quality-grading-to-AI ；https://www.aafp.org/afp/afp-community-blog/how-are-clinicians-utilizing-artificial-intelligence-to-answer-medical-questions ；https://wiki.ubc.ca/Open_Evidence | 每個來源說明「為什麼被引用」；只在有明確證據主張的問題上給 A–D 證據等級 |
| DynaMed | https://about.ebsco.com/clinical-decisions/dynamed-solutions/about/evidence-based-process/methodology ；https://about.ebsco.com/ar/node/75681 | 結論與建議放最上面，證據摘要分層放下面（這兩頁沒寫證據等級標籤，不引用） |
| Epocrates | https://apps.apple.com/us/app/epocrates-drug-info-pill-id/id281935788 ；https://www.epocrates.com/online/interaction-check | 結果數量直接寫在標題；離線可用 |
| Isabel DDx | https://info.isabelhealthcare.com/blog/optimising-your-differential-diagnosis-with-isabel-pro ；https://isabelhealthcare.com/products | 顯示配對依據；明講分數只根據輸入條件、不是這位病人的臨床機率；紅旗子集合 |
| BMJ Best Practice | https://bestpractice.bmj.com/info/evidence-tables/ | 從結論一次點擊看證據表（PICO＋GRADE 確定性）；有明確的「效果未知」狀態 |
| Glass Health | https://glass.health/resources/ai-diagnosis ；https://glass.health/features（只取得 meta） | Can't Miss 診斷要醫師做處置或寫排除理由；產出直接是病歷格式 |
| Elicit | https://elicit.com/solutions/systematic-review | 句子級引用：每個 AI 主張連到原文那一句 |

## 2. 設計指引與研究

| 指引／研究 | 來源 | 重點 |
|---|---|---|
| CDS Hooks 卡片規格（HL7） | https://build.fhir.org/ig/HL7/cds-hooks/en/StructureDefinition-CDSHooksResponse.html ；https://www.hl7.org/fhir/codesystem-cdshooks-indicator.html ；https://build.fhir.org/ig/HL7/cds-hooks/en/StructureDefinition-CDSHooksFeedback-definitions.html | 一句少於 140 字元的 summary；indicator 只有 info／warning／critical；必有 source；回饋 accepted／overridden，overridden 要有原因 |
| CDS 五個正確（HealthIT.gov） | https://www.healthit.gov/sites/default/files/clinicaldecisionsupport_tipsheet.pdf | 正確資訊、對象、管道、格式、工作流程時點 |
| 警示疲勞（AHRQ PSNet） | https://psnet.ahrq.gov/primer/alert-fatigue | 減少無關警示、依嚴重度分層、只有高嚴重度才中斷 |
| Poly 等 2020（JMIR Med Inform） | https://pmc.ncbi.nlm.nih.gov/articles/PMC7400042/ | 警示平均忽略率 46.2%–96.2% |
| Bates 等 2003（JAMIA） | https://pmc.ncbi.nlm.nih.gov/articles/PMC264429 | 速度最重要；給替代方案而不只叫停；一頁放得下；只在需要時才多要資料；追蹤採用率 |
| FDA CDS 軟體指引（2026-01-29） | https://www.fda.gov/media/109618/download | 醫師要能獨立檢視建議的依據；顯示需要的輸入、已知限制、缺漏或異常輸入 |
| WCAG 2.2 | https://w3.org/WAI/standards-guidelines/wcag/new-in-22/ ；https://w3.org/WAI/WCAG22/Understanding/use-of-color.html ；https://w3.org/WAI/WCAG22/Understanding/contrast-minimum.html | 顏色不能是唯一資訊；文字對比 ≥4.5:1；目標尺寸、拖曳替代、免重複輸入、無障礙登入 |

## 3. 採用的做法與狀態

狀態：**已實作**＝在本 repo 的網頁上做了，並有測試或截圖；**部分**＝做了一部分；**未做**；
**不在本 repo**＝屬於桌面浮窗（llmxx-client，另一個 repo）。編號沿用對標報告第 2 節。

| # | 優先 | 做法 | 理由（來源） | 狀態 | 證據 |
|---|---|---|---|---|---|
| 1 | P0 | 燈號兩個軸：臨床只有綠／黃／橘；系統無法判讀一律灰色「無法判讀」，未知值不強制變黃 | CDS Hooks indicator；FDA（缺漏輸入要明示） | 已實作（三個網頁共用 `rm_ui.js`） | `tests/test_r3_shared_ui_kit.py`；e2e test_11；`03-doctor-service-down` |
| 2 | P0 | 燈號永遠是圖示＋文字＋顏色；色票對比合格 | WCAG 1.4.1、1.4.3 | 已實作 | e2e test_07 檢查徽章有文字；test_08 axe 無 critical／serious |
| 3 | P0 | 一句結論先行，細節收起 | CDS Hooks summary／detail；Bates | 已實作（結果頁、Medpilot） | `01-doctor-orange`、`04-medpilot-answer` |
| 4 | P0 | 主張層級引用：`[n]` 打開來源卡，有標題、年份、期刊、DOI、被引用原文、為什麼引用 | Elicit；OpenEvidence "Why Cited"；BMJ；FDA | 已實作（結果頁、Medpilot）。本輪修正結果頁標題原本顯示內部編號 | e2e test_01、test_04；`01-doctor-citation`、`04-medpilot-citation` |
| 5 | P0 | 證據強度用醫師的話（確定性高／中／低），不顯示 `Level_1`、`Grade_A` | UpToDate；BMJ；OpenEvidence | 部分：醫師畫面已改；管理員 Query Tester 表格仍顯示代碼（工程頁） | `01-doctor-citation`；`07-admin-query-result` |
| 6 | P0 | 「證據不足」是獨立狀態，有下一步 | FDA；BMJ「效果未知」；Isabel | 部分：Medpilot 灰色獨立狀態＋「你可以這樣做」；搜了什麼範圍、找到幾篇還沒顯示 | e2e test_04；`04-medpilot-insufficient` |
| 7 | P0 | 橘燈給帶引用的替代方案，臨床句子由 server 依證據產生 | Bates；Glass Can't Miss | 未做：橘燈說明原因與「先覆核」，沒有替代方案。桌面浮窗寫死的句子不在本 repo | `01-doctor-orange` |
| 8 | P0 | 採用／不採用＋原因，server 存起來 | CDS Hooks overrideReasons、feedback；Bates | 部分：結果頁已實作（server 缺原因回 422）；不採用要 3 次點擊（目標 2）；Medpilot 沒有回饋；管理頁沒有採用率報表 | e2e test_01、test_02、test_03 |
| 9 | P0 | 顯示判讀用了哪些輸入、缺了哪些 | FDA；WCAG 3.3.7；Bates | 部分：結果頁顯示「已擷取／缺」；在頁面上修正後重送屬桌面浮窗，不在本 repo | `03-doctor-missing-icd` |
| 10 | P1 | 分層打擾：只有橘燈會跳出置頂 | AHRQ PSNet；Poly 2020 | 不在本 repo（桌面浮窗）。本輪在 Medpilot 拿掉每次都出現的「沒有 ICD-10 碼（自由問答時正常）」 | `llmebm/tests/test_r3_medpilot_warning_noise.py` |
| 11 | P1 | 速度看得見：顯示階段、可取消；量 p50／p95 | Bates；Isabel；AAFP | 部分：Medpilot 分階段等待＋取消；上傳五個階段可停止；p50／p95 還沒量 | `04-medpilot-loading` |
| 12 | P1 | 管理端用表單取代手打 JSON | Bates；WCAG 3.3.7 | 部分：建立索引有來源欄位，JSON 變選填；Query Tester 有問題／ICD／處置欄位；`case_context`、`filters` 仍是 JSON | `07-admin-rag-operations`、`07-admin-query-field-error` |
| 13 | P1 | 審核者一鍵看證據表（PICO、確定性） | BMJ evidence tables | 未做 | — |
| 14 | P1 | 每篇文獻的生命週期一頁看完 | Bates（知識維護） | 未做（有文獻清單） | `07-admin-literature` |
| 15 | P1 | 多條主張依嚴重度排序、分組、數量寫在標題 | UpToDate Interactions；Epocrates | 未做 | — |
| 16 | P1 | 搜尋優先的導覽，首頁到主題 ≤2 步 | Bates；Isabel | 未驗證：首頁有搜尋，但沒有量步驟 | `05-home-specialties` |
| 17 | P2 | 頁內對話框取代瀏覽器 prompt／confirm／alert；API 金鑰用遮蔽輸入 | WCAG 3.3.8 | 已實作 | e2e `no_native_dialog`；`01-doctor-signin`、`04-medpilot-signin` |
| 18 | P2 | 鍵盤可操作、點擊目標夠大 | WCAG 2.5.8、2.5.7、2.4.11 | 部分：上傳按鈕是真的按鈕、管理頁分頁可用方向鍵、axe 無 critical／serious；目標尺寸沒有逐一量 | e2e test_06、test_07、test_08 |
| 19 | P2 | 一鍵複製結論＋引用到病歷 | Glass；五個正確之正確格式 | 未做 | — |
| 20 | P2 | 頁面 `lang` 與實際語言一致 | WCAG | 未做：ebm-rag 頁面是 `lang="en"`，llmebm 是 `zh-TW` 但有大量英文 | — |

## 4. 還沒做的重點（依優先序）

1. 橘燈的替代方案（做法 7）：要由 server 依證據產生並帶引用，不能寫死。
2. 回饋：不採用改成 2 次點擊、Medpilot 加回饋、管理頁看各燈號的採用率（做法 8）。
3. 證據不足時說明搜尋範圍與找到的篇數（做法 6）。
4. 管理端剩下的 JSON 欄位（做法 12）與審核用證據表（做法 13）。
5. 速度 p50／p95 的量測與目標（做法 11），需要團隊決定目標值。
6. 找 2–3 位醫師用真的畫面計時，驗證 `UX_TASKS.md` 的步驟數。
