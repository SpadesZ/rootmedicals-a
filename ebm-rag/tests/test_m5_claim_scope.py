# 模組定位: Round 2 M5-2 / M5-3（審查 F2、F7、F8）主張驗證範圍的回歸測試。
# 主要責任: 以假 LLM 跑 production pipeline，鎖定：
#   - short_comment（摘要句）也被驗證；摘要句被判 contradicted 時不綠（F2）。
#   - 每一條主張都要有自己引用的高等級證據；一條高等級撐不起另一條只引用低等級的主張（F7）。
#   - 驗證器只看到被引用的 chunk；supported 的 supporting_chunk_ids 必須在該主張自己的引用裡；
#     驗證結果依 claim_index 對回，不依位置（F8）。
#   - 驗證器和生成器是同一個模型時不綠（F8 的 self-verification），除非擁有者明確放行。
#   - 超過驗證上限（12 條）的意見不綠；demo 驗證器的評分只算被引用的 chunk。
# 輸入契約: 全部是合成資料。測試只用凍結版也存在的函式名稱，所以凍結版上的失敗是行為錯誤而不是 ImportError。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫資料庫。
# ----------------------------------------------------------------------------------------------------

import asyncio
import copy
import os
import pathlib
import sys
import unittest
from unittest.mock import AsyncMock, patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import demo_verifier, pipeline  # noqa: E402
from lava.matching_tasks import claim_verify  # noqa: E402

HIGH = {"chunk_id": "SYNTH_SCOPE:chunk:000001", "paper_id": "SYNTH_SCOPE", "doi": "10.5555/synthetic.scope.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "source_type": "guideline", "specialty": "ent",
        "disease": "allergic rhinitis", "is_guideline": True, "has_contraindication_terms": False,
        "token_count": 30, "score": 0.8, "text": "SYNTH-HIGH-TEXT guideline recommends intranasal steroid spray."}
LOW = {"chunk_id": "SYNTH_SCOPE:chunk:000002", "paper_id": "SYNTH_SCOPE", "doi": "10.5555/synthetic.scope.2",
       "six_s_level": "Studies", "ocebm_level": "Level_4", "source_type": "case_series", "specialty": "ent",
       "disease": "allergic rhinitis", "is_guideline": False, "has_contraindication_terms": False,
       "token_count": 30, "score": 0.8, "text": "SYNTH-LOW-TEXT a case series described oral montelukast."}
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "icd10_code": "J30.9",
        "tx": "synthetic plan", "hx": "synthetic history"}


def comment(text, *refs):
    return {"topic": "t", "comment": text, "evidence_level": "Level_1", "grade": "Grade_A",
            "sources": [{"chunk_id": ref} for ref in refs]}


def generated(comments, short_comment="Intranasal steroid spray is first-line.", model=None):
    hits = {"light_color": "green", "llmaaj_score": 95, "short_comment": short_comment,
            "evidence_sufficiency": "sufficient", "rag_comments": comments, "alternatives": [], "warnings": []}
    if model:
        hits["model"] = model
    return hits


def scripted(comment_labels, summary_label="supported", support_ids=None, model=None):
    """Fake verifier that reads the claim payload itself (no new helper names, so it also runs on frozen code).

    Rows are keyed by claim_index: comments are 0..n-1, the summary claim (if sent) is n.
    support_ids: optional {claim_index: [chunk ids]} override for supporting_chunk_ids.
    """
    async def fake(payload):
        hits = payload.get("ebm_hits") or {}
        comments = hits.get("rag_comments") or []
        rows = []
        for index, item in enumerate(comments[:12]):
            label = comment_labels[index] if index < len(comment_labels) else "supported"
            ids = [s.get("chunk_id") for s in item.get("sources") or []]
            rows.append({"claim_index": index, "support": label,
                         "supporting_chunk_ids": (support_ids or {}).get(index, ids)})
        all_ids = [s.get("chunk_id") for c in comments for s in c.get("sources") or []]
        rows.append({"claim_index": len(comments[:12]), "support": summary_label, "supporting_chunk_ids": all_ids})
        out = {"status": "ok", "claims": rows}
        if model:
            out["model"] = model
        return out
    return fake


def run(generation, verifier, chunks=(HIGH, LOW), env=None):
    claim_mock = AsyncMock(side_effect=verifier)
    environ = dict(env or {})
    with (
        patch.dict(os.environ, environ),
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(c) for c in chunks]})),
        patch.object(pipeline, "summarize_chunk_quality", return_value={"query_safe": True}),
        # Round 2 Fix-2: the generator's model ref is read from the TASK result, never from the model's JSON, so the
        # fixture's model goes where execute_ebm_generate really puts it (gen_result["model"]).
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate",
              new=AsyncMock(return_value={"status": "ok", "ebm_hits": copy.deepcopy(generation),
                                          **({"model": generation["model"]} if generation.get("model") else {})})),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=claim_mock),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(pipeline, "record_query_audit", create=True),
    ):
        result = asyncio.run(pipeline.run_query("synthetic allergic rhinitis query", dict(CASE)))
    return result, claim_mock


class SummaryClaimTests(unittest.TestCase):
    def test_baseline_is_green_when_every_claim_and_summary_verify(self):
        result, _ = run(generated([comment("Intranasal steroid spray is first-line.", "C1")]), scripted(["supported"]))
        self.assertEqual(result["light_color"], "green")

    def test_f2_contradicted_summary_blocks_green(self):
        hits = generated([comment("Intranasal steroid spray is first-line.", "C1")],
                         short_comment="Start high-dose oral prednisolone for 4 weeks; no need for steroid spray.")
        result, claim_mock = run(hits, scripted(["supported"], summary_label="contradicted"))
        self.assertNotEqual(result["light_color"], "green")
        sent = claim_verify._claim_digest(claim_mock.await_args.args[0]["ebm_hits"])
        self.assertIn("Start high-dose oral prednisolone for 4 weeks; no need for steroid spray.",
                      [c.get("claim") for c in sent])


class PerClaimEvidenceTests(unittest.TestCase):
    def test_f7_one_high_grade_chunk_cannot_carry_a_low_grade_claim(self):
        hits = generated([comment("Intranasal steroid spray is first-line.", "C1"),
                          comment("Oral montelukast is effective.", "C2")])
        result, _ = run(hits, scripted(["supported", "supported"]))
        self.assertNotEqual(result["light_color"], "green")
        self.assertEqual(result["evidence_basis"]["status"], "cited_partially_high_grade")
        self.assertEqual(result["evidence_basis"]["claims_without_high_grade_evidence"], [1])


class VerifierScopeTests(unittest.TestCase):
    def test_f8_verifier_prompt_contains_only_cited_chunks(self):
        hits = {"rag_comments": [comment("Intranasal steroid spray is first-line.", HIGH["chunk_id"])],
                "short_comment": ""}
        prompt = claim_verify._build_prompt({"chunks": [dict(HIGH), dict(LOW)], "ebm_hits": hits,
                                             "dx_summary": "x", "case_context": {}})
        text = prompt[0]["content"]
        self.assertIn("SYNTH-HIGH-TEXT", text)
        self.assertNotIn("SYNTH-LOW-TEXT", text)

    def test_f8_support_from_an_uncited_chunk_does_not_count(self):
        hits = generated([comment("Intranasal steroid spray is first-line.", "C1")])
        result, _ = run(hits, scripted(["supported"], support_ids={0: [LOW["chunk_id"]]}))
        self.assertNotEqual(result["light_color"], "green")
        self.assertEqual(result["rag_comments"][0]["claim_support"], "unsupported")

    def test_f8_labels_are_matched_by_claim_index_not_position(self):
        hits = generated([comment("Intranasal steroid spray is first-line.", "C1"),
                          comment("Intranasal steroid spray is safe long-term.", "C1")], short_comment="")

        async def verifier(_payload):
            # Claim 0 is never answered; claim 1 is answered twice. By position this looks like two "supported".
            row = {"claim_index": 1, "support": "supported", "supporting_chunk_ids": [HIGH["chunk_id"]]}
            return {"status": "ok", "claims": [dict(row), dict(row)]}

        result, _ = run(hits, verifier)
        self.assertNotEqual(result["light_color"], "green")
        self.assertNotEqual(result["rag_comments"][0]["claim_support"], "supported")

    def test_f8_self_verification_is_not_green_unless_owner_allows_it(self):
        model = {"provider": "synthetic", "model_id": "synthetic-same-model"}
        hits = generated([comment("Intranasal steroid spray is first-line.", "C1")], model=model)
        result, _ = run(hits, scripted(["supported"], model=model), env={"ROOTMEDICALS_ALLOW_SELF_VERIFICATION": ""})
        self.assertNotEqual(result["light_color"], "green")
        allowed, _ = run(hits, scripted(["supported"], model=model), env={"ROOTMEDICALS_ALLOW_SELF_VERIFICATION": "1"})
        self.assertEqual(allowed["light_color"], "green")
        other = dict(model, model_id="synthetic-verifier-model")
        independent, _ = run(hits, scripted(["supported"], model=other), env={"ROOTMEDICALS_ALLOW_SELF_VERIFICATION": ""})
        self.assertEqual(independent["light_color"], "green")

    def test_comments_beyond_the_verifier_limit_block_green(self):
        hits = generated([comment(f"Intranasal steroid spray statement {i}.", "C1") for i in range(13)])
        result, _ = run(hits, scripted(["supported"] * 13))
        self.assertNotEqual(result["light_color"], "green")


class DemoScoreUsesCitedChunksTests(unittest.TestCase):
    def score(self, chunks, ebm_hits):
        verified = {"status": "ok", "claims": [{"claim_index": 0, "support": "supported",
                                                "supporting_chunk_ids": [LOW["chunk_id"]]}],
                    "overall_claim_support": 1.0, "unsupported_claim_count": 0, "contradiction_count": 0}
        with patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(return_value=verified)):
            return asyncio.run(demo_verifier.score_candidate(
                dx_summary="allergic rhinitis", case_context=dict(CASE), chunks=[dict(c) for c in chunks],
                ebm_hits=copy.deepcopy(ebm_hits), candidate_kind="retrieved_ebm_generation", validation_errors=[]))

    def test_uncited_high_grade_chunk_adds_no_points(self):
        hits = {"light_color": "yellow", "short_comment": "",
                "rag_comments": [comment("Oral montelukast is effective.", LOW["chunk_id"])]}
        with_uncited_high = self.score([HIGH, LOW], hits)
        cited_only = self.score([LOW], hits)
        self.assertEqual(with_uncited_high["components"]["source_quality_score"],
                         cited_only["components"]["source_quality_score"])
        self.assertEqual(with_uncited_high["score"], cited_only["score"])


if __name__ == "__main__":
    unittest.main()
