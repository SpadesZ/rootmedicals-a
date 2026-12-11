# 模組定位: M4-2 / M4-3 燈號只看被引用證據、claim_verify 進 production 路徑的回歸測試。
# 主要責任: 以假 LLM（AsyncMock）跑 pipeline.run_query 的 production 路徑，鎖定：
#   - 缺 llmaaj_score 不再由模型自報燈號反推；模型燈號/分數只當上限。
#   - 證據等級只算被引用的 retrieval chunk；沒有有效引用 → 黃燈 no_cited_evidence。
#   - 主張驗證不通過、驗證器未設定或丟例外 → 不綠（fail closed）。
#   - 模型自稱缺直接證據 → 不綠；沒附來源的意見 → 拒絕（not_evaluable）或不輸出。
# 輸入契約: 全部是明顯合成的資料（SYNTH 開頭的 id、10.5555 測試 DOI），不含真實病患資料。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫資料庫（save_retrieval_log 與稽核寫入都被替換）。
# Round 2 更新: 假驗證器改由 _scripted_verifier 依真正的 claim payload 回填 supporting_chunk_ids 與摘要句列
#   （M5-2 / M5-3 新契約）；各測試原本要鎖定的燈號行為不變。
# ----------------------------------------------------------------------------------------------------

import asyncio
import copy
import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import pipeline
from rag_core.core4_ragging.evidence_gate import claim_specs, evidence_basis, summarize_claim_verification
from rag_core.core4_ragging.traffic_light import apply_traffic_light

HIGH = {"chunk_id": "SYNTH_AR:chunk:000001", "paper_id": "SYNTH_AR", "doi": "10.5555/synthetic.ar.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "text": "Synthetic guideline passage A."}
LOW = {"chunk_id": "SYNTH_AR:chunk:000002", "paper_id": "SYNTH_AR", "doi": "10.5555/synthetic.ar.2",
       "six_s_level": "Studies", "ocebm_level": "Level_4", "text": "Synthetic case series passage B."}
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "icd10_code": "J30.9",
        "tx": "synthetic intranasal spray", "hx": "synthetic history"}


def generated(light="green", score=95, refs=("C1",), comment="Synthetic claim supported by the cited passage."):
    hits = {
        "light_color": light,
        "short_comment": "Synthetic summary.",
        "evidence_sufficiency": "sufficient",  # Round 2 M5-7: required structured field
        "rag_comments": [{
            "topic": "synthetic topic",
            "comment": comment,
            "evidence_level": "Level_1",
            "grade": "Grade_A",
            "sources": [{"chunk_id": ref} for ref in refs],
        }],
        "alternatives": [],
        "warnings": [],
    }
    if score is not None:
        hits["llmaaj_score"] = score
    return hits


def verified(*labels, status="ok", summary="supported", **extra):
    """Scripted verifier result for the comment claims, in claim_index order.

    Round 2 (M5-2 / M5-3, audit F2 / F8): the verifier now also checks the short_comment summary claim and a
    "supported" row must name supporting_chunk_ids inside that claim's own citations. The fake below fills
    those in from the real claim payload (evidence_gate.claim_specs) so each test still states only the
    comment labels it is about; pass summary=... to script the summary row.
    """
    return {"status": status, "_labels": list(labels), "_summary": summary, **extra}


def _scripted_verifier(claim_result):
    async def fake(payload):
        if not isinstance(claim_result, dict) or "_labels" not in claim_result:
            return claim_result
        specs = claim_specs(payload.get("ebm_hits") or {})
        labels = list(claim_result["_labels"])
        rows = []
        for spec in specs:
            if spec["kind"] == "summary":
                label = claim_result["_summary"]
            elif labels:
                label = labels.pop(0)
            else:
                continue
            row = {"claim_index": spec["claim_index"], "support": label}
            if label == "supported":
                row["supporting_chunk_ids"] = list(spec["cited_chunk_ids"])
            rows.append(row)
        out = {k: v for k, v in claim_result.items() if not k.startswith("_")}
        out["claims"] = rows
        return out
    return fake


def run(generation, claim_result=None, chunks=(HIGH, LOW), claim_side_effect=None):
    claim_mock = AsyncMock(side_effect=claim_side_effect or _scripted_verifier(claim_result))
    with (
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(c) for c in chunks]})),
        patch.object(pipeline, "summarize_chunk_quality", return_value={"query_safe": True}),
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate",
              new=AsyncMock(return_value={"status": "ok", "ebm_hits": copy.deepcopy(generation)})),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=claim_mock),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(pipeline, "record_query_audit", create=True),
    ):
        result = asyncio.run(pipeline.run_query("synthetic allergic rhinitis query", dict(CASE)))
    return result, claim_mock


def codes(result):
    return {w.get("code") for w in result.get("warnings", []) if isinstance(w, dict)}


class CitedEvidenceLightTests(unittest.TestCase):
    def test_baseline_green_requires_cited_high_grade_and_verified_claims(self):
        result, claim_mock = run(generated(), verified("supported"))
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["light_color"], "green")
        self.assertEqual(result["evidence_basis"]["status"], "cited_high_grade")
        self.assertEqual(result["evidence_basis"]["cited_chunk_ids"], [HIGH["chunk_id"]])
        self.assertEqual(result["claim_verify"]["verdict"], "pass")
        self.assertEqual(result["rag_comments"][0]["claim_support"], "supported")
        claim_mock.assert_awaited_once()

    def test_uncited_high_grade_retrieval_does_not_make_green(self):
        # 舊行為：只要任一檢索結果是高等級就綠；現在只引用低等級 chunk → 黃。
        result, _ = run(generated(refs=("C2",)), verified("supported"))
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["evidence_basis"]["status"], "cited_low_grade")
        self.assertIn("low_evidence_downgrade", codes(result))

    def test_no_cited_evidence_is_explicit_yellow(self):
        hits = generated()
        hits["rag_comments"] = []
        result, claim_mock = run(hits, None)
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["evidence_basis"]["status"], "no_cited_evidence")
        self.assertIn("no_cited_evidence", codes(result))
        self.assertEqual(result["claim_verify"]["verdict"], "not_applicable")
        claim_mock.assert_not_awaited()

    def test_missing_score_is_not_inferred_from_self_reported_light(self):
        result, _ = run(generated(score=None), verified("supported"))
        self.assertEqual(result["light_color"], "yellow")
        self.assertIsNone(result["llmaaj_score"])
        self.assertIn("llmaaj_score_missing", codes(result))
        self.assertNotIn("llmaaj_score_inferred", codes(result))

    def test_high_self_score_does_not_upgrade_model_yellow(self):
        result, _ = run(generated(light="yellow", score=97), verified("supported"))
        self.assertEqual(result["light_color"], "yellow")

    def test_self_reported_source_grade_is_ignored(self):
        hits = generated(refs=("C2",))
        hits["rag_comments"][0]["sources"][0].update({"six_s_level": "Syntheses", "ocebm_level": "Level_1"})
        result, _ = run(hits, verified("supported"))
        self.assertEqual(result["light_color"], "yellow")

    def test_unknown_cited_chunk_is_not_evidence(self):
        ebm = {"light_color": "green", "warnings": [],
               "rag_comments": [{"comment": "x", "sources": [{"chunk_id": "SYNTH_AR:chunk:000099"}]}]}
        out = apply_traffic_light([dict(HIGH)], ebm, dict(CASE))
        self.assertEqual(out["light_color"], "yellow")
        self.assertEqual(out["evidence_basis"]["status"], "no_cited_evidence")

    def test_demo_promotion_also_requires_cited_high_grade(self):
        ebm = {"light_color": "yellow", "warnings": [], "icd_gate": {"status": "pass"},
               "evidence_basis": {"status": "cited_low_grade"},
               "rag_comments": [{"comment": "x", "sources": [{"chunk_id": LOW["chunk_id"]}]}]}
        out = pipeline._promote_demo_verifier_pass_to_green(ebm, {"verdict": "pass", "score": 95, "hard_fail_reasons": []})
        self.assertEqual(out["light_color"], "yellow")

    def test_evidence_basis_counts_only_retrieved_citations(self):
        basis = evidence_basis([HIGH, LOW], {"rag_comments": [{"sources": [{"chunk_id": LOW["chunk_id"]}, {"chunk_id": "nope"}]}]})
        self.assertEqual(basis["cited_chunk_ids"], [LOW["chunk_id"]])
        self.assertEqual(basis["uncited_retrieved_count"], 1)


class ProductionClaimGateTests(unittest.TestCase):
    def test_unsupported_claim_blocks_green_even_if_aggregate_says_otherwise(self):
        result, _ = run(generated(), verified("partially_supported", summary="partially_supported",
                                                  overall_claim_support=1.0, unsupported_claim_count=0))
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["claim_verify"]["verdict"], "fail")
        self.assertEqual(result["claim_verify"]["overall_claim_support"], 0.0)
        self.assertIn("claim_verification_failed", codes(result))

    def test_contradicted_claim_blocks_green(self):
        result, _ = run(generated(), verified("contradicted"))
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["claim_verify"]["contradiction_count"], 1)

    def test_unconfigured_verifier_fails_closed(self):
        result, _ = run(generated(), {"status": "unconfigured", "error": "no binding", "claims": []})
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["claim_verify"]["verdict"], "error")
        self.assertIn("claim_verifier_unavailable", codes(result))

    def test_verifier_exception_fails_closed(self):
        result, _ = run(generated(), claim_side_effect=RuntimeError("provider down"))
        self.assertEqual(result["light_color"], "yellow")
        self.assertEqual(result["claim_verify"]["verdict"], "error")
        self.assertNotIn("provider down", str(result["claim_verify"]))

    def test_model_reporting_lacking_direct_evidence_is_not_green(self):
        result, _ = run(generated(comment="Direct evidence is lacking for this synthetic plan."), verified("supported"))
        self.assertEqual(result["light_color"], "yellow")
        self.assertIn("model_reports_lacking_direct_evidence", codes(result))

    def test_comment_without_source_is_refused(self):
        result, claim_mock = run(generated(refs=()), verified("supported"))
        self.assertEqual(result["status"], "not_evaluable")
        self.assertNotEqual(result["light_color"], "green")
        self.assertIn("ebm_hits_validation_failed", codes(result))
        claim_mock.assert_not_awaited()

    def test_unverified_alternatives_are_withheld(self):
        # Round 2 Fix-2（審查 N6）：以前「有來源」的 alternative 會留下來，但它從未經主張驗證，卻跟著綠燈輸出。
        # 這個測試原本鎖住「留 1 條」的行為；現在有來源也不輸出，數量記在 warning。
        hits = generated()
        hits["alternatives"] = ["Synthetic unsourced suggestion.",
                                {"text": "Synthetic sourced suggestion.", "sources": [{"chunk_id": HIGH["chunk_id"]}]}]
        result, _ = run(hits, verified("supported"))
        self.assertEqual(result["alternatives"], [])
        self.assertIn("unverified_alternatives_withheld", codes(result))

    def test_orange_hard_gate_is_kept_regardless_of_claims(self):
        case_hits = generated(light="orange", score=30)
        result, _ = run(case_hits, verified("supported"))
        self.assertEqual(result["light_color"], "orange")


class ClaimSummaryTests(unittest.TestCase):
    def test_missing_claim_rows_count_as_unsupported(self):
        summary = summarize_claim_verification({"status": "ok", "claims": [{"claim_index": 0, "support": "supported"}]}, 2)
        self.assertEqual(summary["verdict"], "fail")
        self.assertEqual(summary["unsupported_claim_count"], 1)

    def test_non_dict_result_is_error(self):
        self.assertEqual(summarize_claim_verification(None, 1)["verdict"], "error")


if __name__ == "__main__":
    unittest.main()
