# 模組定位: Fix 5 回歸測試（審查 r3b C-1）：ebm-rag 的硬閘門讀 clinician_source 的全文；文字被截短時不給綠燈。
# 主要責任:
#   1. /rag/check：最上層 hx 是截短的版本（llmxx-server 送來給檢索用），clinician_source.hx 是全文；
#      出血那句只在全文裡 → 橘燈。
#   2. 呼叫端說欄位被截短（clinician_text_truncated）→ 不是綠燈，warning clinician_text_truncated。
#   3. clinician_source 單一欄位超過 4000 字（ebm-rag 自己也截短）→ 不是綠燈。
# 輸入契約: 合成病例；真的 check 路由與 apply_traffic_light，假的檢索／生成／驗證器。不連網、不呼叫模型。
# ----------------------------------------------------------------------------------------------------

import pathlib
import sys
import unittest

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.core4_ragging import gate_context  # noqa: E402
from rag_core.core4_ragging.traffic_light import apply_traffic_light  # noqa: E402

AF_HIGH = {"chunk_id": "SYN_AF:chunk:1", "paper_id": "SYN_AF", "doi": "10.5555/syn.af.1", "six_s_level": "Summaries",
           "ocebm_level": "Level_1", "has_contraindication_terms": False,
           "text": "Synthetic guideline: oral anticoagulation with apixaban is recommended for stroke prevention in AF."}
FILLER = "Palpitations for two weeks, worse on exertion, no chest pain. " * 7


def _green() -> dict:
    claim = "Apixaban is recommended for stroke prevention in atrial fibrillation."
    return {"light_color": "green", "llmaaj_score": 95, "short_comment": claim, "warnings": [],
            "rag_comments": [{"topic": "Anticoagulation", "comment": claim,
                              "sources": [{"chunk_id": AF_HIGH["chunk_id"]}]}]}


def _case(**extra) -> dict:
    case = {"dx": "atrial fibrillation", "dx_text": "atrial fibrillation", "icd10_code": "I48.91",
            "tx": "start apixaban 5 mg bid", "hx": "S: " + FILLER[:360]}
    case.update(extra)
    return case


class FullTextGateTests(unittest.TestCase):
    def test_control_short_history_is_green(self):
        self.assertEqual(apply_traffic_light([dict(AF_HIGH)], _green(), _case())["light_color"], "green")

    def test_bleeding_only_in_the_full_clinician_text_is_orange(self):
        full = "S: " + FILLER + "Also: active gastrointestinal bleeding with melena since yesterday."
        out = apply_traffic_light([dict(AF_HIGH)], _green(), _case(clinician_source={"hx": full}))
        self.assertEqual(out["light_color"], "orange")

    def test_caller_reported_truncation_blocks_green(self):
        out = apply_traffic_light([dict(AF_HIGH)], _green(), _case(clinician_text_truncated=["S"]))
        self.assertEqual(out["light_color"], "yellow")
        self.assertIn("clinician_text_truncated", [w.get("code") for w in out["warnings"]])

    def test_ebm_rag_own_cut_is_detected(self):
        self.assertEqual(gate_context.clinician_source_truncated_fields({"hx": "x" * 4001, "tx": "apixaban"}), ["hx"])
        self.assertEqual(gate_context.clinician_source_truncated_fields({"hx": "x" * 4000}), [])


class CheckRouteTests(unittest.TestCase):
    def test_check_route_passes_truncation_and_full_text_to_the_gate(self):
        import asyncio
        from unittest.mock import AsyncMock, patch
        from rag_core.core5_api import router
        from rag_core.core5_api.schemas import CheckRequest

        captured = {}

        async def fake_run_query(dx_summary, case_context, filters, top_k):
            captured.update(case_context)
            return {"light_color": "green"}

        long_hx = "x" * 4100 + " active bleeding"
        body = CheckRequest(dx="atrial fibrillation", tx="apixaban", hx="S: short", icd10_code="I48.91",
                            clinician_source={"hx": long_hx}, clinician_text_truncated=["S"])
        with patch.object(router, "_rag_readiness", new=AsyncMock(return_value={"ready": True})), \
                patch.object(router, "run_query", new=fake_run_query):
            asyncio.run(router.check_ebm_endpoint(body))
        self.assertEqual(captured["clinician_text_truncated"], ["S", "clinician_source.hx"])


if __name__ == "__main__":
    unittest.main()
