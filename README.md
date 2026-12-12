> **權威說明（2026-12-12）**：supporting。現行規格看 `docs/SAI.md`（候選，未啟用），現況看 `PROJECT_STATE.md`；衝突時以它們為準並回報。

<!--
模組定位: RootMedicals 專案總覽與快速開始入口。
主要責任: 說明系統組成、架構、啟動方式與交付文件位置。
呼叫來源: GitHub 首頁、交付審查與新進開發者。
輸入契約: 各服務 README、env-profiles 與 docker-compose 的實際行為。
輸出契約: 不含 secret 的操作說明；API key 一律放未進版控的 .env.topic。
安全邊界: ebm-rag 與 llmxx-server 預設拒絕未帶 X-API-Key 的請求；VM 埠只綁 127.0.0.1，對外走 TLS 反向代理（見 env-profiles/README.md）。
維護提醒: 新增服務或對外埠時同步 docker-compose.vm.yml、env-profiles/README.md 與 delivery header contract test。
-->
<div align="center">

# 🏥 RootMedicals
### **Clinical Client-to-RAG Evidence-Based Medicine (EBM) Closed-Loop Platform**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)](https://www.qt.io/)
[![PyTorch](https://img.shields.io/badge/PyTorch-AI Engine-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)

*端到端臨床醫師輔助、螢幕擷取與伺服器端 OCR、循證醫學 RAG 檢索與動態主題知識庫系統*

[✨ 核心亮點](#-核心亮點-key-highlights) •
[🏛️ 系統架構](#-系統架構圖-architecture) •
[🧩 模組矩陣](#-模組架構-module-matrix) •
[📖 專題與驗證](#-動態-llmebm-專題與工程驗證) •
[🚀 快速開始](#-快速開始指南-quick-start)

</div>

---

## 📖 專案簡介 (Project Overview)

**RootMedicals** 是一套專為臨床醫療場景打造的**端到端循證醫學 (Evidence-Based Medicine, EBM) 閉環系統**。系統結合醫師端 **ClinicalGuard Mock HIS**、**醫師端螢幕擷取（OCR 在伺服器端執行）**、**Server 端 ICD/EBM 臨床合規閥門**，以及 **EBM-RAG 向量檢索與 LAVA 多 LLM 引擎**，能在不破壞現有醫院 HIS 流程的前提下，即時為醫師提供符合最新臨床指南的實證醫學決策支援。

> 💡 **病人資料怎麼處理**（2026-12-12 SAI 稽核 r1 更正；舊句「不記錄敏感患者隱私資料 (PHI)」與程式不符）：
> llmxx-server 會暫存送來的病歷內容（診斷、處置、病史與系統回應）給醫師結果頁用，預設 **72 小時**後刪除
> （`LLMXX_SESSION_RETENTION_HOURS`，可設 1～2160 小時），而且只有送出它的那把工作站金鑰看得到；醫師回饋可附最多 500 字說明。
> 稽核紀錄與 ebm-rag 的檢索紀錄不存病歷原文，病人只用 HMAC 參照。所有燈號都要過 ICD-10 與證據等級閘門。
> 細節：`docs/SAI.md` 第 5、7 節。

---

## ✨ 核心亮點 (Key Highlights)

| 功能模組 | 功能描述 | 核心技術與優勢 |
| :--- | :--- | :--- |
| 🩺 **ClinicalGuard 醫師端輔助** | 輕量化螢幕擷取（只截圖，OCR 在 llmxx-server）與警示 Widget | PySide6 / Qt6 輕量化客戶端，零侵入擷取門診病歷畫面並發送即時警示 |
| 🛡️ **ICD/EBM 臨床合規閥門** | 診斷編碼標準化與證據品質驗證 | 整合 ICD-10-CM 國際標準代碼，以 21-slot 交易控制與證據閘門降低沒有證據的回答（不能保證完全沒有） |
| 📚 **EBM-RAG 檢索生成引擎** | 臨床指南向量檢索與實證答案生成 | 結合 LAVA 多模型調度、臨床文獻分塊 (Chunking) 與語意對齊 |
| 🌐 **Dynamic LLMEBM Topic 知識庫** | 動態熱點專題與實證文獻展示 | 自建獨立網頁 (如心房顫動 Atrial Fibrillation)，動態填入最新檢索臨床證據 |
| 🎛️ **一鍵式整合控制台** | 完整整合測試與示範控制中心 | 提供 PowerShell / CMD 統一控制介面，快速切換 RAG/LAVA 多種運行模式 |

---

## 🏛️ 系統架構圖 (Architecture)

```mermaid
flowchart TD
    subgraph Doctor_Side ["醫師臨床端 (Client Side - Port 33300/Widget)"]
        HIS["Mock HIS 門診系統"]
        OCR["螢幕截圖擷取（只截圖，OCR 在伺服器）"]
        Widget["ClinicalGuard 醫師提示浮動視窗"]
    end

    subgraph Server_Intake ["伺服器接收與合規層 (Server Intake - Port 8017)"]
        IntakeAPI["Intake API / 螢幕解析橋接"]
        ICD_Gate["ICD-10 診斷與 EBM 合規審核閥門"]
    end

    subgraph RAG_Engine ["循證醫學 RAG 核心 (EBM-RAG & LAVA)"]
        VectorDB[("臨床文獻向量庫 (Corpus Vector DB)")]
        LAVA_Orchestrator["LAVA 多 LLM 推理調度器"]
        EvidenceGen["臨床實證證據生成器"]
    end

    subgraph EBM_Knowledge ["EBM 知識庫與 Topic 專題 (llmebm)"]
        TopicScanner["Bounded Topic Scanner"]
        TopicUI["動態 Topic 專頁 (Atrial Fibrillation)"]
    end

    HIS -->|畫面即時擷取| OCR
    OCR -->|影像傳輸| IntakeAPI
    IntakeAPI --> ICD_Gate
    ICD_Gate -->|標準化診斷意圖| VectorDB
    VectorDB --> LAVA_Orchestrator
    LAVA_Orchestrator --> EvidenceGen
    EvidenceGen -->|通過證據審核| Widget
    EvidenceGen -->|填充實證內容| TopicUI
    TopicScanner -->|掃描與對齊 Slot| TopicUI
```

---

## 🧩 模組架構 (Module Matrix)

```
rootmedicals-a/
├── llmxx-client/                   # 🖥️ 臨床醫師端客戶端
│   ├── apps/thin-capture-client/  # 畫面擷取（只截圖，不做 OCR）與 Alert Widget
│   └── mock-his/                   # ClinicalGuard 門診系統模擬介面
├── llmxx-server/                   # ⚙️ 伺服器接收與合規中樞 (Port 8017)
│   └── intake API, OCR 橋接, ICD/EBM Gate & Demo 檢視器
├── ebm-rag/                        # 🧠 EBM-RAG 向量檢索與 LAVA Task 執行核心
│   └── 向量檢索、證據生成、AF 指南資料集 (prepare_af_topic_corpus.py)
├── llmebm/                         # 📚 EBM 知識庫 UI 與主題專頁 (Port 33300)
│   └── 房顫動態專題頁面 (http://127.0.0.1:33300/topic/atrial-fibrillation)
├── RootMedicals-Control.cmd        # 🎛️ 根目錄一鍵啟動控制台
└── RootMedicals-Control.ps1        # 🛠️ PowerShell 控制腳本與診斷工具
```

---

## 📖 動態 LLMEBM 專題與工程驗證

系統支援動態自載 Topic Page（例如心房顫動 Atrial Fibrillation 臨床專頁）：
- **專頁網址**：`http://127.0.0.1:33300/topic/atrial-fibrillation`
- **核心 API**：
  - Manifest 端點：`/api/v1/topic/{topic_name}/manifest`
  - 內容生成與狀態：`/content/{slot_id}`、`/content/generate`
  - RAG 準備度校驗：`/api/v1/rag/topic-content/readiness`
- **驗證狀態**（2026-12-12 SAI 稽核 r4 M-2 更正；舊句寫「臨床驗證狀態：已完成」）：21-slot 交易校驗與 112 個診斷指南切片 (Guideline Chunks) 的審計對齊是合成資料的工程驗證，不是臨床驗證；臨床醫師參與的評估（G11）還沒做，在那之前不對外宣稱臨床效果（docs/SAI.md PB-07）。

---

## 🚀 快速開始指南 (Quick Start)

### 1. 複製倉庫 (Clone Repository)
```bash
git clone https://github.com/SpadesZ/rootmedicals-a.git
cd rootmedicals-a
```

### 2. 使用控制台啟動 (Start via Control Panel)

在中控台環境中執行一鍵啟動指令：

```cmd
.\RootMedicals-Control.cmd
```

或使用 PowerShell 啟動完整服務棧：

```powershell
.\RootMedicals-Control.ps1 -Mode Full
```

控制台將自動啟動：
- `llmxx-server` (Port `8017`)
- `ClinicalGuard Mock HIS`
- `thin-capture-client 輕量截圖客戶端`（只截圖與送出，OCR 由 llmxx-server 執行）
- `LLMEBM 知識庫 UI` (Port `33300`)

### 3. 打包醫師端交付包 (Build the Client Delivery Package)

```powershell
.\Build-ClientDelivery.ps1 -BackendUrl "https://<TLS 反向代理主機>/api/intake"
.\Build-ClientDelivery.ps1 -WhatIfOnly     # 只組裝與檢查，不產出 zip
```

產出 `RootMedicals-HIS-Client-<日期>.zip`。**請一律用這支腳本，不要手動壓縮**：
交付包裡有三個檔案不存在於本倉庫（`README-START-HERE.txt`、
`Start-RootMedicals-HIS-Demo.cmd`、交付用的 `default_config.json`），
而且倉庫內的 `default_config.json` 指向本機開發後端，必須由打包流程覆寫。
腳本拒絕 loopback 與非 https 的 endpoint（M0-4 之後 VM 只經 TLS 反向代理對外），
不把 API key 放進包裡（只放環境變數名稱），並在產出後重新打開 zip 驗證 endpoint、
確認沒有夾帶執行期病歷或 `.venv` 殘留。細節見 [`llmxx-client/README.md`](llmxx-client/README.md)。

---

## 🤝 貢獻與驗證 (Verification)

欲驗證心房顫動 (AF) 語料庫與 EBM 閥門狀態，可執行：

```powershell
python ebm-rag/tools/prepare_af_topic_corpus.py --verify-only
```

Track 1「E-group」合成基準（**合成資料的工程回歸，不是臨床驗證**）：以假 LLM 跑真正的 pipeline gate，
輸出引用支持率、拒答率/正確率、燈號正確率；同一份 gold set 輸出逐位元相同。

```powershell
python ebm-rag/tools/run_track1_eval.py --out track1_report.json --min-light-accuracy 1.0
```

每次查詢的稽核紀錄（不含病歷文字；病患只以 HMAC 參照出現）寫在
`ebm-rag/data/audit/ebm_query_audit.jsonl` 與 `llmxx-server/data/audit/intake_audit.jsonl`，
可用 `EBM_RAG_AUDIT_LOG_PATH`、`LLMXX_AUDIT_LOG_PATH` 改路徑；`EBM_RAG_MODEL_PRICES_JSON`
（`{"<model_id>": {"input_per_mtok_usd": 0, "output_per_mtok_usd": 0}}`）提供成本估算。

---

<div align="center">

Made with ❤️ by **LAVA-Cowork Team**

</div>
