# 模組定位: Round 2 M5-2 / M5-7（審查 F2、F6）Medpilot 顯示條件的回歸測試。
# 主要責任: 鎖定 Medpilot 只在 ebm-rag 的結構化判斷全部通過時顯示臨床答案：
#   - evidence_sufficiency 不是 "sufficient"（或缺欄位）→ insufficient_evidence（M5-7 主要依據）。
#   - claim_verify 沒有 pass、或摘要句 short_comment 沒被驗證為 supported → insufficient_evidence（M5-2）。
#   - 審查 F6 列出的改寫（英文、中文）即使欄位說 sufficient 也 fail closed（regex 備援）。
# 輸入契約: 合成的 ebm-rag payload；只用凍結版也存在的 build_medpilot_response。
# ----------------------------------------------------------------------------------------------------

import copy
import sys
import unittest
from pathlib import Path

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

from app.medpilot import build_medpilot_response  # noqa: E402

BASE = {
    "status": "ok",
    "query_id": "query-r2",
    "short_comment": "Synthetic summary of the cited guideline.",
    "rag_comments": [{
        "topic": "Synthetic topic",
        "comment": "Synthetic guideline-backed statement.",
        "evidence_level": "Level_1",
        "grade": "Grade_A",
        "sources": [{"chunk_id": "SYNTH_MP:chunk:000001", "doi": "10.5555/synthetic.mp.1"}],
        "supporting_chunk_ids": ["SYNTH_MP:chunk:000001"],  # Round 3 Fix-3（審查 NEW-2）：ebm-rag 依驗證結果輸出 supporting_chunk_ids；Medpilot 的等級來自支持的 chunk。
    }],
    "short_comment_supporting_chunk_ids": ["SYNTH_MP:chunk:000001"],
    "warnings": [],
    "retrieval": {"chunks": [{"chunk_id": "SYNTH_MP:chunk:000001", "paper_id": "SYNTH_MP",
                              "doi": "10.5555/synthetic.mp.1", "payload": {"guideline_title": "Synthetic"}}]},
    "evidence_sufficiency": "sufficient",
    "claim_verify": {"verdict": "pass"},
    "short_comment_claim_support": "supported",
}


def payload(**changes):
    out = copy.deepcopy(BASE)
    for key, value in changes.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = value
    return out


class MedpilotStructuredGateTests(unittest.TestCase):
    def test_baseline_answer_is_shown(self):
        self.assertEqual(build_medpilot_response(payload())["status"], "ok")

    def test_structured_insufficiency_fails_closed(self):
        for value in ("limited", "insufficient", "none", None):
            with self.subTest(value=value):
                result = build_medpilot_response(payload(evidence_sufficiency=value))
                self.assertEqual(result["status"], "insufficient_evidence")
                self.assertEqual(result["sections"], [])

    def test_unverified_claims_fail_closed(self):
        for claim in ({"verdict": "fail"}, {"verdict": "error"}, None):
            with self.subTest(claim=claim):
                result = build_medpilot_response(payload(claim_verify=claim))
                self.assertEqual(result["status"], "insufficient_evidence")

    def test_f2_unverified_or_contradicted_summary_is_not_displayed(self):
        for support in ("contradicted", "unsupported", None):
            with self.subTest(support=support):
                result = build_medpilot_response(payload(short_comment_claim_support=support))
                self.assertEqual(result["status"], "insufficient_evidence")
                self.assertNotIn("Synthetic summary", result["answer"])

    def test_f6_audit_paraphrases_fail_closed(self):
        for text in ("There is little direct evidence for this plan.",
                     "Only limited direct evidence addresses this plan.",
                     "Direct evidence is scarce for this plan.",
                     "Evidence directly addressing this is lacking.",
                     "Direct data are insufficient for this plan.",
                     "No randomized trials have examined this plan.",
                     "證據不足以支持此處置。",
                     "目前沒有相關的隨機對照試驗。"):
            with self.subTest(text=text):
                body = payload()
                body["rag_comments"][0]["comment"] = text
                self.assertEqual(build_medpilot_response(body)["status"], "insufficient_evidence")


if __name__ == "__main__":
    unittest.main()
