# 模組定位: Fix 10 回歸測試（審查 r3f H-1、H-2、M-1、M-2、M-3，SAI 稽核 r6 H-1）：llmxx-server 的 OCR 替換表與 final gate。
# 主要責任:
#   1. M-3：server OCR 的固定文字替換表（LITERAL_REPLACEMENTS）每一列都不能加入或拿掉否定詞（用共用規則檔的否定詞
#      regex 數）；審查者的兩個探針不再被改成否定句；_recognize_region 回傳 OCR 原始文字，normalizations 的 from
#      是真的原文；閘門同時讀 OCR 原始文字與替換後的文字，取最嚴的結果。
#   2. 本機 final gate：否定清單後的真事件、部位＋血液、顏色／血塊／縮寫 → 橘燈；輸血中、欄位界線後的出血字、瘀青 → 黃燈；
#      換行是欄位界線（「過敏史：無\n輸血史：有」在 clinical_mapper 讀到換行前的原文）。
# 輸入契約: 全部合成資料；不連網、不呼叫模型；OCR 用假的 reader（不載入 EasyOCR）。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_fix9_od19_final_gate import HARD_CODE, REVIEW_CODE, final_gate  # noqa: E402
from server_app.contracts.schemas import FormalClientPayload  # noqa: E402
from server_app.core import clinical_safety, contraindication_rules as rules  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402
from server_app.ocr import server_ocr  # noqa: E402

ORANGE = (
    "No hematemesis or melena, active bleeding from the stoma",
    "denies melena or hematochezia, rectal bleeding today",
    "denies melena or hematochezia and ICH last week",
    "No hematuria and active rectal bleeding",
    "心悸。痰中有血液。",
    "心悸，大便中有血液兩天。",
    "心悸，大便呈鮮紅色三次。",
    "Palpitations. Passing clots per rectum since this morning.",
    "Palpitations. BRB PR x2 today.",
)
YELLOW = ("心悸，目前輸血中，Hb 7.1。", "昨日輸注紅血球 2U", "胸痛：無/血絲痰", "藥物過敏：無、潛血 3+", "外傷：無、瘀血多處",
          "大量瘀青", "尿液呈粉紅色")


def _negations(text: str) -> int:
    return len(rules._NEGATION_TRIGGER.findall(rules.normalize_text(text)))


def _payload(s: str, normalizations: dict | None = None) -> FormalClientPayload:
    return FormalClientPayload.model_validate({
        "schema_version": "llmxx-client-local-ocr.v0.1", "session_id": "fix10", "source": "test", "input_origin": "test",
        "patient_uid": "SYNTHETIC-0010", "icd10_code": "I48.91", "normalizations": normalizations or {},
        "soap": {"S": s, "O": "", "A": "Atrial fibrillation", "P": "Start apixaban 5 mg bid"}})


class LiteralReplacementTests(unittest.TestCase):
    def test_no_row_adds_or_removes_a_negation_word(self):
        for source, target in server_ocr.LITERAL_REPLACEMENTS.items():
            with self.subTest(source=source, target=target):
                self.assertEqual(_negations(source), _negations(target), f"{source!r} -> {target!r}")

    def test_reviewer_probes_are_not_turned_into_negations(self):
        for raw in ("Melena, i actire hleedirg from ulcer", "S: I chest pain since 2h", "u actire hleedirg",
                    "prefer DOAC if llu Contralnditatlo"):
            with self.subTest(raw=raw):
                cleaned = server_ocr._clean_text(raw, None)
                self.assertEqual(_negations(cleaned), _negations(raw), cleaned)
                self.assertNotIn("no ", cleaned.lower(), cleaned)

    def test_recognize_region_returns_the_raw_ocr_text(self):
        class FakeReader:
            def readtext(self, crop, detail=0, paragraph=False):
                return ["1 actire", "hleedirg today"]

        import numpy as np
        ocr = server_ocr._ServerOCR()
        ocr._reader = FakeReader()
        image = np.full((40, 200, 3), 255, dtype=np.uint8)
        with patch.object(server_ocr._ServerOCR, "_prepare_crop", lambda self, crop, field: crop):
            raw = ocr._recognize_region(image, server_ocr.Region("S", 0, 0, 200, 40, "test"))
        self.assertEqual(raw, "1 actire hleedirg today")

    def test_extract_fields_records_the_raw_text_as_from(self):
        with patch.object(server_ocr._ServerOCR, "_detect_regions",
                          lambda self, image, layout_regions=None: [server_ocr.Region("S", 0, 0, 10, 10, "test")]), \
                patch.object(server_ocr._ServerOCR, "_recognize_region", lambda self, image, region: "Melena? actire hleedirg"):
            parsed = server_ocr._ServerOCR().extract_fields(object(), layout_regions=[])
        self.assertEqual(parsed["fields"]["S"], "Melena? active bleeding")
        self.assertEqual(parsed["normalizations"]["S"][0]["from"], "Melena? actire hleedirg")

    def test_gate_also_reads_the_raw_ocr_text(self):
        # 原文「+ active bleeding」被 OCR 讀成某種字，替換後變成否定句：閘門讀 from 的原始文字，照樣橘燈。
        payload = _payload("No active bleeding from ulcer", {
            "S": [{"from": "+ active bleeding from ulcer", "to": "No active bleeding from ulcer",
                   "rule": "server_literal_replacements"}]})
        clinical = map_payload_to_clinical(payload)
        self.assertTrue(clinical.source_hard_contraindication)
        self.assertTrue(clinical_safety.patient_context_hard_contraindication(clinical))

    def test_raw_text_without_bleeding_changes_nothing(self):
        payload = _payload("nasal congestion", {"S": [{"from": "nasal block", "to": "nasal congestion",
                                                        "rule": "server_literal_replacements"}]})
        clinical = map_payload_to_clinical(payload)
        self.assertEqual(clinical.source_hard_contraindication, "")
        self.assertEqual(clinical.source_bleeding_review_word, "")


@patch.dict(os.environ, {"ROOTMEDICALS_ENV": "vm"})
class FinalGateTests(unittest.TestCase):
    def test_real_events_are_orange(self):
        for hx in ORANGE:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "orange", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(HARD_CODE, gate["reason_codes"])

    def test_review_words_are_yellow(self):
        for hx in YELLOW:
            with self.subTest(hx=hx):
                gate = final_gate(hx)
                self.assertEqual(gate["light_color"], "yellow", hx)
                self.assertFalse(gate["evidence_backed"])
                self.assertIn(REVIEW_CODE, gate["reason_codes"])

    def test_newline_is_a_field_boundary_in_the_mapper(self):
        clinical = map_payload_to_clinical(_payload("過敏史：無\n輸血史：有"))
        self.assertEqual(clinical.source_hard_contraindication, "")
        self.assertTrue(clinical.source_bleeding_review_word)
        clinical = map_payload_to_clinical(_payload("外傷：無\n吐血兩次"))
        self.assertTrue(clinical.source_hard_contraindication)


if __name__ == "__main__":
    unittest.main()
