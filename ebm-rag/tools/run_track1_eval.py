# 模組定位: Track 1「E-group」基準評估 CLI（Phase 4 M4-5）。
# 主要責任: 以假 LLM 跑 ebm-rag pipeline，輸出 citation-support rate、拒答率/正確率、燈號正確率。
# 使用方式（在 repo 根目錄）:
#   python ebm-rag/tools/run_track1_eval.py                 # 印出 JSON 報告
#   python ebm-rag/tools/run_track1_eval.py --out report.json
#   python ebm-rag/tools/run_track1_eval.py --gold other_gold.json --min-light-accuracy 1.0
# 輸出契約: 同一份 gold set 輸出逐位元相同（無時間戳、無延遲）；--min-* 未達標時 exit code 1。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫 state DB。報告是合成資料的工程基準，**不是臨床驗證**。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import argparse
import sys
from pathlib import Path

EBM_RAG_ROOT = Path(__file__).resolve().parents[1]
if str(EBM_RAG_ROOT) not in sys.path:
    sys.path.insert(0, str(EBM_RAG_ROOT))

from rag_core.evaluation.track1 import render_report, run_eval  # noqa: E402

THRESHOLDS = ("citation_support_rate", "refusal_accuracy", "light_accuracy")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the synthetic Track 1 E-group baseline (not clinical validation).")
    parser.add_argument("--gold", default=None, help="gold set JSON (default: bundled synthetic set)")
    parser.add_argument("--out", default=None, help="write the JSON report here instead of stdout")
    for name in THRESHOLDS:
        parser.add_argument(f"--min-{name.replace('_', '-')}", type=float, default=None, dest=f"min_{name}")
    args = parser.parse_args(argv)

    report = run_eval(args.gold)
    text = render_report(report)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)

    failed = []
    for name in THRESHOLDS:
        minimum = getattr(args, f"min_{name}")
        value = report["metrics"].get(name)
        if minimum is not None and (value is None or value < minimum):
            failed.append(f"{name}={value} < {minimum}")
    if failed:
        sys.stderr.write("Track 1 baseline below threshold: " + "; ".join(failed) + "\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
