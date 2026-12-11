# 檔案路徑: rootmedicals/ebm-rag/tests/test_r3_claim_high_grade_support.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: Round 3 Fix-3（審查 NEW-2）單元回歸：主張要被高等級 chunk「支持」，只有 topic 的意見也是主張。
# ----------------------------------------------------------------------------------------------------

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag_core.core4_ragging.evidence_gate import (  # noqa: E402
    EVIDENCE_HIGH, claim_specs, evidence_basis, high_grade_chunk_ids, summarize_claim_verification,
)

HI = {"chunk_id": "H", "six_s_level": "Summaries", "ocebm_level": "Level_1"}
LO = {"chunk_id": "L", "six_s_level": "Studies", "ocebm_level": "Level_4"}


def hits(comments, short="headline"):
    return {"short_comment": short, "rag_comments": comments}


class SupportGradeTests(unittest.TestCase):
    def test_padding_claim_is_not_high_grade_supported(self):
        h = hits([{"comment": "c", "sources": [{"chunk_id": "H"}, {"chunk_id": "L"}]}])
        specs = claim_specs(h)
        raw = {"status": "ok", "claims": [{"claim_index": 0, "support": "supported", "supporting_chunk_ids": ["L"]},
                                          {"claim_index": 1, "support": "supported", "supporting_chunk_ids": ["H"]}]}
        out = summarize_claim_verification(raw, specs, high_grade_chunk_ids([HI, LO]))
        self.assertEqual(out["verdict"], "pass")  # support itself is fine ...
        self.assertEqual(out["claims_without_high_grade_support"], [0])  # ... but only by low-grade evidence
        self.assertFalse(out["every_claim_supported_by_high_grade"])
        self.assertEqual(out["summary_supporting_chunk_ids"], ["H"])

    def test_out_of_scope_support_ids_are_not_kept(self):
        h = hits([{"comment": "c", "sources": [{"chunk_id": "L"}]}])
        raw = {"status": "ok", "claims": [{"claim_index": 0, "support": "supported", "supporting_chunk_ids": ["H"]},
                                          {"claim_index": 1, "support": "supported", "supporting_chunk_ids": ["L"]}]}
        out = summarize_claim_verification(raw, claim_specs(h), {"H"})
        self.assertEqual(out["claim_supporting_chunk_ids"][0], [])
        self.assertEqual(out["verdict"], "fail")

    def test_topic_only_comment_counts_as_claim_in_basis(self):
        h = hits([{"comment": "c", "sources": [{"chunk_id": "H"}]},
                  {"topic": "montelukast works", "comment": "", "sources": [{"chunk_id": "L"}]}])
        basis = evidence_basis([HI, LO], h)
        self.assertNotEqual(basis["status"], EVIDENCE_HIGH)
        self.assertEqual(basis["claims_without_high_grade_evidence"], [1])


if __name__ == "__main__":
    unittest.main()
