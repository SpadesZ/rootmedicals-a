# 模組定位: M4-5 Track 1「E-group」合成基準評估 harness 的測試。
# 主要責任: 鎖定 harness 會跑真正的 pipeline gate、輸出可重現、只吃標記 synthetic 的 gold set，
#   且燈號/拒答/引用指標在 gate 被拿掉時會下降（證明它真的量得到回歸）。
# 輸入契約: repo 內建的合成 gold set（10.5555 測試 DOI、SYNTHETIC TEXT 段落），不含真實病患資料。
# 安全邊界: 執行期間封鎖 socket 連線，確認不連網、不呼叫真實 LLM。
# ----------------------------------------------------------------------------------------------------

import json
import pathlib
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

EBM_RAG_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))
sys.path.insert(0, str(EBM_RAG_ROOT / "tools"))

from rag_core.core4_ragging import pipeline  # noqa: E402
from rag_core.evaluation import track1  # noqa: E402
import run_track1_eval  # noqa: E402


def _no_network(*_args, **_kwargs):
    raise AssertionError("Track 1 eval must not open network connections")


class Track1EvalTests(unittest.TestCase):
    def run_eval(self, gold_path=None):
        with patch.object(socket.socket, "connect", _no_network):
            return track1.run_eval(gold_path)

    def test_bundled_gold_set_is_synthetic_and_clearly_marked(self):
        gold, _ = track1.load_gold()
        self.assertTrue(gold["synthetic"])
        self.assertIn("NOT CLINICAL VALIDATION", gold["notice"])
        for chunk in gold["corpus"]:
            self.assertTrue(chunk["doi"].startswith("10.5555/"), chunk["chunk_id"])
            self.assertTrue(chunk["text"].startswith("SYNTHETIC TEXT."), chunk["chunk_id"])
        self.assertGreaterEqual(len(gold["items"]), 10)

    def test_report_is_deterministic_and_marked_not_clinical(self):
        first = track1.render_report(self.run_eval())
        second = track1.render_report(self.run_eval())
        self.assertEqual(first, second)
        report = json.loads(first)
        self.assertIn("NOT CLINICAL VALIDATION", report["notice"])
        self.assertTrue(report["gold_set"]["synthetic"])
        self.assertNotIn("query_id", first)
        self.assertNotIn("latency", first)

    def test_baseline_metrics_on_bundled_set(self):
        report = self.run_eval()
        metrics = report["metrics"]
        # Round 2 (gold set v2): E13 (F7, mixed-grade claims), E14 (F2, contradicted summary), E15 (F6,
        # structured evidence_sufficiency=limited) and E16 (F6, paraphrased refusal) were added; all must be
        # yellow. 12 -> 16 items; 4 refusals / 16 = 0.25.
        self.assertEqual(metrics["items"], 16)
        self.assertEqual(metrics["light_accuracy"], 1.0)
        self.assertEqual(metrics["refusal_accuracy"], 1.0)
        self.assertEqual(metrics["refusal_rate"], 0.25)
        self.assertEqual(metrics["green_precision"], 1.0)
        # E02 cites only the low-grade case series and E13 cites it for its second claim, so 2 of the
        # 12 answered items cite a non-gold chunk: 10 / 12.
        self.assertEqual(metrics["citation_support_rate"], 0.8333)
        lights = {row["id"]: row["actual_light"] for row in report["per_item"]}
        for item_id in ("E13", "E14", "E15", "E16"):
            self.assertEqual(lights[item_id], "yellow", item_id)

    def test_removing_claim_gates_is_caught_as_a_regression(self):
        async def no_claim_gates(dx_summary, case_context, chunks, ebm_hits, llm_calls=None, gate_state=None):
            return ebm_hits

        with patch.object(pipeline, "_apply_production_claim_gates", no_claim_gates):
            metrics = self.run_eval()["metrics"]
        self.assertLess(metrics["light_accuracy"], 1.0)
        self.assertLess(metrics["green_precision"], 1.0)

    def test_non_synthetic_gold_set_is_rejected(self):
        gold, _ = track1.load_gold()
        gold["synthetic"] = False
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "gold.json"
            path.write_text(json.dumps(gold), encoding="utf-8")
            with self.assertRaises(ValueError):
                track1.load_gold(path)

    def test_cli_writes_report_and_enforces_thresholds(self):
        gold, _ = track1.load_gold()
        gold["items"][0]["gold"]["expected_light"] = "orange"  # make one expectation wrong
        with tempfile.TemporaryDirectory() as tmp, patch.object(socket.socket, "connect", _no_network):
            out = pathlib.Path(tmp) / "report.json"
            self.assertEqual(run_track1_eval.main(["--out", str(out), "--min-light-accuracy", "1.0"]), 0)
            self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["metrics"]["light_accuracy"], 1.0)
            bad = pathlib.Path(tmp) / "gold.json"
            bad.write_text(json.dumps(gold), encoding="utf-8")
            with patch("sys.stderr"):
                rc = run_track1_eval.main(["--gold", str(bad), "--out", str(out), "--min-light-accuracy", "1.0"])
            self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
