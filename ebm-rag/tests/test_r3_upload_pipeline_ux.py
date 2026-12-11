# 模組定位: Round 3 Fix-3 ebm-rag 上傳／萃取流程的使用者面行為測試（U4、U5、F3）。
# 主要責任: 用真的 FastAPI app（重型 OCR 套件以 stub 代替）驗證：status/刪除不回傳例外原文、還在跑的任務不會被標成
#   Success、可以要求停止、orchestrator 看到停止標記會停下、index 的 external_meta 會拒絕格式錯誤的證據等級。
# 呼叫來源: python -m pytest ebm-rag/tests
# 維護提醒: 不跑真的 PDF 管線；所有資料都是暫存目錄裡的合成檔案。
# ----------------------------------------------------------------------------------------------------
import json
import os
import pathlib
import secrets
import sys
import tempfile
import types
import unittest
from unittest.mock import MagicMock, patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EBM_RAG_ROOT))


def _stub_heavy_modules() -> None:
    for name in ("cv2", "ultralytics", "easyocr", "fitz", "pymupdf", "torch"):
        try:
            __import__(name)
        except Exception:  # noqa: BLE001
            module = types.ModuleType(name)
            module.__getattr__ = lambda attr: MagicMock(name=attr)  # type: ignore[attr-defined]
            sys.modules[name] = module


_stub_heavy_modules()
try:
    from fastapi.testclient import TestClient
    import main_rag
    from rag_core.common import state_db
    IMPORT_ERROR = None
except Exception as exc:  # noqa: BLE001
    IMPORT_ERROR = exc

SECRET_TEXT = "Traceback (most recent call last): /srv/secret/internal_path.py line 42 KeyError: 'qdrant_api_key'"


@unittest.skipIf(IMPORT_ERROR is not None, f"main_rag could not be imported: {IMPORT_ERROR}")
class UploadPipelineUxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.process = root / "process"
        self.process.mkdir()
        self.key = secrets.token_urlsafe(32)
        self.env = patch.dict(os.environ, {"EBM_RAG_API_KEY": self.key, "ROOTMEDICALS_AUTH_DEV_BYPASS": ""})
        self.env.start()
        self.old_output = main_rag.OUTPUT_DIR
        self.old_db = state_db.RAG_DB_PATH
        main_rag.OUTPUT_DIR = str(self.process)
        state_db.RAG_DB_PATH = str(root / "rag_state.db")
        self.client = TestClient(main_rag.app)
        self.headers = {"X-API-Key": self.key}

    def tearDown(self):
        main_rag.OUTPUT_DIR = self.old_output
        state_db.RAG_DB_PATH = self.old_db
        self.env.stop()
        self.tmp.cleanup()

    def _paper(self, paper_id, *, reconstructed=False, error=None):
        meta = self.process / paper_id / "metadata"
        meta.mkdir(parents=True)
        (meta / "manifest.json").write_text(json.dumps({"timestamp": 1765400000, "source_pdf": "synthetic.pdf",
                                                        "total_pages": 2}))
        if reconstructed:
            (meta / "page_1_reconstruction.json").write_text("{}")
        if error is not None:
            (meta / "pipeline_error.json").write_text(json.dumps(error))
        return meta

    def test_status_never_returns_the_raw_exception_text(self):
        self._paper("RM_AAAA0001", error={"status": "failed", "error_message": SECRET_TEXT, "stack_trace": SECRET_TEXT})
        response = self.client.get("/api/v1/status/RM_AAAA0001", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        body = json.dumps(response.json())
        self.assertNotIn("secret", body, "status must not expose the pipeline exception or stack trace to the browser")
        self.assertTrue(response.json()["details"]["error"], "a failed run must still report that it failed")

    def test_running_paper_is_not_reported_as_success(self):
        self._paper("RM_AAAA0002")
        self._paper("RM_AAAA0003", reconstructed=True)
        response = self.client.get("/api/v1/history", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        statuses = {row["paper_id"]: row["status"] for row in response.json()}
        self.assertNotEqual(statuses["RM_AAAA0002"], "Success", "a paper with no reconstruction yet is still processing")
        self.assertEqual(statuses["RM_AAAA0003"], "Success")

    def test_operator_can_request_a_stop_for_a_running_extraction(self):
        meta = self._paper("RM_AAAA0004")
        response = self.client.post("/api/v1/paper/RM_AAAA0004/cancel", headers=self.headers)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue((meta / "cancel_requested").exists())
        status = self.client.get("/api/v1/status/RM_AAAA0004", headers=self.headers).json()
        self.assertTrue(status["details"]["cancel_requested"])
        finished = self._paper("RM_AAAA0005", reconstructed=True)
        self.assertEqual(self.client.post("/api/v1/paper/RM_AAAA0005/cancel", headers=self.headers).status_code, 409)
        self.assertFalse((finished / "cancel_requested").exists())

    def test_cancel_requires_the_api_key(self):
        self._paper("RM_AAAA0006")
        self.assertEqual(self.client.post("/api/v1/paper/RM_AAAA0006/cancel").status_code, 401)

    def test_failed_delete_does_not_echo_the_exception(self):
        self._paper("RM_AAAA0007")
        with patch.object(main_rag.shutil, "rmtree", side_effect=PermissionError(SECRET_TEXT)):
            response = self.client.delete("/api/v1/paper/RM_AAAA0007", headers=self.headers)
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("secret", response.text)


class OrchestratorCancelTests(unittest.TestCase):
    @unittest.skipIf(IMPORT_ERROR is not None, "main_rag could not be imported")
    def test_orchestrator_stops_before_the_next_step_when_a_stop_was_requested(self):
        from rag_core.core0_literature.lit_pipeline import lit_orchestrator as orch
        with tempfile.TemporaryDirectory() as tmp:
            fake_file = pathlib.Path(tmp) / "rag_core" / "core0_literature" / "lit_pipeline" / "lit_orchestrator.py"
            meta = pathlib.Path(tmp) / "data" / "working" / "process" / "RM_AAAA0008" / "metadata"
            meta.mkdir(parents=True)
            calls = []

            def step(name, stop_after=False):
                def run(*_args, **_kwargs):
                    calls.append(name)
                    if stop_after:
                        (meta / "cancel_requested").write_text("1")
                return run

            with patch.object(orch, "__file__", str(fake_file)), \
                 patch.object(orch, "run_rasterizer", step("rasterize", stop_after=True)), \
                 patch.object(orch, "run_layouter", step("layout")), \
                 patch.object(orch, "run_cropper", step("crop")), \
                 patch.object(orch, "run_recognizer", step("recognize")), \
                 patch.object(orch, "run_reconstructor", step("reconstruct")):
                orch.main_orchestrator("RM_AAAA0008", "synthetic.pdf")
            self.assertEqual(calls, ["rasterize"], "steps after the stop request must not run")
            error = json.loads((meta / "pipeline_error.json").read_text())
            self.assertEqual(error["status"], "cancelled")


class ExternalMetaValidationTests(unittest.TestCase):
    @unittest.skipIf(IMPORT_ERROR is not None, "main_rag could not be imported")
    def test_index_rejects_a_malformed_evidence_grade_instead_of_storing_it(self):
        from fastapi import HTTPException
        from rag_core.core5_api.router import _external_meta_from_body
        for meta, field in (({"ocebm_level": "Level_9"}, "ocebm_level"),
                            ({"ocebm_level": "level 1"}, "ocebm_level"),
                            ({"publication_year": "2024"}, "publication_year"),
                            ({"doi": "not-a-doi"}, "doi"),
                            ({"is_guideline": "yes"}, "is_guideline")):
            with self.subTest(meta=meta):
                with self.assertRaises(HTTPException) as ctx:
                    _external_meta_from_body({"external_meta": meta})
                self.assertEqual(ctx.exception.status_code, 400)
                self.assertTrue(str(ctx.exception.detail).startswith(f"external_meta.{field}"))
        ok = _external_meta_from_body({"external_meta": {"ocebm_level": "Level_2", "publication_year": 2024,
                                                         "doi": "10.1000/xyz", "is_guideline": False}})
        self.assertEqual(ok["ocebm_level"], "Level_2")


if __name__ == "__main__":
    unittest.main()
