# Rootmedicals EVIDENCE（修正的來源與論證）

這份檔案照擁有者的證據規則（2026-12-22，主聊天轉達；規則全文在 `/mnt/project-files/root-phases/evidence-rule.md`）記錄 Fix 9 與 Fix 10 每一個修正的來源與論證：

- 問題：重現已經記錄在審查報告與 commit 訊息（先紅測試），這裡只寫位置。
- 來源：獨立、去重後的來源（醫療安全項目至少 3 個）。同一份文件的轉載或摘要只算 1 個。
- 論證：為什麼這些來源支持這個修法，為什麼選這個修法而不是別的。
- 結論：supported（有足夠來源）／partly supported（部分有來源，缺口寫明）／unsupported（沒有來源）。

範圍：Fix 9（`9870c97` 之後到 `5abb864`，程式 commit `2a3cc15`，審查 r3e）與 Fix 10（`5abb864` 之後到 `8e41e0d`，程式 commit `294e466`，審查 r3f 與 SAI 稽核 r6）。程式註解用 `EV-RM-…` 指到這裡的段落。

搜尋只用一般的臨床或技術字詞，沒有用病人樣的文字或任何私人資訊。「讀取日」是本次證據整理讀到該頁的日期（UTC）。

本檔沒有改任何程式行為。規則檔（兩份 `contraindication_rules.py`）只加了指到本檔的註解。

## 總表

| 段落 | 修正 | 審查項目 | 獨立來源數 | 結論 |
|---|---|---|---|---|
| EV-RM-OD19 | 第三層「沒被明確否定的出血字至少黃燈」 | 擁有者 OD-19 | 擁有者決定（不是臨床來源） | 擁有者的選擇 |
| EV-RM-F9-01 | 第三層的程式（ebm-rag 燈號、llmxx 最後閘門、Medpilot、畫面文字） | OD-19、r3e H-1 結構性建議 | 9 | supported（外語字根部分見缺口） |
| EV-RM-F9-02 | r3e H-1 的出血寫法進硬閘門 | r3e H-1 | 每個寫法 3～6 | supported |
| EV-RM-F9-03 | 異體字 岀→出、衂→衄 | r3e H-1 | 岀 4、衂 3 | supported |
| EV-RM-F9-04 | 抗凝詞＋禁忌詞同一子句、不論語序 | r3e H-2 | 5 | supported |
| EV-RM-F9-05 | 雙重否定與限時否定不算否定 | r3e M-1 | 6 | supported |
| EV-RM-F9-06 | 否認清單（Fix 9 版本） | r3e M-2 | 4 | partly supported：Fix 9 版本比來源寬，已由 Fix 10 收緊（EV-RM-F10-01） |
| EV-RM-F9-07 | 風險用語（HAS-BLED、bleeding risk）不進硬閘門，改走黃燈 | r3e M-2 | 6 | supported |
| EV-RM-F9-08 | Medpilot 面板 Esc 關閉、焦點回到按鈕 | r3e L-1 | 2 | supported |
| EV-RM-F9-09 | 醫師頁不印內部金鑰名稱 | r3e L-2 | 3 | supported |
| EV-RM-F10-01 | 否認清單收緊 | SAI r6 H-1、r3f M-2 | 4 | supported（「and」清單有來源衝突，請擁有者確認） |
| EV-RM-F10-02 | 中文「血液」「血中」「輸血」 | r3f H-1 | 7 | supported |
| EV-RM-F10-03 | 第三層要每個讀法都被否定；換行是欄位界線 | r3f H-2、SAI r6 L-4 | 5 | supported |
| EV-RM-F10-04 | 顏色、血塊、縮寫的出血寫法 | r3f M-1 | 每類 3～5 | supported |
| EV-RM-F10-05 | OCR 替換表不加入、不拿掉否定詞；閘門讀 OCR 原文 | r3f M-3 | 4 | supported |
| EV-RM-F10-06 | 綠燈說明只說字根表裡的字 | r3f H-1 文件部分 | 3 | supported |
| EV-RM-GOV | SAI／PROJECT_STATE 的狀態字、Track 1 重跑、RJ-17 | SAI r6 M-1、L-1、L-2、L-3 | 2 | supported（流程，不是行為） |

沒有任何一個修正判成 unsupported。兩件事要擁有者看（見「給擁有者」）。

## 來源登錄表

| 編號 | 標題 | 出版者 | 網址 | 讀取日 |
|---|---|---|---|---|
| S01 | Stools - bloody or black/tarry (Medical Encyclopedia, review 2026-04-27) | MedlinePlus, U.S. National Library of Medicine | https://medlineplus.gov/ency/article/003130.htm | 2026-12-22 |
| S02 | MeSH Descriptor: Melena (D008551) | NLM MeSH | https://meshb.nlm.nih.gov/record/ui?ui=D008551 | 2026-12-22 |
| S03 | MeSH Descriptor: Hematemesis (D006396) | NLM MeSH | https://meshb.nlm.nih.gov/record/ui?ui=D006396 | 2026-12-22 |
| S04 | MeSH Descriptor: Occult Blood (D009780), entry term Fecal Occult Blood Test | NLM MeSH | https://meshb.nlm.nih.gov/record/ui?ui=D009780 | 2026-12-22 |
| S05 | Overview of Gastrointestinal Bleeding (P. Ansari; full review 2025-06, updated 2025-11) | Merck Manual Professional Version | https://www.merckmanuals.com/professional/gastrointestinal-disorders/gastrointestinal-bleeding/overview-of-gastrointestinal-bleeding | 2026-12-22 |
| S06 | ICD-10 5th edition, Volume 1, block K90–K93 (K92.0 Haematemesis, K92.1 Melaena excl. occult blood R19.5, K92.2, K62.5) | NHS England Classification Browser | https://classbrowser.nhs.uk/ICD-10-5TH-Edition/vol1/block-k90-k93.htm | 2026-12-22 |
| S07 | Blood in urine (review 2025-07-01) | MedlinePlus, NLM | https://medlineplus.gov/ency/article/003138.htm | 2026-12-22 |
| S08 | Bleeding into the skin (review 2025-04-01) | MedlinePlus, NLM | https://medlineplus.gov/ency/article/003235.htm | 2026-12-22 |
| S09 | MeSH Descriptor: Ecchymosis (D004438) | NLM MeSH | https://meshb.nlm.nih.gov/record/ui?ui=D004438 | 2026-12-22 |
| S10 | MeSH Descriptor: Purpura (D011693), entry term Petechiae | NLM MeSH | https://meshb.nlm.nih.gov/record/ui?ui=D011693 | 2026-12-22 |
| S11 | Gross and Microscopic Hematuria (StatPearls, updated 2025-11-30) | NCBI Bookshelf | https://www.ncbi.nlm.nih.gov/books/NBK534213/ | 2026-12-22 |
| S12 | Rectal Bleeding (Sabry, Goosenberg, Dsouza, Sood; StatPearls, updated 2026-04-12) | NCBI Bookshelf | https://www.ncbi.nlm.nih.gov/sites/books/NBK563143/ | 2026-12-22 |
| S13 | Taber's Medical Dictionary: BRBPR | F.A. Davis / Unbound Medicine Nursing Central | https://nursing.unboundmedicine.com/nursingcentral/view/Tabers-Dictionary/731353/all/BRBPR | 2026-12-22 |
| S14 | Practical Guide to Clinical Medicine: Commonly Used Abbreviations (C. Goldberg) | UC San Diego School of Medicine | https://sites.ucsd.edu/clinicalmedguide/commonly-used-abbreviations | 2026-12-22 |
| S15 | List of medical abbreviations: B | Wikipedia | https://en.wikipedia.org/wiki/List_of_medical_abbreviations:_B | 2026-12-22 |
| S16 | Common medical abbreviations and terms (W. C. Shiel; reviewed 2026-12-18) | MedicineNet | https://www.medicinenet.com/common_medical_abbreviations_and_terms/article.htm | 2026-12-22 |
| S17 | Abbreviations commonly found in medical records | NHS (nhs.uk) | https://www.nhs.uk/nhs-app/help/health-records-in-the-nhs-app/abbreviations-commonly-found-in-medical-records/ | 2026-12-22 |
| S18 | ooze (dictionary entry) | Merriam-Webster | https://www.merriam-webster.com/dictionary/ooze | 2026-12-22 |
| S19 | Bleeding After Surgery: Care Instructions (current as of 2024-07-31) | Healthwise via MyHealth.Alberta.ca | https://myhealth.alberta.ca/Health/aftercareinformation/pages/conditions.aspx?hwid=abo3900 | 2026-12-22 |
| S20 | 胃肠道出血：症状和病因（2026-09-25） | Mayo Clinic 中文版 | https://www.mayoclinic.org/zh-hans/diseases-conditions/gastrointestinal-bleeding/symptoms-causes/syc-20372729 | 2026-12-22 |
| S21 | 認識腸胃道出血（衛教單張 407） | 中心綜合醫院（台北） | https://www.clinic.org.tw/attachments/editor/image/衛教指導/407_認識腸胃道出血%20-%20Copy%201.pdf | 2026-12-22 |
| S22 | 咯血（Hemoptysis/zh） | WikEM | https://wikem.org/wiki/Hemoptysis/zh | 2026-12-22 |
| S23 | 大腸癌篩檢（免疫法糞便潛血檢查）新聞稿（2023-11-28） | 衛生福利部國民健康署 | https://www.mohw.gov.tw/cp-6558-76759-1.html | 2026-12-22 |
| S24 | 輸血衛教 | 臺北榮民總醫院 iHealth | https://ihealth.vghtpe.gov.tw/media/1159 | 2026-12-22 |
| S25 | 容易瘀伤：为什么会出现这种情况？（2026-10-08） | Mayo Clinic 中文版 | https://www.mayoclinic.org/zh-hans/healthy-lifestyle/healthy-aging/in-depth/easy-bruising/art-20045762 | 2026-12-22 |
| S26 | 新型口服抗凝血藥品安全資訊（2022-10-06；同文也刊在衛福部網站 cp-2704-71836-1，算 1 個來源） | 衛生福利部食品藥物管理署 | https://www.fda.gov.tw/TC/newsContent.aspx?cid=4&id=t601237 | 2026-12-22 |
| S27 | U+51FA 出（Unihan kSemanticVariant U+5C80） | codepoints.net（Unicode Unihan 資料） | https://codepoints.net/U+51FA?lang=en | 2026-12-22 |
| S28 | 出（異體字列 岀） | 漢典 zdic | https://www.zdic.net/hant/出 | 2026-12-22 |
| S29 | 岀：異體詞及成語 | 中央研究院 漢字構形資料庫 | https://chardb.iis.sinica.edu.tw/relationidiom.jsp?cid=10382 | 2026-12-22 |
| S30 | 岀 U+5C80（古同「出」）；衂 U+8842（同「衄」） | Hanzi Finder | https://hanzifinder.com/en/char/%E5%B2%80 、 https://hanzifinder.com/en/char/%E8%A1%82 | 2026-12-22 |
| S31 | U+8844 衄（Unihan kDefinition "epistaxis, nosebleed"；kSemanticVariant U+8842） | codepoints.net（Unicode Unihan 資料） | https://codepoints.net/U+8844 | 2026-12-22 |
| S32 | 鼻衄（鼻腔出血） | 漢典 zdic | https://www.zdic.net/hant/鼻衄 | 2026-12-22 |
| S33 | ELIQUIS (apixaban) Prescribing Information, rev. 04/2025, sections 4 and 5.2 | U.S. FDA (Drugs@FDA) | https://www.accessdata.fda.gov/drugsatfda_docs/label/2025/202155Orig1s039%2Cs040lbl.pdf | 2026-12-22 |
| S34 | XARELTO (rivaroxaban) label, rev. 2/2023, sections 4 and 5.2 | DailyMed, NLM | https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=38b11f5d-f0fc-46dc-aef1-ea31872bb621 | 2026-12-22 |
| S35 | Pisters R, et al. A novel user-friendly score (HAS-BLED) to assess 1-year risk of major bleeding in patients with atrial fibrillation. Chest 2010;138(5):1093-1100 | Chest（摘要頁：Maastricht University 研究資料庫） | https://cris.maastrichtuniversity.nl/en/publications/a-novel-user-friendly-score-has-bled-to-assess-1-year-risk-of-maj/ | 2026-12-22 |
| S36 | Van Gelder IC, et al. 2024 ESC Guidelines for the management of atrial fibrillation. Eur Heart J 2024, doi:10.1093/eurheartj/ehae176；讀的是兩份摘要：ACC「Key Points」與 Kotecha, Rienstra, Van Gelder「The '10 commandments' for the 2024 ESC guidelines on AF」Eur Heart J 2025;46(11):996-998（同一份指引，算 1 個來源） | European Society of Cardiology | https://www.acc.org/latest-in-cardiology/ten-points-to-remember/2024/09/17/04/05/2024-ESC-guidelines-for-AF-esc-2024 、 https://academic.oup.com/eurheartj/article/46/11/996/7989336 | 2026-12-22 |
| S37 | Joglar JA, et al. 2023 ACC/AHA/ACCP/HRS Guideline for the Diagnosis and Management of Atrial Fibrillation（Circulation 2024;149:e1-e156；讀的是 ACC Key Points 與 PMC 上的建議表 T52，算 1 個來源） | ACC/AHA | https://www.acc.org/latest-in-cardiology/ten-points-to-remember/2023/11/27/19/46/2023-acc-guideline-for-af-gl-af 、 https://pmc.ncbi.nlm.nih.gov/articles/PMC11095842/table/T52 | 2026-12-22 |
| S38 | Gorog DA, Lip GYH, et al. Assessment and mitigation of bleeding risk in atrial fibrillation and venous thromboembolism: ESC Working Group on Thrombosis position paper. Europace 2022;24(11):1844-1871 | ESC / Europace | https://pmc.ncbi.nlm.nih.gov/articles/PMC11636575 | 2026-12-22 |
| S39 | Chapman WW, et al. A Simple Algorithm for Identifying Negated Findings and Diseases in Discharge Summaries (NegEx). J Biomed Inform 2001;34:301-310 | J Biomed Inform（作者機構 Pitt DBMI 的 PDF） | https://www.dbmi.pitt.edu/wp-content/uploads/2022/10/A-simple-algorithm-for-identifying-negated-findings-and-diseases-in-discharge-summaries.pdf | 2026-12-22 |
| S40 | Harkema H, et al. ConText: An algorithm for determining negation, experiencer, and temporal status from clinical reports. J Biomed Inform 2009;42(5):839-851 | J Biomed Inform（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC2757457 | 2026-12-22 |
| S41 | Wu S, et al. Negation's Not Solved: Generalizability Versus Optimizability in Clinical NLP. PLoS ONE 2014;9(11):e112774 | PLoS ONE（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC4231086 | 2026-12-22 |
| S42 | Mehrabi S, et al. DEEPEN: A negation detection system for clinical text incorporating dependency relation into NegEx. J Biomed Inform 2015;54:213-219 | J Biomed Inform（CORE 全文） | https://core.ac.uk/download/160494228.pdf | 2026-12-22 |
| S43 | The Double Negative: It's Not Unusual (Sometimes)（litotes） | Merriam-Webster | https://www.merriam-webster.com/words-at-play/double-negative-not-adjective-litotes | 2026-12-22 |
| S44 | Griffis D, et al. A quantitative and qualitative evaluation of sentence boundary detection for the clinical domain. AMIA Jt Summits Transl Sci Proc 2016:88-97 | AMIA（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC5001746 | 2026-12-22 |
| S45 | Eyre H, et al. Launching into clinical space with medspaCy: a new clinical text processing toolkit in Python. AMIA Annu Symp Proc 2021 | AMIA（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC8861690 | 2026-12-22 |
| S46 | van Strien D, et al. Assessing the Impact of OCR Quality on Downstream NLP Tasks. ICAART 2020, vol. 1, 484-496 | SciTePress | https://www.scitepress.org/Papers/2020/91690/91690.pdf | 2026-12-22 |
| S47 | Nguyen TTH, Jatowt A, Coustaty M, Doucet A. Survey of Post-OCR Processing Approaches. ACM Computing Surveys 2021;54(6), doi:10.1145/3453476 | ACM（作者機構 L3i 的 PDF） | https://l3i.univ-larochelle.fr/app/uploads/sites/12/2025/01/ACM_template___Survey_of_post_OCR_approaches-1.pdf | 2026-12-22 |
| S48 | Hsu E, et al. Deep learning-based NLP data pipeline for EHR-scanned document information extraction. JAMIA Open 2022;5(2):ooac045 | JAMIA Open（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC9188320 | 2026-12-22 |
| S49 | Dialog (Modal) Pattern | W3C WAI-ARIA Authoring Practices Guide | https://www.w3.org/WAI/ARIA/apg/patterns/dialogmodal/ | 2026-12-22 |
| S50 | Technique: Accessible modal dialogs | Harvard University IT Digital Accessibility | https://accessibility.huit.harvard.edu/technique-accessible-modal-dialogs | 2026-12-22 |
| S51 | CWE-200: Exposure of Sensitive Information to an Unauthorized Actor（CWE 5.1） | MITRE | https://cwe.mitre.org/data/definitions/200.html | 2026-12-22 |
| S52 | 10 Usability Heuristics for User Interface Design（#2 Match between system and the real world） | Nielsen Norman Group | https://www.nngroup.com/articles/ten-usability-heuristics/ | 2026-12-22 |
| S53 | Improper Error Handling | OWASP Community | https://community.owasp.org/Improper_Error_Handling | 2026-12-22 |
| S54 | Alert Fatigue (Primer, 2024-12-15) | AHRQ PSNet | https://psnet.ahrq.gov/primer/alert-fatigue | 2026-12-22 |
| S55 | Phansalkar S, et al. A review of human factors principles for the design and implementation of medication safety alerts in clinical information systems. JAMIA 2010;17(5):493-501 | JAMIA（PMC） | https://pmc.ncbi.nlm.nih.gov/articles/PMC2995688 | 2026-12-22 |
| S56 | General Principles of Software Validation; Final Guidance (2002-01-11; sections 4.7, 4.9, 5.2.5) | U.S. FDA | https://www.fda.gov/media/73141/download | 2026-12-22 |
| S57 | 衂（同「衄」；國語辭典：「衄」的異體字） | 漢典 zdic | https://www.zdic.net/hant/衂 | 2026-12-22 |
| S58 | Vaginal bleeding between periods（alternative names: Spotting; Metrorrhagia; review 2025-05-22） | MedlinePlus, NLM | https://medlineplus.gov/ency/article/003156.htm | 2026-12-22 |
| S59 | DeCS Descriptor: Hemorrhage（Spanish entry term "sangrado"; Spanish/Portuguese "Hemorragia", French "Hémorragie"） | BIREME/PAHO DeCS | https://decs.bvsalud.org/en/ths/resource/?id=6622 | 2026-12-22 |
| S60 | IV&V Overview（IEEE independence: technical, managerial, financial） | NASA IV&V Program | https://www.nasa.gov/ivv-overview | 2026-12-22 |
| S61 | 黑便、血便醫師解析（腸胃肝膽科醫師：黑便「像馬路上的柏油、瀝青」；2022-06-29） | TVBS 健康2.0 | https://health.tvbs.com.tw/medical/333624 | 2026-12-22 |

## EV-RM-OD19 擁有者決定 OD-19（至少黃燈）

- 原話與出處（照錄 `/mnt/project-files/root-phases/sai/OWNER_DECISIONS.md`）：OD-19，2026-12-22 05:35 UTC，主聊天轉達。「Great 那你可以繼續做了 root那邊的」，回答「1 全部繼續修／2 只修 Roothinks」，選 1。內容：繼續修；Rootmedicals 病歷裡**沒被明確否定的出血字至少黃燈**（預期會多出黃燈）。
- 性質：這是**擁有者的產品選擇**，不是有來源的臨床主張。本檔不替它找臨床「證明」；下面 EV-RM-F9-01 的來源只說明這個選擇和指引、警示設計原則**不衝突**，以及程式怎麼做才合理。
- 這個選擇的界線：只能把綠燈降成黃燈，不能把橘燈降成黃燈；不是「出血風險評估」，也不是臨床斷言解析。

## EV-RM-F9-01 第三層（find_bleeding_word）與它在三個服務的接法

- 問題（重現已記錄）：審查 r3e H-1 用 10 種常見寫法（melanotic stools、stool OB (+)、糞便潛血：陽性…）拿到綠燈＋`evidence_backed=true`，而且是「同一類問題連續第 4 輪」（r3b、r3c、r3d、r3e），每輪加詞表，下一位審查者幾分鐘內又找到新的寫法。先紅：`2a3cc15` 訊息（`test_fix9_od19_bleeding_review.py` 653 個失敗）。
- 修法：`contraindication_rules.find_bleeding_word()` 與 `BLEEDING_REVIEW_STEMS`（兩份規則檔）；`ebm-rag/.../traffic_light.py` 的 `case_context_bleeding_word` 與 `patient_bleeding_word_review` 警告；llmxx-server 最後閘門（`clinical_safety.py`、`response_builder.py`，原因 `patient_context_bleeding_word_review`，截短前讀全文，降級路徑也帶原因）；`llmebm/app/medpilot.py` 的 `safety_caution`（前端最多黃燈、警示放第一則）；三份 `rm_ui.js` 的原因文字。
- 來源：
  - S33、S34（藥品仿單）：apixaban 與 rivaroxaban 的禁忌是「active pathological bleeding」，警語第一句是「increases the risk of bleeding and can cause serious… bleeding」。病歷寫出的出血事件，對抗凝處置是直接相關的資訊。
  - S35（HAS-BLED 原始論文）：評分的 B 是「Bleeding history or predisposition」。出血史本身是出血風險因子。
  - S38（ESC 工作小組立場文件）：VKA 病人「1.3% in patients without prior major bleeding vs. 14.8% in those with prior major bleeding」；先前出血列為不可改變的風險因子。
  - S41（Wu 2014）：規則式否定偵測在原語料 F1 95.3%，換語料後「performance fell to unacceptable levels」——只靠一張詞表，一定會漏不在表上的寫法；這是改成字根層（結構性）而不是繼續加詞的理由。
  - S54（AHRQ PSNet 警示疲勞）：警示要分層（「Tier alerts according to severity」），只有高等級才打斷流程。
  - S55（Phansalkar 2010）：低優先度的提醒應該是「information only」，建議三個優先等級；文字要簡短清楚。
  - S36（2024 ESC AF 指引）：「Do not use bleeding risk scores to decide on starting or withdrawing anticoagulants」。S37（2023 ACC/AHA AF 指引）：「Bleeding risk scores should not be used in isolation to determine eligibility for OAC」。
  - S02、S03、S09、S10（MeSH 樹）：Melena、Hematemesis、Ecchymosis、Purpura 都在 Hemorrhage（C23.550.414）之下；字根表的 hem-／haem-、melena、bruising／ecchymosis／petechiae／purpura 都是出血概念的 MeSH 用語。S58：spotting 是 intermenstrual bleeding／metrorrhagia 的別名。S14、S15：OB、BRBPR、PRBC 等縮寫。S59：西班牙文 sangrado、葡萄牙文 hemorragia、法文 hémorragie 是 Hemorrhage 的對應詞。
- 論證：出血事件與出血史對抗凝處置是相關資訊（S33、S34、S35、S38），所以「沒認出出血字就給綠燈」不安全；而詞表式規則不會泛化（S41），所以要一層比詞表寬的字根層。這一層給**黃燈**而不是橘燈：指引說出血風險不應單獨拿來決定不給抗凝（S36、S37），警示設計說低確定度的提醒要用較低等級、不打斷（S54、S55）。所以「至少黃燈、不改橘燈」同時符合 OD-19、指引與警示原則。Medpilot 與 llmxx 最後閘門用同一份規則，避免兩個服務判法不同。
- 為什麼不是別的做法：①繼續加詞表——S41 與 r3b～r3e 連續四輪的重現都顯示會一直漏。②字根命中就橘燈——會把 HAS-BLED、「低出血風險」這類評估字也變成「先覆核」，違反 S36／S37 的精神並造成警示疲勞（S54、S55），r3e M-2 已重現這個誤報。③用語言模型判斷——不可重現、不可測，也不符合專案「規則可測、只會變嚴」的約束。
- 結論：supported（9 個獨立來源：S33／S34 算仿單兩份、S35、S38、S41、S54、S55、S36、S37，另有術語來源）。**缺口**：字根表裡的德文 blut、韓文 출혈／코피 與法文 saign- 這次沒有讀到術語來源（S59 只涵蓋西、葡、法的 hemorragia 類與西文 sangrado）。它們只會把綠燈升成黃燈（往嚴），依證據規則第 3 點不自行拿掉，列給擁有者（「給擁有者」第 3 點）。

## EV-RM-F9-02 r3e H-1 的出血寫法進硬閘門

- 問題（重現已記錄）：r3e H-1 的 10 句（`Melanotic stools since yesterday.`、`Heme-positive stool on rectal exam.`、`Stool OB (+).`、`糞便潛血：陽性。`、`大便黑色兩天。`、`胃鏡後傷口仍未止血。`、`吐咖啡色物一次。`、`昨日腦岀血住院。`、`Fresh PR blood this morning.`、`Wound oozing at the incision site.`）綠燈。測試：`ebm-rag/tests/test_fix9_od19_bleeding_review.py::ReviewerH1EventsAreOrangeTests`。
- 修法：`HARD_STEMS` 的 `melanotic stool`、`occult blood +`（heme、OB、陽性）、`潛血陽性`（允許冒號）、`大便黑色`、`止血失敗`（仍未止血）、`吐咖啡色`、`pr blood`、`oozing`、`衄`。
- 來源（每個寫法）：
  - melanotic／melena：S02（「black, tarry, foul-smelling feces that contain degraded blood」，在 Gastrointestinal Hemorrhage 下）、S01（「The term melena is used to describe this finding」）、S05（「Melena is black, tarry stool and typically indicates upper GI bleeding」）、S06（K92.1 Melaena）。
  - heme-positive／OB (+)／潛血陽性：S04（Occult Blood：「detection of extremely small amounts of blood」，entry term FOBT）、S05（「Chronic occult bleeding… detectable by chemical testing of a stool specimen」）、S14（「OB – Occult Blood (followed by '+' or '-')」、guaiac）、S06（K92.1 Melaena 的排除註記把 occult blood in faeces 另歸 R19.5：ICD 把糞便潛血當成獨立的編碼項目）、S23（國健署：免疫法糞便潛血檢查陽性要做大腸鏡）。
  - 大便黑色：S20（「黑色、柏油样便」）、S21（「黑便」）、S26（食藥署 NOAC 安全資訊：要注意「解黑便」）、S01。
  - 仍未止血：S26（「出血不止」要立即告知醫療人員）、S33（抗凝劑會造成嚴重出血）、S19（術後傷口出血再開始或變多要就醫，抗凝劑是原因之一）。
  - 吐咖啡色物：S03（「Vomiting of blood that is either fresh bright red, or older coffee-ground in character」）、S05（coffee-ground emesis 定義）、S20（「吐血，可能呈红色或深棕色，看起来像咖啡渣」）。
  - PR blood：S14（「PR – Per Rectum」）、S17（NHS：「p.r., pr, PR | rectally」）、S12（hematochezia「passage of frank blood per rectum」）、S13（BRBPR＝bright red blood per rectum）。
  - wound oozing：S18（ooze「to pass or flow slowly through… small openings」，例句「The cut on her finger was oozing blood」）、S19（術後傷口出血，抗凝劑是原因之一）、S33。ooze 本身是一般動詞，也用在膿與漿液（S18 的定義不限於血），所以修法排除 pus、serous、clear、lymph… 等接在後面的字。
  - 鼻衄：S31（Unihan：衄「epistaxis, nosebleed」）、S32（鼻衄＝鼻腔出血）、S30。
- 論證：這些都是同一個臨床概念（腸胃道出血、潛血、傷口出血、鼻出血）的標準或常見寫法，術語來源互相一致；抗凝禁忌是「active pathological bleeding」（S33、S34），所以寫出這些事件應該和既有的 melena、hematemesis 一樣進硬閘門。
- 為什麼不是別的做法：只靠第三層（黃燈）會讓「Stool OB (+)」這種明確的出血事件比「melena」輕一級，同一個概念兩種燈號不一致；把字根直接進硬閘門（例如所有 ooz*）會把「oozing pus」變橘燈，所以用排除清單。
- 結論：supported。

## EV-RM-F9-03 異體字 岀→出、衂→衄

- 問題（重現已記錄）：r3e H-1「昨日腦岀血住院。」（岀＝U+5C80）綠燈。測試：`ReviewerH1EventsAreOrangeTests::test_variant_character_is_folded`。
- 修法：`_LOOKALIKES` 加 `"\u5c80": "出", "\u8842": "衄"`。
- 來源：
  - 岀：S27（Unihan：出 的 kSemanticVariant 是 U+5C80）、S28（漢典：出 的異體字列有 岀）、S29（中研院漢字構形資料庫：岀 與 出 在詞語中互通，如「(出/岀)兵」）、S30（岀：古同「出」）。
  - 衂：S31（Unihan：衄 的 kSemanticVariant 是 U+8842）、S57（漢典：衂 同「衄」；國語辭典：「衄」的異體字）、S30（衂：同「衄」）。
- 論證：這兩個字在標準字元資料庫（Unihan）與字典裡都是對應字的異體，意思相同；病歷或 OCR 出現異體字時，閘門應該當成同一個字。折疊只發生在比對用的正規化文字，不改顯示文字。
- 為什麼不是別的做法：把每個含 岀 的詞另外加進詞表會重複很多列，而且其他含「出」的詞（例如「出血」所有組合）也都要重加；在正規化階段折疊一次比較少、也比較好讀。只加這兩個，是因為審查重現的是 岀，衂 是同一個出血字根（衄）的異體；沒有做全面的異體字表（範圍外，PROJECT_STATE 列為限制）。
- 結論：supported（岀 4 個來源、衂 3 個來源）。

## EV-RM-F9-04 抗凝詞＋禁忌詞同一子句、不論語序

- 問題（重現已記錄）：r3e H-2「Anticoagulation contraindicated per neurology.」「抗凝血劑禁忌（神經科會診）。」「DOAC contraindicated」「禁用抗凝血劑」等綠燈。測試：`ebm-rag/tests/test_fix9_od19_bleeding_review.py::AnticoagulantContraindicationTests`（14 個藥詞 × 5 個禁忌詞 × 3 種句型）。
- 修法：`HARD_STEMS` 的 `anticoagulant+contraindication`（`_ANTICOAG`、`_CONTRA`，40 字內、逗號句號分號為界、兩種語序）；否定只認禁忌詞前緊接的否定或後面的「none／無」結果（`_ANTICOAG_INNER_NEGATION`、`_ANTICOAG_TRAILING_NEGATION`）。
- 來源：
  - S33、S34：禁忌（contraindication）是藥品層級的正式概念，apixaban、rivaroxaban 各列「active pathological bleeding」。醫師寫「抗凝禁忌」就是在記錄這個概念。
  - S37（2023 ACC/AHA AF 指引，建議表 T52）：「a contraindication… to long-term oral anticoagulation due to a nonreversible cause」是指引裡獨立的臨床狀態（決定是否考慮 LAAO）。
  - S40（ConText）：觸發詞有往右的，也有往左看的「post-triggers」——臨床寫法裡修飾詞可在概念前或後。
  - S39（NegEx）：否定詞與概念之間用小窗口（最多 5 個 token）判斷關聯。
- 論證：抗凝禁忌是仿單與指引都承認的明確狀態（S33、S34、S37）；臨床寫法前後語序都有（S40），所以只認一種語序會漏。用「同一子句、短窗口」限制兩詞的距離（S39 的窗口概念、S40 的終止詞），避免不同子句的兩個詞湊在一起。
- 為什麼不是別的做法：只加字面片語（「anticoagulation contraindicated」）會再漏下一個語序或藥名；不設距離會讓「warfarin 2 mg… [下一句] contraindications reviewed」誤中；否定只認禁忌詞前緊接的否定（「not contraindicated」「無禁忌」）或後面的結果欄（「抗凝血劑禁忌：無」），因為只有這兩種位置是在否定「禁忌」本身；離得較遠的否定詞可能否定的是別的字（S39 的範圍錯誤），照「不確定就往嚴」不算否定。
- 結論：supported（5 個：S33、S34、S37、S40、S39）。

## EV-RM-F9-05 雙重否定與限時否定不算否定

- 問題（重現已記錄）：r3e M-1「not without bleeding」「不是沒有出血」「並非無出血」「No bleeding in the last 2 hours」「no bleeding x 2 days」「free of bleeding for only 2 days」被當成否定 → 綠燈。測試：`DoubleAndTimeLimitedNegationTests`。
- 修法：`_DOUBLE_NEGATION_BEFORE`、`_TIME_LIMIT_BEFORE` 與擴充的 `_SCOPE_REOPENERS`（`_is_negated`）。
- 來源：
  - S39（NegEx）：「pseudo-negation phrases… appear to indicate negation but instead identify double negatives」，例「not ruled out」——看起來像否定但不是否定，要排除。
  - S40（ConText）：pseudo-triggers「contain trigger terms but do not act as contextual property triggers」；並把時間性（historical：「beginning greater than 2 weeks previous」）當成獨立屬性處理，時間詞會改變斷言的意義。
  - S43（Merriam-Webster，litotes）：「an affirmative is expressed by the negative of the contrary」——「not un-／not without」這類雙重否定表達的是肯定。
  - S38：先前出血的病人大出血率 14.8%，沒有的 1.3%。S35：出血史是 HAS-BLED 的一項。S33：抗凝禁忌是活動性出血。
- 論證：雙重否定在語言學上是肯定（S43），臨床 NLP 的標準做法是把它當成「偽否定」排除（S39、S40）。「過去 2 小時沒有出血」只否定一段時間，等於說之前有出血；出血史對抗凝決定有意義（S35、S38），所以不能當成「明確否定」，符合 OD-19。
- 為什麼不是別的做法：把這些句子整句列成例外詞會漏掉換個數字或單位的寫法，所以用「時間限定＋數字＋單位」的樣式；也沒有改成「任何否定附近有數字就不算」，那樣會讓「no bleeding, Hb 13」這種明確否定變黃燈，超過來源支持的範圍。
- 結論：supported（6 個：S39、S40、S43、S38、S35、S33）。中文的雙重否定（不是沒有、並非無）依同一語言邏輯處理；這次沒讀到中文語法專書，以 S43 的語言學定義與 S39／S40 的做法為據。

## EV-RM-F9-06 否認清單（Fix 9 版本）

- 問題（重現已記錄）：r3e M-2「Denies melena or hematochezia.」「否認黑便及血便。」橘燈（第二個症狀沒被當成否定），AF 例行病歷誤報。測試：`RiskWordingAndDenialListTests::test_explicit_denial_lists_stay_green`。
- Fix 9 修法：`_LIST_JOINT`、`_joint_kind`、`_negation_flags`：用 or／nor／and／及／或／、 連起來的出血詞，第一個被否定，後面也算被否定。
- 來源：
  - S41（Wu 2014）：「no evidence of coughing, rales, or wheezing」——wheezing 超出 5 字窗口，但透過依存關係仍連到「no」：清單裡後面的成員是被否定的。
  - S39（NegEx）：錯誤來源之一是「Some lists extend beyond the regular expression's word limit of five」，清單後面的成員會被漏掉（應該被否定卻沒被否定）。
  - S39（NegEx）：另一個錯誤是範圍太寬：「no cyanosis and positive edema」裡 edema 不該被否定。
  - S40（ConText）：「The patient denies tobacco use, drinks socially」中 denies 的範圍只該涵蓋 tobacco use；Table 1 把 and 列為否定的終止詞。
- 論證與缺口：清單延伸否定有來源（S41、S39 第一點），但來源同時要求清單要有邊界（S39 第二點、S40）。**Fix 9 的版本邊界不夠**：同一組只要有一個 or／and，所有逗號連接都算清單，加上修飾語白名單，讓「denies melena or hematochezia, rectal bleeding today」也被否定——這正是 S40「drinks socially」那種不該延伸的情形（SAI 稽核 r6 H-1 重現 9 句綠燈）。所以 Fix 9 版本是 **partly supported**，那一部分往綠燈的放寬沒有來源支持。
- 處理：Fix 10 已改成來源支持的邊界（EV-RM-F10-01），不需要另外回退。
- 結論：partly supported（Fix 9 版本）；現行程式以 EV-RM-F10-01 為準。

## EV-RM-F9-07 風險用語不進硬閘門，改走第三層黃燈

- 問題（重現已記錄）：r3e M-2「HAS-BLED score 1, CHA2DS2-VASc 3.」「Low bleeding risk.」「Bleeding precautions explained.」端對端橘燈＋「病人病史有明確禁忌」。測試：`RiskWordingAndDenialListTests::test_risk_wording_is_not_orange_but_at_least_yellow`、llmxx `test_fix9_od19_final_gate.py::BleedingWordReviewTests::test_risk_wording_and_review_words_are_yellow_with_a_reason`。
- 修法：`_RISK_AFTER`、`_RISK_BEFORE`、`_is_risk_wording`（硬閘門略過），第三層照樣命中（黃燈）。
- 來源：
  - S35：HAS-BLED 是出血**風險評分**的名稱（「score… to assess 1-year risk of major bleeding」），不是出血事件。
  - S36：「Do not use bleeding risk scores to decide on starting or withdrawing anticoagulants」。
  - S37：「Bleeding risk scores should not be used in isolation to determine eligibility for OAC」，要用來找可改變的風險因子。
  - S38：評分的目的是找可改變的因子、決定追蹤頻率；「the aim is not to withhold OAC if one or more bleeding risk factors are found」。
  - S54、S55：誤報會讓醫師對重要警示也失去反應（「a paradoxical increase in the chance patients will be harmed」；「False alarms increase workload…」）。
- 論證：寫出 HAS-BLED 或「出血風險」是評估，不是病人正在出血；三份 AF 指引／立場文件都說出血風險本身不是不給抗凝的理由（S36、S37、S38），所以把它當「明確禁忌」（橘燈）是錯的訊息，而且會造成警示疲勞（S54、S55）。但它仍提到出血，OD-19 要求至少黃燈，所以改走第三層，而不是變綠。
- 為什麼不是別的做法：完全排除（綠燈）會讓「bleeding risk high, recent GI bleed」這類句子裡的風險字也被忽略——所以只排除「風險／評分」那個字，其他出血字照常判；保留橘燈則違反上面的來源。
- 結論：supported（6 個：S35、S36、S37、S38、S54、S55）。

## EV-RM-F9-08 Medpilot 面板 Esc 關閉、焦點回到按鈕

- 問題（重現已記錄）：r3e L-1，`role="dialog"` 的 Medpilot 面板按 Esc 不關。測試：`llmebm/tests/test_fix9_medpilot_bleeding_review.py::FrontendTests::test_escape_closes_the_dialog_and_returns_focus`、e2e `test_32`。
- 修法：`llmebm/app/static/js/panels_split.js` 的 Escape 處理，關閉後焦點回到 `medpilot-fab`。
- 來源：S49（WAI-ARIA APG：「Escape: Closes the dialog」；「When a dialog closes, focus returns to the element that invoked the dialog」）、S50（Harvard：「conventional to be able to close a dialog with the ESC key」；「Keyboard users should always be returned to where they were」）。
- 論證與選擇：照標準對話框模式做；不是醫療項目，2 個來源。
- 結論：supported。

## EV-RM-F9-09 醫師頁不印內部金鑰名稱

- 問題（重現已記錄）：r3e L-2，用主金鑰送出時醫師頁顯示「送出的工作站 service-master-key」。測試：`tests/test_fix9_od19_cross_service.py::InternalKeyNameTests::test_doctor_page_does_not_print_the_raw_client_id`。
- 修法：llmxx-server `static/js/app.js` 顯示工作站顯示名稱，不印內部識別名稱。
- 來源：S51（CWE-200：「exposes sensitive information to an actor that is not explicitly authorized」，含系統與設定資訊）、S53（OWASP：錯誤與回應不要揭露「unnecessary internal details」）、S52（NN/g #2：「Use words… familiar to the user, rather than internal jargon」）。
- 論證：內部金鑰名稱對醫師沒有意義（S52），也是不必要的內部資訊（S51、S53）；顯示名稱就足夠。
- 結論：supported（3 個，安全相關所以用 3 個）。

## EV-RM-F10-01 否認清單收緊

- 問題（重現已記錄）：SAI 稽核 r6 H-1（「No hematemesis or melena, active bleeding from the stoma」「denies melena or hematochezia, rectal bleeding today」等 9 句綠燈）、審查 r3f M-2（「No hematuria and active rectal bleeding」「Denies melena and severe epistaxis」綠燈）。測試：`ebm-rag/tests/test_fix10_bleeding_gate_review.py::DenialListTests`（含性質測試）。
- 修法：`_joint_kind`、`_list_members`、`_CONJ_FAMILY`、`_MEMBER_MODIFIER_START`：成員之間只能是連接詞、逗號或「、」；逗號只在最後一個連接詞之前延續清單；連接詞之後的「、」、混用 or 與 and、成員以修飾語開頭（active、severe、活動性…）都結束清單。
- 來源：
  - S39（NegEx）：「no cyanosis and positive edema」是範圍太寬造成的錯誤——連接詞後面接修飾語時是新的斷言。
  - S40（ConText）：「denies tobacco use, drinks socially」中否定只涵蓋第一項；終止詞結束範圍。
  - S42（DEEPEN）：NegEx「fails to correctly capture the negation status of concepts in complex sentences」；用依存關係與在 and 處分句，避免否定跨到另一個子句的概念。
  - S41（Wu 2014）：「no evidence of coughing, rales, or wheezing」——用 or 連的同類清單，後面的成員是被否定的（支持清單本身）。
- 論證：來源一致支持兩件事：同類症狀的否認清單要整串否定（S41、S39 的清單漏抓），但清單一碰到修飾語、另一個子句或終止詞就要停（S39、S40、S42）。Fix 10 的每一條邊界都對應到其中一個來源：夾修飾語＝新子句（S39 的 positive edema），連接詞之後的逗號＝新子句（S40 的 drinks socially），在 and 處分開判斷（S42）。不確定時不延伸否定，往嚴的方向倒。
- 來源衝突（請擁有者確認）：S40 把 **and** 列為否定的終止詞，照 ConText，「Denies melena and hematochezia.」「否認黑便及血便。」的第二項**不算**被否定（橘燈）；現行程式把只用 and 連、沒有修飾語的同類出血詞當成同一個否認清單（綠燈）。S41 的例子用的是 or；S42 用依存關係判斷，依存上是並列受詞時會被否定。這一點是 r3e M-2 為了 AF 病歷的誤報要求的，OD-19 也只說「明確否定」才不算。是否把「否認 A 及 B」當成明確否定，是擁有者／醫師的選擇（見「給擁有者」第 1 點）。本檔不自行改程式。
- 結論：supported（4 個：S39、S40、S41、S42），「and」清單一點有來源衝突，列給擁有者。

## EV-RM-F10-02 中文「血液」「血中」「輸血」

- 問題（重現已記錄）：r3f H-1「心悸。痰中有血液。」「心悸，大便中有血液兩天。」「目前輸血中」「昨日輸注紅血球 2U」綠燈（英文同義句「blood in sputum」是橘燈）。測試：`ChineseBloodWordTests`（含「中文至少和英文一樣嚴」的性質測試）、e2e `test_33`。
- 修法：`_ZH_BLOOD_TEST`（「血液」只在檢查、科別、透析、培養、濃度等字前排除）；`site+血` 允許「血液」；第三層「血」改成同樣的排除；新增第三層 `輸血`（輸／輸注／輸了…＋血、紅血球、血小板、血漿）。
- 來源：
  - 痰中有血液＝咳血：S22（WikEM：咯血／咳血＝來自喉部以下呼吸道的出血）。
  - 大便中有血液＝便血：S01（糞便有血是消化道出血的徵象）、S20（「直肠出血，通常混在大便内」）、S21（血便）。
  - 尿中有血液＝血尿：S07（「It often turns the toilet water red or pink」）、S11。
  - 嘔吐物中有血液＝吐血：S03、S05。
  - 輸血：S24（北榮：輸血＝「將血液製品，經由靜脈管路輸入體內」；紅血球「用於大量出血時補充血量或治療貧血」）、S05（腸胃道出血需要進一步復甦時「should receive transfusion with packed RBCs」）、S38（先前出血是重要風險因子）。
- 論證：「血液」就是「血」，「部位＋有血液」和「部位＋有血」是同一個出血事件，和英文「blood in sputum」同義，應該同樣是橘燈。只有接在檢查或科別字前（血液檢查、血液科、血液透析）才不是出血事件。輸血是失血或貧血的處置（S24、S05），本身不等於正在出血，所以放第三層（黃燈）而不是硬閘門，和 Fix 9 的英文 transfus*／PRBC 一致。
- 為什麼不是別的做法：完全不排除「血液」會讓「血液檢查正常」「轉血液科」變黃燈，沒有臨床理由；把輸血放進硬閘門會把「三年前手術輸過血」也變成「明確禁忌」，超過來源支持的範圍。
- 結論：supported（7 個：S22、S01、S20、S07、S03、S24、S05；S21、S11、S38 為補充）。

## EV-RM-F10-03 第三層要每個讀法都被否定；換行是欄位界線

- 問題（重現已記錄）：r3f H-2「胸痛：無/血絲痰」「藥物過敏：無、潛血 3+」「過敏史：無、輸血史：有」綠燈——原文讀法有未否定的出血字，但拿掉「、」「/」的 OCR 讀法把前一欄的「無」接到出血字上，而舊規則「任一讀法全否定就算否定」。SAI 稽核 r6 L-4「無-輸血」「無 / 輸血 2U」同理。測試：`ReadingNegationTests`、llmxx `FinalGateTests::test_newline_is_a_field_boundary_in_the_mapper`。
- 修法：`find_bleeding_word` 改成「每一個讀法都沒有未否定的出血字」才算否定（任何讀法有就算有，先回報原文讀法）；`_line_view`（換行當成「;」，結束否定範圍）；ebm-rag 把原文交給規則、llmxx `clinical_mapper` 保留換行。
- 來源：
  - S44（Griffis 2016）：臨床筆記常「one sentence per line」；分號、冒號、換行在臨床文字大量出現，是分句的難點；一般工具會把沒結束符號的欄位「merge separate clinical fields into one sentence」。
  - S45（medspaCy）：「Sentence segmentation in clinical language is hindered by frequent use of templated and tabular text」；空白與換行在病歷裡有語法意義。
  - S40（ConText）：否定範圍到終止詞或句子結尾為止。
  - S46（van Strien 2020）：「OCR errors can have a huge impact on sentence segmentation」——OCR 產生的讀法本身就可能把邊界弄錯。
  - S39（NegEx）：範圍太寬是主要的誤否定來源（「no cyanosis and positive edema」）。
- 論證：欄位分隔（「：無、」、「/」、換行）在病歷裡是子句或欄位的邊界（S44、S45），否定不應跨過它（S40、S39）。拿掉符號的讀法只是為了多找出被 OCR 打散的字；它可能弄錯邊界（S46），所以只能用來「多抓」，不能用來「判成否定」。硬閘門本來就是「任一讀法命中就算」，第三層改成同一方向，兩層一致、都只往嚴。
- 為什麼不是別的做法：只用原文讀法判斷會漏掉 OCR 把字打散的情形（Fix 6 要處理的問題）；繼續「任一讀法否定就算」會再出現 r3f H-2 的綠燈。
- 結論：supported（5 個：S44、S45、S40、S46、S39）。

## EV-RM-F10-04 顏色、血塊、縮寫的出血寫法

- 問題（重現已記錄）：r3f M-1「大便呈鮮紅色」「解暗紅色大便」「red stools x3」「passing clots per rectum」「bladder clots」「BRB PR x2」「bld in stool」「tar-colored stools」「瀝青樣便」「皮下瘀斑」「大量瘀青」綠燈（英文 bruising 已是黃燈，中文瘀青卻是綠燈）。測試：`ColourClotAbbreviationTests`、`tests/test_fix10_cross_service.py`。
- 修法：硬閘門 `大便紅色`、`紅色大便`、`瀝青樣便`、`clots`、`brb`、`_DARK` 加 red／tar-colored、`_BLOOD` 加 bld；第三層 `紅色尿液`、`red urine`（尿、嘔吐物、痰、引流）、`瘀青`（瘀青／瘀斑／瘀點／瘀傷、紫斑）。
- 來源：
  - 紅色／暗紅色大便＝血便：S12（「bright red or maroon blood mixed with stools」；hematochezia＝「passage of frank blood per rectum」）、S01（紅色或新鮮血是下消化道出血）、S05（hematochezia）。
  - tar-colored／瀝青樣便＝黑便：S02（tarry）、S01（black or tarry stools）、S20（柏油样便）、S61（醫師：黑便「像馬路上的柏油、瀝青」）。
  - clots per rectum：S12（病史要問「passage of clots」）、S05。bladder clots／clot retention：S11（「voiding of clots, clot retention, or severe blood loss」需立即處理；膀胱血塊沒清乾淨導尿管會阻塞）。
  - BRB／BRBPR：S13（Taber's：bright red blood per rectum，見 hematochezia）、S14、S15（「BRB: bright red blood」）。bld＝blood：S15、S16、（S14 沒列 bld）。
  - 紅色／粉紅色尿液：S07（「turns the toilet water red or pink」）、S11（「may appear reddish or pink」）、S26（食藥署：服 NOAC 若有「紅棕色尿液」要告知醫療人員）。紅色嘔吐物：S03（「fresh bright red」）。紅色痰：S22。
  - 瘀青／瘀斑／瘀點／紫斑：S08（petechiae、purpura、ecchymosis 都是皮膚內出血，抗凝劑是原因）、S09（Ecchymosis 在 Hemorrhage 之下）、S10（Purpura，entry term Petechiae）、S25（Mayo 中文：瘀伤＝「皮肤下面渗出大量的血液」，降低凝血的藥物會造成）、S26（食藥署：「不正常瘀青」要告知）。
- 論證：顏色與血塊是醫師描述出血的日常方式，術語來源把它們對應到 hematochezia、melena、gross hematuria、hemoptysis、ecchymosis（上列）；英文已收的概念，中文對應詞也要同樣或更嚴（r3f 的中英一致問題）。皮膚瘀青與紅色尿液在食藥署的 NOAC 安全資訊裡就是要病人回報的出血徵象（S26），但不一定是「活動性病理出血」，所以放第三層（黃燈）；直接寫出血便、黑便、血塊的放硬閘門。
- 為什麼不是別的做法：把「紅色」單獨當字根會讓「紅色皮疹」「眼睛紅」變黃燈，所以要「顏色＋部位（大便、尿、嘔吐物、痰、引流）」的組合；BRB、bld 要字界，避免一般字中間誤中。
- 結論：supported（每類 3～5 個）。

## EV-RM-F10-05 OCR 替換表不加入、不拿掉否定詞；閘門讀 OCR 原文

- 問題（重現已記錄）：r3f M-3，`_clean_text("Melena, i actire hleedirg from ulcer")` →「Melena, No active bleeding from ulcer」；「S: I chest pain since 2h」→「S: No chest pain since 2h」。替換表會把讀不懂的字改成否定句，閘門只看到替換後的文字。測試：`llmxx-server/tests/test_fix10_ocr_and_final_gate.py::LiteralReplacementTests`。
- 修法：`server_ocr.py` 的 `LITERAL_REPLACEMENTS` 拿掉會加入否定詞的列（只留錯字修正）；`_recognize_region` 回傳原始 OCR 文字；`clinical_mapper` 也把 normalizations 的「from」（原文）送進閘門（最嚴者勝）。
- 來源：
  - S46（van Strien 2020）：OCR 錯誤對下游 NLP 影響很大，「even a single-character error」就能改變分句；資訊檢索會出現更多 false positives。
  - S47（Nguyen 2021）：不看上下文的單字式校正「cannot handle real-word errors」；校正方法依 OCR 系統而異——固定替換表猜不出原本是「+」「1」還是「No」。
  - S48（Hsu 2022，臨床掃描文件）：作者看到 OCR 拼錯，但**刻意不做**拼字校正，理由是文件裡縮寫不一致（「We omitted this step considering the inconsistent abbreviations」）——臨床 OCR 的自動校正有改錯意思的風險。
  - S39（NegEx）：否定詞（no、denies…）出現就翻轉概念的斷言；在概念前插入「No」就把「有」變成「沒有」。
- 論證：一個字元的 OCR 錯誤就可能改變意思（S46），固定替換表沒有上下文，無法知道原文（S47）；臨床文件的研究也選擇不自動校正（S48）。插入「No」直接翻轉斷言（S39），在出血這種醫療安全欄位上是往綠燈的錯誤。所以替換表只能修拼字，不能加入或拿掉否定詞；閘門同時讀原文與替換後文字，取最嚴的結果。
- 為什麼不是別的做法：整張替換表拿掉會讓 demo 截圖裡已知的拼字錯誤（「actire hleedirg」）再也認不出，反而漏抓出血；只在閘門讀原文、但替換表照舊插入「No」，顯示文字仍會告訴醫師「No active bleeding」，誤導醫師。
- 結論：supported（4 個：S46、S47、S48、S39）。

## EV-RM-F10-06 綠燈說明只說字根表裡的字

- 問題（重現已記錄）：r3f H-1 文件部分，綠燈下的說明寫「沒被明確否定的出血相關字（例如 血…）至少是黃燈」，但同一畫面的病史有「痰中有血液」卻是綠燈；說明說得比程式多。測試：`tests/test_fix10_cross_service.py::GreenScopeNoteTests`、e2e `test_34`。
- 修法：三份 `rm_ui.js` 的 `GREEN_SCOPE_NOTE` 與桌面浮窗 zh／en 改成「只認得字根表裡的字，表以外的寫法認不出來」。
- 來源：S55（Phansalkar：要有「well-documented alarm philosophy… consistent and explicit」的警示準則；文字要簡短正確）、S54（警示可信度下降會讓醫師忽略重要警示）、S41（規則式偵測在新語料表現下降——系統不能宣稱涵蓋所有寫法）。
- 論證：畫面上的範圍說明是醫師判斷綠燈能信多少的依據；說得比程式多會讓醫師過度信任（S54、S55），而規則一定有漏網（S41），所以說明要照實寫範圍。
- 結論：supported（3 個）。

## EV-RM-GOV SAI 與 PROJECT_STATE 的流程修正（Fix 9、Fix 10 的文件部分）

- 內容：SAI 稽核 r6 M-1（B-29～B-34 沒經獨立審查就寫「Implemented and verified」→ 改成「已實作，待獨立審查」）、L-1（接手順序寫錯版本）、L-2（燈號規則改了，Track 1 要重跑並記錄）、L-3（被推翻的規則標「已取代」、加 RJ-17）。
- 來源：S56（FDA General Principles of Software Validation：「Self-validation is extremely difficult. When possible, an independent evaluation is always better」（4.9）；「Whenever software is changed, a validation analysis should be conducted… appropriate level of software regression testing」（4.7））、S60（NASA IV&V：IEEE 定義的獨立性包含技術、管理、財務三方面）。另有擁有者的治理規則（「沒有證據不寫 PASS」、審查由全新獨立的代理做）。
- 論證：自己的修正自己宣稱「已驗證」不算獨立驗證（S56、S60），所以狀態字要等全新審查者；規則改了要重跑回歸（Track 1，S56 4.7）。
- 結論：supported（流程，不是程式行為）。

## 可讀性檢查（Fix 9、Fix 10 的 diff）

- 檢查範圍：`contraindication_rules.py`（兩份，v1.4、v1.5 的變更）、`traffic_light.py`、`medpilot.py`、`server_ocr.py`、`clinical_mapper.py`、`rm_ui.js`、`panels_split.js`。
- 結果：命名大多直白（`find_bleeding_word`、`_list_members`、`_TIME_LIMIT_BEFORE`、`_DOUBLE_NEGATION_BEFORE`、`_is_risk_wording`），每個規則都有中文註解寫出用途與審查編號，檔頭版本紀錄寫出每一版改了什麼。比較難讀的是長的正規表示式（`_ANTICOAG`、`_CONTRA`、`紅色尿液`、`red urine`），它們把很多寫法塞在一行裡。
- 這次只做了不改行為的小修改：在兩份規則檔的每個 Fix 9／Fix 10 規則旁加一行「證據：docs/commercial-grade/EVIDENCE.md EV-RM-…」，讓讀程式的人知道理由在哪裡。沒有改名、沒有拆正規表示式（拆開會改動很多行，風險大於好處；留在待辦 B 類，見 PROJECT_STATE）。兩份規則檔仍逐位元組相同（`tests/test_r3_fix4_contraindication_cross_service.py::SharedRuleSetTests`）。

## 給擁有者

1. **「否認 A 及 B」算不算明確否定**（EV-RM-F10-01）：ConText（S40）把 and 當否定的終止詞；現行程式把只用 and 連、中間沒有修飾語的同類出血詞當成同一個否認清單（「Denies melena and hematochezia.」「否認黑便及血便。」是綠燈）。這是 r3e M-2 為了減少 AF 病歷誤報而改的。若擁有者或醫師要照 ConText 更嚴（這兩句改黃燈或橘燈），要另外決定；本次沒有改程式。
2. **OD-19 本身是擁有者的選擇**（EV-RM-OD19），本檔沒有把它寫成臨床結論。
3. **外語字根缺口**（EV-RM-F9-01）：德文 blut、韓文 출혈／코피、法文 saign- 這次沒有讀到術語來源。它們只會讓綠燈變黃燈；依證據規則不自行拿掉（拿掉會讓可能的出血字變綠燈）。要保留或拿掉請擁有者決定，或下一輪補來源。
