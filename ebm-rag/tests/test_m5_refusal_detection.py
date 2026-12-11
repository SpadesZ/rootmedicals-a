# 模組定位: Round 2 M5-7（審查 F6）拒答偵測的回歸測試。
# 主要責任: 以假 LLM 跑 production pipeline，鎖定：
#   - 主要依據是模型結構化輸出的 evidence_sufficiency：不是 "sufficient"（或缺欄位）一律不綠。
#   - 文字 regex 是備援：審查列出的常見改寫（英文與中文）即使欄位說 sufficient 也不綠。
#   - 正向描述（「直接證據支持」「Randomized trials show benefit」）不被誤判。
# 輸入契約: 全部是合成資料；測試只用凍結版也存在的名稱。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫資料庫。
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

from rag_core.core4_ragging import pipeline  # noqa: E402

HIGH = {"chunk_id": "SYNTH_REF:chunk:000001", "paper_id": "SYNTH_REF", "doi": "10.5555/synthetic.ref.1",
        "six_s_level": "Summaries", "ocebm_level": "Level_1", "text": "Synthetic guideline passage."}
CASE = {"dx": "allergic rhinitis", "dx_text": "allergic rhinitis", "icd10_code": "J30.9",
        "tx": "synthetic plan", "hx": "synthetic history"}

# 審查 F6 列出、凍結版 regex 漏掉的改寫。
AUDIT_PARAPHRASES = (
    "There is little direct evidence for this synthetic plan.",
    "Only limited direct evidence addresses this synthetic plan.",
    "Direct evidence is scarce for this synthetic plan.",
    "Evidence directly addressing this is lacking.",
    "Direct data are insufficient for this synthetic plan.",
    "No randomized trials have examined this synthetic plan.",
    "證據不足以支持此處置。",
    "目前沒有相關的隨機對照試驗。",
)
POSITIVE = (
    "Intranasal corticosteroid spray is first-line maintenance therapy.",
    "Strong direct evidence supports this synthetic plan.",
    "Randomized trials show benefit with no increase in adverse events.",
    "直接證據支持此處置。",
)


def generated(comment, sufficiency="sufficient", short_comment="Synthetic summary."):
    hits = {"light_color": "green", "llmaaj_score": 95, "short_comment": short_comment,
            "rag_comments": [{"topic": "t", "comment": comment, "evidence_level": "Level_1", "grade": "Grade_A",
                              "sources": [{"chunk_id": "C1"}]}],
            "alternatives": [], "warnings": []}
    if sufficiency is not None:
        hits["evidence_sufficiency"] = sufficiency
    return hits


async def all_supported(payload):
    hits = payload.get("ebm_hits") or {}
    count = len(hits.get("rag_comments") or []) + (1 if str(hits.get("short_comment") or "").strip() else 0)
    return {"status": "ok", "claims": [{"claim_index": i, "support": "supported",
                                        "supporting_chunk_ids": [HIGH["chunk_id"]]} for i in range(count)]}


def run(generation):
    with (
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value={"status": "ok", "hits": [dict(HIGH)]})),
        patch.object(pipeline, "summarize_chunk_quality", return_value={"query_safe": True}),
        patch("lava.matching_tasks.ebm_generate.execute_ebm_generate",
              new=AsyncMock(return_value={"status": "ok", "ebm_hits": copy.deepcopy(generation)})),
        patch("lava.matching_tasks.claim_verify.execute_claim_verify", new=AsyncMock(side_effect=all_supported)),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch.object(pipeline, "record_query_audit", create=True),
    ):
        return asyncio.run(pipeline.run_query("synthetic allergic rhinitis query", dict(CASE)))


class StructuredRefusalFieldTests(unittest.TestCase):
    def test_structured_field_other_than_sufficient_blocks_green(self):
        for value in ("limited", "insufficient", "none"):
            with self.subTest(value=value):
                result = run(generated(POSITIVE[0], sufficiency=value))
                self.assertNotEqual(result["light_color"], "green")

    def test_missing_structured_field_fails_closed(self):
        result = run(generated(POSITIVE[0], sufficiency=None))
        self.assertNotEqual(result["light_color"], "green")

    def test_sufficient_field_with_positive_text_stays_green(self):
        result = run(generated(POSITIVE[0]))
        self.assertEqual(result["light_color"], "green")


class TextFallbackParaphraseTests(unittest.TestCase):
    def test_audit_paraphrases_are_not_green_even_if_field_says_sufficient(self):
        for text in AUDIT_PARAPHRASES:
            with self.subTest(text=text):
                self.assertNotEqual(run(generated(text))["light_color"], "green")

    def test_paraphrase_in_summary_is_caught(self):
        result = run(generated(POSITIVE[0], short_comment=AUDIT_PARAPHRASES[0]))
        self.assertNotEqual(result["light_color"], "green")

    def test_positive_wording_is_not_mistaken_for_absence(self):
        for text in POSITIVE:
            with self.subTest(text=text):
                self.assertEqual(run(generated(text))["light_color"], "green")


if __name__ == "__main__":
    unittest.main()
