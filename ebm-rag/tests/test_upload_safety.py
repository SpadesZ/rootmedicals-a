# 模組定位: M0-2 回歸測試 — 上傳檔名路徑穿越、paper_id 格式、大小上限、PDF 檔頭與目錄邊界。
# 主要責任: 直接驗證 upload_safety 純函式，並確認 main_rag.py 的 upload/delete/viewer/status 已接上這些檢查。
# 呼叫來源: pytest（不需 FastAPI；本機與 CI 皆可跑）。
# 輸入契約: 只在 tempfile 目錄內讀寫。
# 輸出契約: 任何能把檔案寫出上傳目錄或刪除上層目錄的輸入都必須被拒絕。
# 安全邊界: 不碰 ebm-rag/data。
# 維護提醒: 若放寬 PAPER_ID_PATTERN，需同步確認 delete 路由仍無法刪到 OUTPUT_DIR 以外。
# ----------------------------------------------------------------------------------------------------

import io
import os
import pathlib
import re
import sys
import tempfile
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.common.upload_safety import (  # noqa: E402
    UploadRejected,
    max_upload_bytes,
    paper_dir,
    resolve_inside,
    sanitize_pdf_filename,
    validate_paper_id,
    write_pdf_upload,
)


class FilenameTests(unittest.TestCase):
    def test_traversal_filenames_reduce_to_basename(self):
        cases = {
            "../../etc/cron.d/evil.pdf": "evil.pdf",
            "..\\..\\Windows\\evil.pdf": "evil.pdf",
            "/abs/path/report.pdf": "report.pdf",
            "C:\\Users\\x\\guide 2023 (final).PDF": "guide_2023_final.pdf",
            "....pdf": "upload.pdf",
            "..pdf": "upload.pdf",
            ".hidden.pdf": "hidden.pdf",
            "a\x00b.pdf": "ab.pdf",
            "指引.pdf": "upload.pdf",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                safe = sanitize_pdf_filename(raw)
                self.assertEqual(safe, expected)
                self.assertRegex(safe, r"^[A-Za-z0-9][A-Za-z0-9._-]*\.pdf$")

    def test_non_pdf_extension_rejected(self):
        for raw in ("x.exe", "x.pdf.exe", "", None, "pdf", "../x.pdf/"):
            with self.subTest(raw=raw), self.assertRaises(UploadRejected):
                sanitize_pdf_filename(raw)

    def test_long_filename_is_bounded(self):
        self.assertLessEqual(len(sanitize_pdf_filename("a" * 1000 + ".pdf")), 120)


class PaperIdTests(unittest.TestCase):
    def test_valid_ids(self):
        self.assertEqual(validate_paper_id("RM_ABCDEF12", generated=True), "RM_ABCDEF12")
        self.assertEqual(validate_paper_id("RM_AF_GUIDE_2023"), "RM_AF_GUIDE_2023")

    def test_invalid_ids(self):
        for value in ("..", ".", "", None, "RM_../x", "RM_A/B", "RM_A.B", "x", "RM_", "rm_ABC", "RM_" + "A" * 65):
            with self.subTest(value=value), self.assertRaises(UploadRejected):
                validate_paper_id(value)
        with self.assertRaises(UploadRejected):
            validate_paper_id("RM_AF_GUIDE_2023", generated=True)

    def test_paper_dir_stays_inside_output_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(paper_dir(tmp, "RM_ABCDEF12"), pathlib.Path(tmp).resolve() / "RM_ABCDEF12")
            with self.assertRaises(UploadRejected):
                paper_dir(tmp, "..")

    def test_resolve_inside_rejects_escape_and_symlink_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp) / "process"
            base.mkdir()
            for parts in (("..", "x.pdf"), ("/etc/passwd",), ("",)):
                with self.subTest(parts=parts), self.assertRaises(UploadRejected):
                    resolve_inside(base, *parts)
            outside = pathlib.Path(tmp) / "outside"
            outside.mkdir()
            os.symlink(outside, base / "link")
            with self.assertRaises(UploadRejected):
                resolve_inside(base, "link", "x.pdf")


class WriteUploadTests(unittest.TestCase):
    def test_writes_valid_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "a.pdf"
            data = b"%PDF-1.7\n" + b"x" * 5000
            self.assertEqual(write_pdf_upload(io.BytesIO(data), dest, 10_000), len(data))
            self.assertEqual(dest.read_bytes(), data)

    def test_rejects_non_pdf_magic_without_creating_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "a.pdf"
            with self.assertRaises(UploadRejected) as ctx:
                write_pdf_upload(io.BytesIO(b"MZ\x90\x00 not a pdf"), dest, 10_000)
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertFalse(dest.exists())

    def test_rejects_oversize_and_removes_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "a.pdf"
            with self.assertRaises(UploadRejected) as ctx:
                write_pdf_upload(io.BytesIO(b"%PDF-" + b"x" * (3 * 1024 * 1024)), dest, 1024 * 1024)
            self.assertEqual(ctx.exception.status_code, 413)
            self.assertFalse(dest.exists())

    def test_never_overwrites_or_follows_existing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = pathlib.Path(tmp) / "victim.txt"
            target.write_text("keep")
            link = pathlib.Path(tmp) / "a.pdf"
            os.symlink(target, link)
            with self.assertRaises(OSError):
                write_pdf_upload(io.BytesIO(b"%PDF-1.4"), link, 10_000)
            self.assertEqual(target.read_text(), "keep")

    def test_max_upload_bytes_env(self):
        self.assertEqual(max_upload_bytes({}), 50 * 1024 * 1024)
        self.assertEqual(max_upload_bytes({"EBM_RAG_MAX_UPLOAD_MB": "5"}), 5 * 1024 * 1024)
        self.assertEqual(max_upload_bytes({"EBM_RAG_MAX_UPLOAD_MB": "junk"}), 50 * 1024 * 1024)
        self.assertEqual(max_upload_bytes({"EBM_RAG_MAX_UPLOAD_MB": "-1"}), 50 * 1024 * 1024)
        self.assertEqual(max_upload_bytes({"EBM_RAG_MAX_UPLOAD_MB": "99999"}), 500 * 1024 * 1024)


class MainRagWiringTests(unittest.TestCase):
    """main_rag.py needs FastAPI/OCR stacks to import, so its wiring is checked at source level."""

    @classmethod
    def setUpClass(cls):
        cls.source = (EBM_RAG_ROOT / "main_rag.py").read_text(encoding="utf-8")

    def _function_source(self, name):
        match = re.search(rf"async def {name}\(.*?(?=\n@app\.|\n# =====|\Z)", self.source, re.S)
        self.assertIsNotNone(match, name)
        return match.group(0)

    def test_upload_never_joins_raw_filename(self):
        body = self._function_source("upload_medical_pdf")
        self.assertNotIn("os.path.join(save_dir, original_filename)", body)
        self.assertNotIn("file.filename)", body.replace("sanitize_pdf_filename(file.filename)", ""))
        for required in ("sanitize_pdf_filename(", "validate_paper_id(", "resolve_inside(", "write_pdf_upload(", "max_upload_bytes()"):
            self.assertIn(required, body)

    def test_path_param_routes_validate_paper_id(self):
        for name in ("delete_paper", "get_paper_extraction_details", "get_pipeline_status"):
            with self.subTest(route=name):
                body = self._function_source(name)
                self.assertIn("paper_dir(OUTPUT_DIR, paper_id)", body)
                self.assertNotIn("os.path.join(OUTPUT_DIR, paper_id)", body)


if __name__ == "__main__":
    unittest.main()
