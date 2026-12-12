"""Round 3 Fix-3 regression (review NEW-3): known-CVE dependencies of the OCR / image path are not shipped.

模組定位: 部署設定掃描測試。
主要責任:
  1. 三個服務的 Dockerfile 都用 python:3.12-slim（Pillow 13 需要 Python >= 3.11；3.10 映像只能裝到有 CVE 的 12.x）。
  2. llmxx-server（解析客戶端截圖）與 ebm-rag 的 requirements 有 Pillow>=13.0.0、filelock>=4.3.0 下限；CI 依賴同樣有 Pillow 下限。
  3. CI 不再用 3.10 跑測試或 pip-audit（3.10 解析出來的就是有 CVE 的版本，報告會失真）。
輸入契約: 只讀 repo 內檔案；不連網。
維護提醒: 版本下限是依 CI pip-audit（Round 2 run 48801304184 / 48820009286）的 Fix Versions 欄；之後若有新 CVE，改下限並更新這裡。
版本: v0.1（2026-12-12 建立）
"""

from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCKERFILES = ("llmxx-server/Dockerfile", "ebm-rag/Dockerfile.rag", "llmebm/Dockerfile", "llmebm/Dockerfile.scanner")


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def floor(requirements: str, package: str) -> tuple[int, ...] | None:
    """The >= lower bound declared for package, or None when the file has no lower bound for it."""
    for raw in (ROOT / requirements).read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        match = re.match(rf"(?i)^{re.escape(package)}(\[[^\]]*\])?\s*>=\s*([0-9][0-9.]*)", line)
        if match:
            return _version(match.group(2))
    return None


class DependencyFloorTests(unittest.TestCase):
    def test_service_images_use_python_312(self):
        for path in DOCKERFILES:
            bases = re.findall(r"(?m)^FROM\s+(\S+)", (ROOT / path).read_text(encoding="utf-8"))
            self.assertEqual(bases, ["python:3.12-slim"], path)

    def test_pillow_and_filelock_have_patched_lower_bounds(self):
        for requirements in ("llmxx-server/requirements.txt", "ebm-rag/requirements.txt"):
            self.assertGreaterEqual(floor(requirements, "Pillow") or (0,), (13, 0, 0), requirements)
            self.assertGreaterEqual(floor(requirements, "filelock") or (0,), (4, 3, 0), requirements)
        self.assertGreaterEqual(floor("requirements-ci.txt", "Pillow") or (0,), (13, 0, 0))

    def test_ci_does_not_resolve_dependencies_on_python_310(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertNotRegex(workflow, r"python(-version)?:\s*\[?[^\n]*[\"']3\.10[\"']")


if __name__ == "__main__":
    unittest.main()
