"""Start one Rootmedicals service for browser e2e tests, with fake LLM / retrieval and synthetic data only.

模組定位: e2e 測試的服務啟動器。每個服務跑在自己的子行程，真的 FastAPI app、真的路由與前端檔案，
         只有外部依賴（LLM provider、Qdrant 檢索、OCR 重量級套件）換成本檔的假物件。
主要責任:
  1. ebm-rag：把缺少的 OCR/YOLO 套件換成空模組；資料庫、稽核、歷史目錄改到暫存資料夾；
     檢索、生成模型、claim verifier 換成依關鍵字回傳合成資料的假物件（不連網）。
  2. llmebm：資料庫指到暫存資料夾，Medpilot 經 HTTP 呼叫上面那個 ebm-rag。
  3. llmxx-server：state DB 與稽核指到暫存資料夾，RAG 經 HTTP 呼叫 ebm-rag，LAVA 指到不存在的位址（走 fallback）。
輸入契約: python launch_service.py <ebm-rag|llmebm|llmxx-server> <port> <data_dir>；金鑰從環境變數讀（測試給合成值）。
安全邊界: 只用合成病例與合成文獻；不呼叫真實 LLM；資料庫、稽核與歷史目錄都在暫存資料夾。例外（審查 r3d L-5）：上傳 PDF 後
         ebm-rag 的文獻擷取流程（lit_pipeline 各步驟寫死路徑）仍寫 repo 的 ebm-rag/data/working/process/<id>/（已 gitignore），
         狀態 API 讀的卻是暫存資料夾，所以 e2e 看不到擷取失敗或完成（PROJECT_STATE B-27）。
維護提醒: llmebm 的 ebm_knowledge.db / specialty.db 路徑在 import 時固定（llmebm/data/system，已 gitignore），
         這兩個是科別樹種子資料，測試只讀不寫。
版本: v0.4（2026-12-12 Round 3 Fix-4，審查 r3a M6：假驗證器不再永遠說 supported——病例或問題含
      VERIFIER_UNSUPPORTED_MARKER 時回 unsupported、含 VERIFIER_CONTRADICTED_MARKER 時回 contradicted，
      e2e 才測得到「驗證沒過 → 不能綠燈」這條路；llmxx-server 可讀 ROOTMEDICALS_CLIENT_KEYS_FILE 的具名金鑰）
      v0.3（2026-12-12：假來源改成跟 retriever._merge_hits 一樣的形狀，標題／期刊／年份只在 payload 裡）
      v0.2（2026-12-12：檢索遇到 slow-demo 會等 8 秒，讓截圖抓得到進度／取消狀態）
  v0.1（2026-12-11 Round 3 Fix-3 建立）
"""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys
import types
from unittest.mock import MagicMock

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------------------------------------
# Synthetic evidence. Each scenario is chosen by keywords in the query / prompt.
# ---------------------------------------------------------------------------------------------
AF_CHUNK = {
    "chunk_id": "SYN_AF:chunk:000001", "paper_id": "SYN_AF", "doi": "10.5555/synthetic.af.1", "pmid": "",
    "guideline_title": "Synthetic AF anticoagulation guideline (test data)", "publication_year": 2024,
    "journal": "Synthetic Guidelines",
    "six_s_level": "Summaries", "ocebm_level": "Level_1", "source_type": "guideline", "specialty": "cardiology",
    "disease": "atrial fibrillation", "is_guideline": True, "has_contraindication_terms": False, "token_count": 40,
    "score": 0.91,
    "text": "Oral anticoagulation with a DOAC such as apixaban is recommended for stroke prevention in atrial "
            "fibrillation when the CHA2DS2-VASc score is 2 or more.",
}
AR_CHUNK = {
    "chunk_id": "SYN_AR:chunk:000001", "paper_id": "SYN_AR", "doi": "10.5555/synthetic.ar.1", "pmid": "",
    "guideline_title": "Synthetic allergic rhinitis guideline (test data)", "publication_year": 2023,
    "journal": "Synthetic Guidelines",
    "six_s_level": "Summaries", "ocebm_level": "Level_1", "source_type": "guideline", "specialty": "ent",
    "disease": "allergic rhinitis", "is_guideline": True, "has_contraindication_terms": False, "token_count": 40,
    "score": 0.88,
    "text": "Intranasal corticosteroids are recommended as first line maintenance therapy for allergic rhinitis.",
}
LOW_CHUNK = {
    "chunk_id": "SYN_HTN:chunk:000001", "paper_id": "SYN_HTN", "doi": "10.5555/synthetic.htn.1", "pmid": "",
    "citation_text": "Synthetic case series (test data)", "publication_year": 2019,
    "journal": "Synthetic Case Reports",
    "six_s_level": "Studies", "ocebm_level": "Level_4", "source_type": "case_series", "specialty": "cardiology",
    "disease": "hypertension", "is_guideline": False, "has_contraindication_terms": False, "token_count": 40,
    "score": 0.7,
    "text": "In a case series of six patients, adding spironolactone was associated with lower blood pressure.",
}



def real_hit(meta: dict) -> dict:
    """Shape a synthetic source the way ebm-rag's retriever._merge_hits returns a hit.

    The retriever copies a few fields to the top level and keeps the whole Qdrant payload under
    "payload". Title, journal and year live only in the payload, so pages must read them there.
    """
    top = ("chunk_id", "paper_id", "text", "score", "pmid", "doi", "six_s_level", "ocebm_level",
           "has_contraindication_terms")
    hit = {key: meta.get(key) for key in top}
    hit.update({"grade_baseline": "unknown", "section_title": "", "title_path": [],
                "retrieval_phase": "phase1_strict_preferred", "payload": dict(meta)})
    return hit


AF_CHUNK = real_hit(AF_CHUNK)
AR_CHUNK = real_hit(AR_CHUNK)
LOW_CHUNK = real_hit(LOW_CHUNK)

# Fix-4 M6：放在病例（P 欄）或 Medpilot 問題裡的合成標記，讓假驗證器說「不支持」或「矛盾」。
VERIFIER_UNSUPPORTED_MARKER = "synthetic-verifier-says-unsupported"
VERIFIER_CONTRADICTED_MARKER = "synthetic-verifier-says-contradicted"

AF_CLAIM = "Apixaban is recommended for stroke prevention in atrial fibrillation."
AR_CLAIM = "Intranasal corticosteroids are recommended as first line maintenance therapy for allergic rhinitis."
HTN_CLAIM = "Spironolactone may lower blood pressure in resistant hypertension."


def scenario_for(text: str) -> str:
    low = (text or "").lower()
    if "rare" in low or "unknown" in low or "罕見" in low:
        return "none"
    if "fibrillation" in low or "apixaban" in low or "心房" in low:
        return "af"
    if "hypertension" in low or "spironolactone" in low or "高血壓" in low:
        return "low"
    if "rhinitis" in low or "鼻炎" in low or "corticosteroid" in low:
        return "ar"
    return "none"


CHUNKS = {"af": [AF_CHUNK], "ar": [AR_CHUNK], "low": [LOW_CHUNK], "none": []}
CLAIMS = {"af": ("Anticoagulation", AF_CLAIM), "ar": ("Maintenance therapy", AR_CLAIM), "low": ("Add-on therapy", HTN_CLAIM)}


def generation_for(prompt: str) -> dict:
    """The fake generator answers from whichever synthetic chunk the real prompt builder put in the prompt."""
    key = next((name for name, chunks in CHUNKS.items() if chunks and chunks[0]["text"][:60] in prompt), "none")
    if key not in CLAIMS:
        return {"light_color": "yellow", "llmaaj_score": 10, "short_comment": "", "evidence_sufficiency": "insufficient",
                "rag_comments": [], "alternatives": [], "warnings": []}
    topic, claim = CLAIMS[key]
    return {"light_color": "green", "llmaaj_score": 92, "short_comment": claim, "evidence_sufficiency": "sufficient",
            "rag_comments": [{"topic": topic, "comment": claim, "sources": [{"chunk_id": "C1"}]}],
            "alternatives": [], "warnings": []}


# ---------------------------------------------------------------------------------------------
def _stub_heavy_modules() -> None:
    """OCR / YOLO packages are runtime-only; the browser tests never run the PDF pipeline."""
    for name in ("cv2", "ultralytics", "easyocr", "fitz", "pymupdf", "torch"):
        try:
            __import__(name)
        except Exception:  # noqa: BLE001 - any import failure means the stub is needed
            module = types.ModuleType(name)
            module.__getattr__ = lambda attr: MagicMock(name=attr)  # type: ignore[attr-defined]
            sys.modules[name] = module


def _ebm_rag_app(data_dir: pathlib.Path):
    sys.path.insert(0, str(REPO_ROOT / "ebm-rag"))
    _stub_heavy_modules()
    os.environ.setdefault("EBM_RAG_AUDIT_LOG_PATH", str(data_dir / "audit" / "ebm_query_audit.jsonl"))
    os.environ.setdefault("ROOTMEDICALS_AUDIT_FAIL_CLOSED", "0")
    from unittest.mock import AsyncMock

    from rag_core.common import state_db
    from lava.llm_model import LLMModel

    state_db.RAG_DB_PATH = str(data_dir / "rag_state.db")
    LLMModel.get_db_path = staticmethod(lambda: str(data_dir / "llm_match.db"))

    import main_rag
    from rag_core.core4_ragging import pipeline
    from rag_core.core4_ragging.evidence_gate import claim_specs
    from rag_core.core5_api import router as rag_router
    from lava.matching_tasks import ebm_generate

    history = data_dir / "process"
    meta = history / "SYN_AF" / "metadata"
    meta.mkdir(parents=True, exist_ok=True)
    (meta / "manifest.json").write_text(json.dumps({"timestamp": 1765400000, "source_pdf": "synthetic_af_guideline.pdf"}))
    main_rag.OUTPUT_DIR = str(history)

    async def fake_retrieve(dx_summary, case_context=None, filters=None, top_k=10):
        text = " ".join([dx_summary or "", json.dumps(case_context or {}, ensure_ascii=False)])
        if "slow-demo" in text:  # lets the screenshot script catch the progress / cancel state
            await asyncio.sleep(8)
        return {"status": "ok", "hits": [dict(c) for c in CHUNKS[scenario_for(text)]]}

    class FakeAdapter:
        async def chat(self, api_key, model_id, messages, **_kwargs):
            joined = " ".join(str(m.get("content", "")) for m in messages)
            return {"content": json.dumps(generation_for(joined)), "finish_reason": "STOP",
                    "usage": {"input_tokens": 1, "output_tokens": 1}}

        def safe_error(self, exc, _key=""):
            return type(exc).__name__

    async def fake_verifier(payload):
        # Fix-4 M6：依病例裡的合成標記決定判定，讓 e2e 也走得到「驗證沒過」的路徑。
        seen = json.dumps({key: payload.get(key) for key in ("dx_summary", "case_context")}, ensure_ascii=False)
        verdict = ("contradicted" if VERIFIER_CONTRADICTED_MARKER in seen
                   else "unsupported" if VERIFIER_UNSUPPORTED_MARKER in seen else "supported")
        return {"status": "ok", "model": {"provider": "synthetic", "model_id": "synthetic-verifier"},
                "claims": [{"claim_index": spec["claim_index"], "support": verdict,
                            "supporting_chunk_ids": list(spec["cited_chunk_ids"]) if verdict == "supported" else []}
                           for spec in claim_specs(payload.get("ebm_hits") or {})]}

    async def ready(require_indexed_chunks=True):
        return {"ready": True, "reasons": [], "indexed_chunk_count": 3}

    conn = {"id": "fake", "provider": "synthetic", "model_id": "synthetic-generator", "api_key": ""}
    pipeline.retrieve = fake_retrieve
    rag_router._rag_readiness = ready
    LLMModel.get_connection_for_task = staticmethod(lambda task_id: dict(conn))
    ebm_generate.get_adapter = lambda provider: FakeAdapter()
    import lava.matching_tasks.claim_verify as claim_verify
    claim_verify.execute_claim_verify = AsyncMock(side_effect=fake_verifier)
    return main_rag.app


def _llmebm_app(data_dir: pathlib.Path):
    os.environ.setdefault("LLMEBM_SIDEBAR_DB_PATH", str(data_dir / "sidebar_menu.db"))
    os.environ.setdefault("LLMEBM_TOPIC_CONTENT_DB_PATH", str(data_dir / "topic_content.db"))
    sys.path.insert(0, str(REPO_ROOT / "llmebm"))
    import main_ebm
    return main_ebm.app


def _llmxx_app(data_dir: pathlib.Path):
    os.environ.setdefault("LLMXX_AUDIT_LOG_PATH", str(data_dir / "audit" / "intake_audit.jsonl"))
    os.environ.setdefault("LLMXX_LAVA_TASK_BASE_URL", "http://127.0.0.1:9/api/lava/tasks")
    sys.path.insert(0, str(REPO_ROOT / "llmxx-server"))
    from server_app.infra import state_db
    state_db.db = state_db.StateDB(data_dir / "llmxx_server.db")
    from server_app.api import main as api_main
    api_main.db = state_db.db
    return api_main.app


BUILDERS = {"ebm-rag": _ebm_rag_app, "llmebm": _llmebm_app, "llmxx-server": _llmxx_app}


def main(argv: list[str]) -> None:
    service, port, data_dir = argv[1], int(argv[2]), pathlib.Path(argv[3])
    data_dir.mkdir(parents=True, exist_ok=True)
    os.chdir(data_dir)
    app = BUILDERS[service](data_dir)
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main(sys.argv)
