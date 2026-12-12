# 模組定位: Medpilot「請注意」區只顯示醫師需要處理的提醒（Round 3 Fix-3，UX 基準 P1：警示疲勞）。
# 主要責任: 自由問答本來就沒有 ICD-10 碼，ebm-rag 每次都附 icd_missing；那不是醫師要處理的事，不顯示。
#          安全提醒（禁忌、低等級證據）照樣顯示，而且排在最前面。
# 呼叫來源: 開發者本機 unittest discover 與 CI。
# 輸入契約: 合成的 ebm_hits payload（沿用 test_medpilot_contract.evidence_payload）；不呼叫外部 LLM。
# 安全邊界: 只拿掉一則「這裡正常」的提示；不改任何燈號、等級或驗證規則。
# 版本: v0.1（2026-12-12 Round 3 Fix-3 建立）
# ----------------------------------------------------------------------------------------------------

import sys
import unittest
from pathlib import Path

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
TESTS_DIR = Path(__file__).resolve().parent
for path in (LLMEBM_ROOT, TESTS_DIR):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from app.medpilot import build_medpilot_response  # noqa: E402
from test_medpilot_contract import evidence_payload  # noqa: E402


class MedpilotWarningNoiseTests(unittest.TestCase):
    def test_free_text_answer_does_not_warn_that_icd_is_missing(self):
        result = build_medpilot_response(evidence_payload())
        self.assertEqual(result["kind"], "evidence_answer")
        codes = [warning["code"] for warning in result["warnings"]]
        self.assertNotIn("icd_missing", codes)
        self.assertFalse(any("ICD-10" in warning["message"] for warning in result["warnings"]), result["warnings"])

    def test_safety_warnings_still_show_next_to_the_free_text_note(self):
        payload = evidence_payload()
        payload["warnings"] = [
            {"code": "icd_missing", "message": "x"},
            {"code": "contraindication_caution_detected", "message": "x"},
        ]
        codes = [warning["code"] for warning in build_medpilot_response(payload)["warnings"]]
        self.assertIn("contraindication_caution_detected", codes)
        self.assertNotIn("icd_missing", codes)


if __name__ == "__main__":
    unittest.main()
