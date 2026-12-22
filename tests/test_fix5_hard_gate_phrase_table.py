"""Fix 5 (review r3b H-2, SAI audit r2 H-1): the INV-M1 bleeding phrase table, across both services.

模組定位: 跨服務回歸測試與「表只能變長」的守衛。
主要責任:
  1. tests/fixtures/hard_gate_bleeding_phrases.tsv：id 不重複、列數不少於釘選數、baseline 釘選的每一列都還在且沒被改。
  2. 每一列都走完整條路：llmxx 請求 → ebm-rag 真的 /rag/check 路由（假的檢索／生成／驗證器）→ llmxx final gate；
     兩個服務都是橘燈、evidence_backed=False（模型與檢索都說綠燈也一樣）。
輸入契約: 全部合成資料；不連網、不呼叫真實 LLM。
"""

from __future__ import annotations

import collections
import pathlib
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (REPO_ROOT / "tests", REPO_ROOT / "tests" / "fixtures"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
import hard_gate_table  # noqa: E402
import test_r3_clinician_source_gates as G  # noqa: E402  (sets up the three services and the fakes)
from test_r3_fix4_contraindication_cross_service import af_case  # noqa: E402


class TableOnlyGrowsTests(unittest.TestCase):
    def test_ids_are_unique(self):
        ids = [row[0] for row in hard_gate_table.raw_rows()]
        duplicates = [item for item, count in collections.Counter(ids).items() if count > 1]
        self.assertEqual(duplicates, [])

    def test_every_pinned_row_is_still_present_and_unchanged(self):
        current = {row_id: hard_gate_table.row_hash(row_id, lang, phrase)
                   for row_id, lang, phrase, _note in hard_gate_table.raw_rows()}
        pinned = hard_gate_table.baseline()
        self.assertGreaterEqual(len(pinned), 277, "the baseline itself may only grow (89 in fix 5, 128 in fix 6, 224 in fix 7, 249 in fix 9, 277 in fix 10)")
        for digest, row_id in pinned:
            with self.subTest(row=row_id):
                self.assertIn(row_id, current, f"{row_id} was removed from the table")
                self.assertEqual(current[row_id], digest, f"{row_id} was edited; add a new row instead")
        self.assertGreaterEqual(len(current), len(pinned))


class CrossServiceTableTests(unittest.TestCase):
    def test_every_row_is_orange_in_both_services(self):
        for row_id, _lang, phrase, _note in hard_gate_table.rows():
            with self.subTest(row=row_id, phrase=phrase):
                rag, final = G.through_rag_check(af_case(phrase), G.AF_CHUNK, G.AF_GENERATION)
                self.assertEqual(rag["light_color"], "orange", f"ebm-rag {row_id} {phrase!r}")
                self.assertEqual(final["final_gate"]["light_color"], "orange", f"llmxx-server {row_id} {phrase!r}")
                self.assertFalse(final["final_gate"]["evidence_backed"])


if __name__ == "__main__":
    unittest.main()
