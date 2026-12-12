# 模組定位: Fix 7 文件回歸測試（SAI 稽核 r4 M-2）：README 與 UX 文件不能說程式沒做到的事。
# 主要責任:
#   1. 出現「臨床驗證」的那一行一定要同時寫「不是臨床驗證」（PB-07、第 11 節第 7 點：G11 臨床醫師參與的評估完成前，
#      不得對外宣稱臨床效果；Track 1 與片語表都是合成資料的工程驗證）。
#   2. 不寫醫師端「LocalOCR」：OCR 在 llmxx-server 執行，thin-capture client 只截圖與送出
#      （llmxx-client/apps/thin-capture-client/src/llmxx_client_thin_capture/capture.py 開頭「不讀文字、不做 OCR」）。
#   3. 不保證「防止幻覺」：系統用證據閘門降低沒根據的回答，不能保證沒有。
# 輸入契約: 只讀 repo 裡的檔案；不啟動服務。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs/commercial-grade/UX_TASKS.md",
    REPO_ROOT / "docs/commercial-grade/UX_BENCHMARK.md",
)
NOT_CLINICAL = ("不是臨床驗證", "非臨床驗證")


def _lines():
    for path in DOCS:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            yield f"{path.relative_to(REPO_ROOT)}:{number}", line


class ReadmeClaimTests(unittest.TestCase):
    def test_clinical_validation_is_never_claimed(self):
        bad = [where for where, line in _lines()
               if "臨床驗證" in line and not any(phrase in line for phrase in NOT_CLINICAL)]
        self.assertEqual(bad, [], "「臨床驗證」要寫成「不是臨床驗證」（PB-07）")

    def test_ocr_is_not_described_as_running_on_the_doctor_side(self):
        bad = [where for where, line in _lines() if re.search(r"local\s*ocr", line, re.IGNORECASE)]
        self.assertEqual(bad, [], "OCR 在 llmxx-server 執行，醫師端只截圖")

    def test_no_guarantee_against_hallucination(self):
        bad = [where for where, line in _lines() if re.search(r"防止[^，。；]{0,8}幻覺", line)]
        self.assertEqual(bad, [], "證據閘門不能保證沒有幻覺")


if __name__ == "__main__":
    unittest.main()
