"""Round 3 Fix-3 regression (review NEW-5): launchers never read demo flags from the public /api/health.

模組定位: 靜態檢查 repo 內的 PowerShell / shell 啟動器（CI 沒有 PowerShell，無法實際執行 .ps1）。
主要責任: 公開 /api/health 只回 ok/status（M5-10），沒有 checks；任何從公開端點取 payload 再讀 checks 的寫法，
         在 -DemoFixture / -SyntheticFallback 時一定誤判成「模式未開」。這裡確認 Start-LLMXX-Server.ps1
         只從 /api/health/details 取 payload，公開端點只用 Test-Health 判斷在線。
"""

from __future__ import annotations

import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
PS1 = REPO_ROOT / "llmxx-server" / "scripts" / "Start-LLMXX-Server.ps1"


class LauncherHealthTests(unittest.TestCase):
    def test_payload_is_never_fetched_from_public_health(self):
        text = PS1.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"Get-HealthPayload\s+-Url\s+\$HealthUrl\b", text),
                          "mode flags must not be read from the public /api/health payload")
        self.assertRegex(text, r"Get-HealthPayload\s+-Url\s+\$HealthDetailsUrl\b")

    def test_key_problems_get_distinct_messages(self):
        text = PS1.read_text(encoding="utf-8")
        self.assertIn("Set LLMXX_SERVER_API_KEY", text)
        self.assertIn("rejected LLMXX_SERVER_API_KEY", text)


if __name__ == "__main__":
    unittest.main()
