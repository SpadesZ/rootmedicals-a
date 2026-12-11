# 模組定位: ebm-rag 測試共用設定。
# 主要責任: 每個測試把稽核紀錄（M4-4）導向 pytest 暫存目錄，避免測試寫進 ebm-rag/data/audit。
# 維護提醒: 只改環境變數，不 patch 任何 pipeline 行為；個別測試仍可自行指定路徑。
# ----------------------------------------------------------------------------------------------------

import pytest


@pytest.fixture(autouse=True)
def _isolated_query_audit_log(tmp_path, monkeypatch):
    monkeypatch.setenv("EBM_RAG_AUDIT_LOG_PATH", str(tmp_path / "audit" / "ebm_query_audit.jsonl"))
    monkeypatch.delenv("EBM_RAG_MODEL_PRICES_JSON", raising=False)
