# 模組定位: Round 3 Fix-3 回歸測試（審查 NEW-6，M4-4「拒答原因」）：pipeline 自己產生的每個 warning code 都要在稽核裡有名字。
# 主要責任:
#   1. Round 2 Fix-2 新增的拒答／降級原因（summary_claim_missing、unverified_alternatives_withheld、
#      claim_not_supported_by_high_grade_evidence）寫進稽核 reason_codes，refusal_reason 指名它們，不只算進 unlisted_warning_count。
#   2. 掃描 rag_core/core4_ragging 原始碼裡所有 "code": "..." 字面值（pipeline、traffic_light、icd_gate、
#      evidence_gate、model_output），每一個都必須在 query_audit.SYSTEM_REASON_CODES；之後新增 code 忘了登記會紅。
# 輸入契約: 全部是合成的 ebm_hits dict；不連網、不呼叫 LLM、不寫稽核檔。
# 維護提醒: 新增 pipeline warning code 時同步 SYSTEM_REASON_CODES（必要時也加進 _refusal_reason 的優先序）。
# 版本: v0.1（2026-12-12 Round 3 Fix-3 建立）
# ----------------------------------------------------------------------------------------------------

import pathlib
import re
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.common import query_audit  # noqa: E402

RAGGING_DIR = EBM_RAG_ROOT / "rag_core" / "core4_ragging"
# The audit-write failure response is produced when the audit itself cannot be written, so it never reaches an audit
# record; everything else the pipeline emits must be named.
NOT_AUDITED = {"audit_write_failed"}


def _record(codes, light="yellow"):
    return query_audit.build_query_audit_record(
        query_id="synthetic-q", ebm_hits={"status": "ok", "light_color": light,
                                          "warnings": [{"code": code, "message": "synthetic"} for code in codes]},
        llm_calls=[], latency_ms=1.0, retrieved_chunk_count=1, demo_synthetic_fallback=False, client_id="synthetic")


class AuditReasonCodeNamingTests(unittest.TestCase):
    def test_summary_claim_missing_is_named_as_the_refusal_reason(self):
        record = _record(["summary_claim_missing"])
        self.assertIn("summary_claim_missing", record["reason_codes"])
        self.assertEqual(record["refusal_reason"], "summary_claim_missing")
        self.assertEqual(record["unlisted_warning_count"], 0)

    def test_unverified_alternatives_withheld_is_named(self):
        record = _record(["unverified_alternatives_withheld"], light="green")
        self.assertIn("unverified_alternatives_withheld", record["reason_codes"])
        self.assertEqual(record["unlisted_warning_count"], 0)

    def test_high_grade_support_refusal_is_named(self):
        record = _record(["claim_not_supported_by_high_grade_evidence"])
        self.assertEqual(record["refusal_reason"], "claim_not_supported_by_high_grade_evidence")

    def test_every_pipeline_warning_code_is_listed_for_the_audit(self):
        emitted = set()
        for path in sorted(RAGGING_DIR.glob("*.py")):
            emitted |= set(re.findall(r'"code"\s*:\s*"([a-z0-9_]+)"', path.read_text(encoding="utf-8")))
        self.assertTrue({"summary_claim_missing", "contraindication_hard_gate"} <= emitted, "source scan found nothing")
        missing = sorted(emitted - NOT_AUDITED - set(query_audit.SYSTEM_REASON_CODES))
        self.assertEqual(missing, [], f"warning codes without an audit name: {missing}")


if __name__ == "__main__":
    unittest.main()
