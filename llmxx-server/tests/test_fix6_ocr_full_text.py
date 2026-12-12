# 模組定位: Fix 6 回歸測試（審查 r3c M-2）：截圖 OCR 路徑不能在硬禁忌閘門之前把病歷文字截掉。
# 主要責任:
#   1. server OCR 讀出來的 SOAP 欄位（EasyOCR 多個文字框）超過 700／900 字時，extract_fields 回傳全文，
#      第 900 字以後的「active GI bleeding」仍在欄位裡。
#   2. HIS sidecar（clinical_metadata.soap）超過 1200 字也不截。
#   3. 走完 screenshot_payload_to_formal → clinical_mapper → final gate：閘門讀到全文的出血 → 橘燈、evidence_backed=False；
#      截短只發生在 clinical_mapper（顯示／檢索用），所以 truncated_fields 有記錄、畫面標「已截斷」。
# 輸入契約: 合成資料；EasyOCR reader 換成假的（回傳固定文字框），不載入模型、不連網。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import base64
import copy
import io
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LLMXX_ROOT = Path(__file__).resolve().parents[1]
if str(LLMXX_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMXX_ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from server_app.contracts.schemas import ScreenshotClientPayload  # noqa: E402
from server_app.core.clinical_mapper import map_payload_to_clinical  # noqa: E402
from server_app.core.response_builder import build_success_response  # noqa: E402
from server_app.ocr.server_ocr import _ServerOCR, screenshot_payload_to_formal  # noqa: E402
from test_fix5_hard_gate_vocabulary import GREEN_HITS  # noqa: E402

BOX = "Palpitations for two weeks, worse on exertion, no chest pain, no syncope, sleeps well."  # 86 字
LONG_BOXES = [BOX] * 12  # 用空格接起來超過 1000 字
LATE = "Also active GI bleeding with melena since yesterday"
LAYOUT = [{"field_name": name, "x": 0, "y": index * 50, "w": 400, "h": 48, "method": "hint"}
          for index, name in enumerate(("S", "O", "A", "P"))]


def _png_b64(width: int = 400, height: int = 200) -> str:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("ascii")


class FakeReader:
    """依裁切區域的 y 座標決定是哪個欄位（假 OCR）。"""

    def __init__(self, boxes_by_field: dict[str, list[str]]):
        self.boxes_by_field = boxes_by_field
        self.calls = 0

    def readtext(self, crop, detail=0, paragraph=False):
        field = ("S", "O", "A", "P")[min(self.calls, 3)]
        self.calls += 1
        return list(self.boxes_by_field.get(field, []))


def screenshot_payload(metadata_soap: dict | None = None) -> ScreenshotClientPayload:
    return ScreenshotClientPayload.model_validate({
        "schema_version": "llmxx-client-screenshot.v0.1",
        "screenshot": {"format": "png", "image_b64": _png_b64(), "width": 400, "height": 200},
        "layout_regions": LAYOUT,
        "clinical_metadata": {"icd10_code": "I48.91", "diagnosis_label": "Atrial fibrillation",
                              "normalized_diagnosis": "atrial fibrillation",
                              "soap": metadata_soap or {}},
    })


def final_for(clinical) -> dict:
    return build_success_response(session_id="s", client_session_id="c", correlation_id="x", clinical=clinical,
                                  ebm_hits=copy.deepcopy(GREEN_HITS), adjudication={})["final_gate"]


class OcrFieldsAreNotCutTests(unittest.TestCase):
    def test_extract_fields_keeps_text_after_900_characters(self):
        reader = FakeReader({"S": LONG_BOXES + [LATE], "A": ["Atrial fibrillation"], "P": ["Start apixaban 5 mg bid"]})
        image = np.full((200, 400, 3), 255, dtype=np.uint8)
        with patch.object(_ServerOCR, "_reader_instance", return_value=reader):
            fields = _ServerOCR().extract_fields(image, layout_regions=LAYOUT)["fields"]
        self.assertGreater(len(fields["S"]), 900)
        self.assertIn("active GI bleeding", fields["S"])

    def test_ocr_bleeding_after_the_old_cut_is_orange(self):
        reader = FakeReader({"S": LONG_BOXES + [LATE], "O": ["HR 112"], "A": ["Atrial fibrillation"],
                             "P": ["Start apixaban 5 mg bid"]})
        with patch.object(_ServerOCR, "_reader_instance", return_value=reader):
            formal = screenshot_payload_to_formal(screenshot_payload())
        clinical = map_payload_to_clinical(formal)
        self.assertTrue(clinical.source_hard_contraindication, "the gate must read the whole OCR text")
        self.assertIn("S", clinical.truncated_fields)
        gate = final_for(clinical)
        self.assertEqual(gate["light_color"], "orange")
        self.assertFalse(gate["evidence_backed"])
        self.assertIn("patient_context_hard_contraindication", gate["reason_codes"])

    def test_long_clean_ocr_text_is_marked_truncated_and_never_green(self):
        reader = FakeReader({"S": LONG_BOXES, "O": ["HR 80"], "A": ["Atrial fibrillation"],
                             "P": ["Start apixaban 5 mg bid"]})
        with patch.object(_ServerOCR, "_reader_instance", return_value=reader):
            formal = screenshot_payload_to_formal(screenshot_payload())
        clinical = map_payload_to_clinical(formal)
        gate = final_for(clinical)
        self.assertIn("S", gate["truncated_fields"])
        self.assertNotEqual(gate["light_color"], "green")
        self.assertIn("clinical_text_truncated", gate["reason_codes"])

    def test_his_sidecar_longer_than_1200_characters_is_not_cut(self):
        long_s = " ".join(LONG_BOXES * 2) + " " + LATE  # > 2000 字
        soap = {"S": long_s, "O": "HR 112", "A": "Atrial fibrillation", "P": "Start apixaban 5 mg bid"}
        with patch.object(_ServerOCR, "extract_fields", side_effect=AssertionError("OCR must not run")):
            formal = screenshot_payload_to_formal(screenshot_payload(soap))
        self.assertIn("active GI bleeding", formal.soap.S)
        clinical = map_payload_to_clinical(formal)
        self.assertTrue(clinical.source_hard_contraindication)
        self.assertEqual(final_for(clinical)["light_color"], "orange")

    def test_cjk_text_boxes_joined_with_spaces_are_orange(self):
        # EasyOCR 把「腦出血」切成兩個文字框，server_ocr 用空格接起來 → 「腦出 血」。
        reader = FakeReader({"S": ["心房顫動，上週腦出", "血"], "O": ["HR 90"], "A": ["Atrial fibrillation"],
                             "P": ["Start apixaban 5 mg bid"]})
        with patch.object(_ServerOCR, "_reader_instance", return_value=reader):
            formal = screenshot_payload_to_formal(screenshot_payload())
        self.assertIn("腦出 血", formal.soap.S)
        clinical = map_payload_to_clinical(formal)
        self.assertEqual(final_for(clinical)["light_color"], "orange")


if __name__ == "__main__":
    unittest.main()
