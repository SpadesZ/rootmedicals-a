# 模組定位: 醫師端交付包打包腳本與控制台的靜態契約測試（M4-1 移植 + Phase 0 對齊）。
# 主要責任: 鎖定 Build-ClientDelivery.ps1 拒絕 loopback/非 https endpoint、金鑰不進包、病歷 sidecar 不進包；
#           醫師端控制台只剩 Start Live RAG 一顆啟動鈕；VM 設定只放金鑰環境變數名稱。
# 呼叫來源: CI repo-deployment suite（python -m pytest tests）。
# 輸入契約: 只讀倉庫檔案；CI 沒有 PowerShell，所以以原始碼層級檢查，不執行腳本。
# 安全邊界: 不讀任何金鑰、不碰網路。
# 維護提醒: 改打包流程時先改這裡；腳本來源為 SpadesZ/rootmedicals-a fix/client-endpoint-and-stale-paths。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import json
import pathlib
import re
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
BUILD_SCRIPT = REPO_ROOT / "Build-ClientDelivery.ps1"
CLIENT_CONTROL = REPO_ROOT / "llmxx-client" / "RootMedicals-Control.ps1"
VM_CONFIG = REPO_ROOT / "llmxx-client" / "apps" / "thin-capture-client" / "config" / "default_config.vm.json"
UTF8_BOM = b"\xef\xbb\xbf"


class BuildClientDeliveryScriptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = BUILD_SCRIPT.read_bytes()
        cls.text = cls.raw.decode("utf-8-sig")

    def test_script_is_utf8_with_bom_for_windows_powershell_51(self):
        # 中文註解在無 BOM 時會被 PS 5.1 以 Big5 解讀而出現語法錯誤（見 HANDOFF_NOTES.md）。
        self.assertTrue(self.raw.startswith(UTF8_BOM))

    def test_loopback_endpoint_is_refused(self):
        self.assertIn("$uri.IsLoopback", self.text)

    def test_non_https_endpoint_is_refused_unless_explicitly_allowed(self):
        self.assertIn("[switch]$AllowInsecureHttp", self.text)
        self.assertRegex(self.text, r'\$uri\.Scheme -ne "https" -and -not \$AllowInsecureHttp\)\s*\{\s*\n\s*Fail ')

    def test_api_key_never_enters_the_package(self):
        self.assertIn("network.api_key_env_var", self.text)
        self.assertIn("[Environment]::GetEnvironmentVariable($apiKeyEnvVar)", self.text)
        self.assertNotRegex(self.text, r"X-API-Key\s*[:=]\s*\S")

    def test_runtime_phi_and_secrets_are_rechecked(self):
        self.assertIn('"current_icd_selection.json"', self.text)
        self.assertIn('".env*"', self.text)
        for excluded in ('"data"', '".venv"', '"diagnostics"', '"*.local.json"', '"*.db"'):
            with self.subTest(excluded=excluded):
                self.assertIn(excluded, self.text)

    def test_finished_zip_is_reopened_and_verified(self):
        self.assertIn("[System.IO.Compression.ZipFile]::OpenRead($ZipPath)", self.text)


class ClientControlPanelTests(unittest.TestCase):
    def test_only_live_rag_start_button_is_shown(self):
        text = CLIENT_CONTROL.read_bytes().decode("utf-8-sig")
        self.assertIn('$btnLive.Text = "Start Live RAG"', text)
        self.assertNotIn("$btnDemo", text)
        self.assertNotIn("$btnFixture", text)
        self.assertTrue(CLIENT_CONTROL.read_bytes().startswith(UTF8_BOM))


class VmClientConfigTests(unittest.TestCase):
    def test_vm_config_names_the_key_env_var_and_holds_no_key_value(self):
        network = json.loads(VM_CONFIG.read_text(encoding="utf-8"))["network"]
        self.assertRegex(network.get("api_key_env_var", ""), r"^[A-Z][A-Z0-9_]{2,63}$")
        for forbidden in ("api_key", "x_api_key", "apiKey"):
            self.assertNotIn(forbidden, network)

    def test_vm_config_endpoint_is_not_loopback(self):
        endpoint = json.loads(VM_CONFIG.read_text(encoding="utf-8"))["network"]["endpoint_url"]
        self.assertIsNone(re.match(r"^https?://(127\.|localhost|\[::1\])", endpoint))

    def test_vm_config_endpoint_is_https_and_not_the_dead_vm(self):
        # Round 2（審查 §8：REPORT §4.2 說 M4-1 已修，但 VM 設定仍指向已無機器的明文 http IP）。
        endpoint = json.loads(VM_CONFIG.read_text(encoding="utf-8"))["network"]["endpoint_url"]
        self.assertTrue(endpoint.startswith("https://"), endpoint)
        self.assertNotIn("34.81.209.251", endpoint)


if __name__ == "__main__":
    unittest.main()
