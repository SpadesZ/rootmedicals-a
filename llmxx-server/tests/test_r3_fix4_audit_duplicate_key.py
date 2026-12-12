# 模組定位: Round 3 Fix-4（審查 r3a L4）稽核鏈重複 key 的回歸測試。
# 主要責任: 一筆紀錄若有重複的 JSON key（"final_light":"green" 與 "final_light":"orange"），雜湊仍可能對得上，
#   但不同讀者會讀到不同值；verify_chain 必須把它當成壞行（reason=duplicate_key），兩份 audit_chain 都要。
# 輸入契約: 暫存 JSONL；合成稽核紀錄。
# 安全邊界: 不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
COPIES = {
    "llmxx-server": REPO_ROOT / "llmxx-server/server_app/infra/audit_chain.py",
    "ebm-rag": REPO_ROOT / "ebm-rag/rag_core/common/audit_chain.py",
}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(f"audit_chain_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DuplicateKeyTests(unittest.TestCase):
    def test_record_with_a_duplicate_key_fails_verification(self):
        for name, path in COPIES.items():
            with self.subTest(copy=name), tempfile.TemporaryDirectory() as tmp:
                chain = _load(name, path)
                log = Path(tmp) / "audit.jsonl"
                self.assertTrue(chain.append_chained({"event": "intake", "final_light": "orange"}, str(log)))
                self.assertTrue(chain.append_chained({"event": "intake", "final_light": "yellow"}, str(log)))
                self.assertTrue(chain.verify_chain(str(log))["ok"])
                first, second = log.read_text(encoding="utf-8").splitlines()
                # Same parsed value (last key wins), so the hash still matches; a first-value reader sees "green".
                tampered = '{"final_light":"green",' + first[1:]
                self.assertEqual(json.loads(tampered)["final_light"], "orange")
                log.write_text(tampered + "\n" + second + "\n", encoding="utf-8")
                result = chain.verify_chain(str(log))
                self.assertFalse(result["ok"], f"{name}: duplicate key accepted: {result}")
                self.assertEqual(result["first_bad_line"], 1)
                self.assertEqual(result["reason"], "duplicate_key")


if __name__ == "__main__":
    unittest.main()
