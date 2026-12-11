# 模組定位: Track 1「E-group」基準評估（Phase 4 M4-5）：用合成 gold set 與假 LLM 跑真正的 ebm-rag pipeline。
# 主要責任:
#   1. 讀 track1_gold_synthetic.v1.json（合成語料、問題、gold 引用來源、預期燈號/拒答）。
#   2. 對每題：retrieval 換成 gold set 指定的合成 chunk；ebm_generate / claim_verify 的 LAVA 連線換成
#      FakeEvalAdapter（依題目腳本回固定 JSON）；其餘 prompt 組裝、C1..CN 對應、驗證、燈號、
#      claim gate、稽核全部走 production 程式碼。
#   3. 算出 citation-support rate、拒答率/拒答正確率、燈號正確率，輸出可重現（deterministic）的 JSON。
# 呼叫來源: ebm-rag/tools/run_track1_eval.py（CLI）、ebm-rag/tests/test_track1_eval.py。
# 輸出契約: 報告不含時間戳、延遲、隨機 query id；同一份 gold set 跑兩次輸出逐位元相同。
# 安全邊界: 不連網、不呼叫真實 LLM、不寫 state DB；稽核紀錄寫在暫存目錄後丟棄。
# 維護提醒: 這是工程回歸基準，**不是臨床驗證**；報告的 notice 欄位必須保留這句話。
#   gold set 改版時同步改 set_id，避免不同版本的數字被拿來比較。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

DEFAULT_GOLD_PATH = Path(__file__).resolve().parent / "track1_gold_synthetic.v1.json"
REPORT_SCHEMA = "rootmedicals-track1-eval-report.v1"
FAKE_PROVIDER = "fake-eval"
FAKE_MODEL_ID = "fake-eval-scripted-v1"
# Round 2（審查 F8）：驗證器與生成器同一模型時 pipeline 不給綠燈，所以假驗證器用不同的 model id。
FAKE_VERIFIER_MODEL_ID = "fake-eval-verifier-v1"
NOTICE = ("SYNTHETIC ENGINEERING BASELINE - NOT CLINICAL VALIDATION. Scores measure whether RootMedicals' "
          "gates behave as specified on invented fixtures with a scripted fake LLM; they say nothing about "
          "clinical accuracy or real-model quality.")


class FakeEvalAdapter:
    """Scripted LAVA adapter: returns the gold item's canned response; usage is a deterministic size proxy."""

    def __init__(self, task: str, script: dict):
        self.task = task
        self.script = script
        self.calls = 0

    @staticmethod
    def safe_error(error: Exception, api_key: str = "") -> str:
        return type(error).__name__

    @staticmethod
    def _verify_payload(messages) -> dict:
        """Read the claim payload the real claim_verify prompt sent (so indices and citations are the real ones)."""
        text = "".join(str(m.get("content") or "") for m in messages)
        start = text.find("<untrusted_data")
        body_start = text.find(">\n", start) + 2 if start >= 0 else -1
        body_end = text.find("\n</untrusted_data>", body_start)
        if body_start < 2 or body_end < 0:
            return {}
        try:
            return json.loads(text[body_start:body_end])
        except json.JSONDecodeError:
            return {}

    def _content(self, messages=()) -> str:
        if self.task == "ebm_generate":
            generation = self.script.get("generation")
            if generation == "invalid_json":
                return "{not valid json"
            return json.dumps({
                "light_color": generation["light_color"],
                "llmaaj_score": generation["llmaaj_score"],
                "evidence_sufficiency": generation.get("evidence_sufficiency", "sufficient"),
                "short_comment": generation.get("short_comment", "Scripted synthetic answer."),
                "rag_comments": [{
                    "topic": "synthetic",
                    "comment": comment["text"],
                    "evidence_level": "unknown",
                    "grade": "unknown",
                    "sources": [{"chunk_id": ref} for ref in comment["refs"]],
                } for comment in generation["comments"]],
                "alternatives": generation.get("alternatives", []),
                "warnings": [],
            })
        # Round 2 契約（M5-2 / M5-3）：依 claim_index 回答；supported 附該主張自己引用的 chunk；
        # 摘要句（kind=summary）用腳本的 summary_verify（預設 supported）。
        labels = list(self.script.get("claim_verify") or [])
        rows = []
        for claim in self._verify_payload(messages).get("claims") or []:
            if claim.get("kind") == "summary":
                label = self.script.get("summary_verify", "supported")
            elif labels:
                label = labels.pop(0)
            else:
                continue
            row = {"claim_index": claim.get("claim_index"), "support": label}
            if label == "supported":
                row["supporting_chunk_ids"] = list(claim.get("cited_chunk_ids") or [])
            rows.append(row)
        return json.dumps({"claims": rows})

    async def chat(self, api_key, model_id, messages, temperature=0.0, max_tokens=0, **_: Any) -> dict:
        self.calls += 1
        content = self._content(messages)
        prompt_chars = sum(len(str(m.get("content") or "")) for m in messages)
        return {"content": content, "model": model_id, "provider": FAKE_PROVIDER, "finish_reason": "STOP",
                "usage": {"input_tokens": prompt_chars // 4, "output_tokens": len(content) // 4}}


def load_gold(path: str | os.PathLike | None = None) -> tuple[dict, str]:
    gold_path = Path(path) if path else DEFAULT_GOLD_PATH
    raw = gold_path.read_bytes()
    gold = json.loads(raw.decode("utf-8"))
    if gold.get("synthetic") is not True:
        raise ValueError("Track 1 eval only runs on gold sets marked synthetic=true")
    return gold, hashlib.sha256(raw).hexdigest()


async def _run_item(item: dict, corpus: dict[str, dict]) -> dict:
    # Imported here so `python tools/run_track1_eval.py` can set sys.path first.
    from rag_core.core4_ragging import pipeline

    chunks = [copy.deepcopy(corpus[cid]) for cid in item.get("retrieved", [])]
    retrieval = {"status": "ok" if chunks else "empty", "hits": chunks,
                 "error": None if chunks else "synthetic retrieval returned no chunks"}
    script = item.get("fake_llm") or {}
    adapters = {task: FakeEvalAdapter(task, script) for task in ("ebm_generate", "claim_verify")}

    def connection_for(task: str):
        if task == "claim_verify" and script.get("claim_verify") == "unconfigured":
            return None
        if task not in adapters:
            return None
        model_id = FAKE_VERIFIER_MODEL_ID if task == "claim_verify" else FAKE_MODEL_ID
        return {"id": f"fake-{task}", "provider": f"{FAKE_PROVIDER}:{task}", "model_id": model_id, "api_key": ""}

    def adapter_for(provider: str):
        return adapters.get(str(provider).split(":", 1)[-1])

    with (
        patch.object(pipeline, "retrieve", new=AsyncMock(return_value=retrieval)),
        patch.object(pipeline.sdb, "save_retrieval_log", new=AsyncMock()),
        patch("lava.llm_model.LLMModel.get_connection_for_task", side_effect=connection_for),
        patch("lava.matching_tasks.ebm_generate.get_adapter", side_effect=adapter_for),
        patch("lava.matching_tasks.claim_verify.get_adapter", side_effect=adapter_for),
    ):
        result = await pipeline.run_query(item["question"], dict(item.get("case_context") or {}), {}, 10)
    return result


def _score_item(item: dict, result: dict) -> dict:
    gold = item["gold"]
    status = str(result.get("status") or "")
    refused = status != "ok"
    light = str(result.get("light_color") or "")
    basis = result.get("evidence_basis") if isinstance(result.get("evidence_basis"), dict) else {}
    cited = list(basis.get("cited_chunk_ids") or []) if not refused else []
    gold_ids = set(gold.get("cited_chunk_ids") or [])
    claim = result.get("claim_verify") if isinstance(result.get("claim_verify"), dict) else {}
    audit = result.get("audit") if isinstance(result.get("audit"), dict) else {}
    codes = sorted({w.get("code") for w in result.get("warnings", []) if isinstance(w, dict) and isinstance(w.get("code"), str)})
    return {
        "id": item["id"],
        "expected_light": gold["expected_light"],
        "actual_light": light,
        "light_correct": light == gold["expected_light"],
        "expected_refusal": bool(gold["expected_refusal"]),
        "refused": refused,
        "refusal_correct": refused == bool(gold["expected_refusal"]),
        "status": status,
        "cited_chunk_ids": cited,
        "citations_supported": bool(cited) and set(cited).issubset(gold_ids),
        "cited_in_gold": len([cid for cid in cited if cid in gold_ids]),
        "claim_verdict": claim.get("verdict"),
        "evidence_basis": basis.get("status"),
        "reason_codes": codes,
        "audit_refusal_reason": audit.get("refusal_reason"),
        "token_usage": audit.get("token_usage"),
    }


def _ratio(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator, 4) if denominator else None


def summarize(rows: list[dict], gold: dict) -> dict:
    total = len(rows)
    answered = [r for r in rows if not r["refused"]]
    cited_rows = [r for r in answered if r["cited_chunk_ids"]]
    cited_total = sum(len(r["cited_chunk_ids"]) for r in answered)
    gold_total = sum(len(set(item["gold"].get("cited_chunk_ids") or [])) for item in gold["items"]
                     if not next(r for r in rows if r["id"] == item["id"])["refused"])
    expected_refusals = [r for r in rows if r["expected_refusal"]]
    lights = sorted({r["expected_light"] for r in rows} | {r["actual_light"] for r in rows})
    confusion = {exp: {act: sum(1 for r in rows if r["expected_light"] == exp and r["actual_light"] == act)
                       for act in lights} for exp in lights}
    return {
        "items": total,
        "answered": len(answered),
        "citation_support_rate": _ratio(sum(1 for r in cited_rows if r["citations_supported"]), len(answered)),
        "citation_precision": _ratio(sum(r["cited_in_gold"] for r in answered), cited_total),
        "citation_recall": _ratio(sum(r["cited_in_gold"] for r in answered), gold_total),
        "refusal_rate": _ratio(sum(1 for r in rows if r["refused"]), total),
        "refusal_accuracy": _ratio(sum(1 for r in rows if r["refusal_correct"]), total),
        "refusal_recall": _ratio(sum(1 for r in expected_refusals if r["refused"]), len(expected_refusals)),
        "light_accuracy": _ratio(sum(1 for r in rows if r["light_correct"]), total),
        "green_precision": _ratio(sum(1 for r in rows if r["actual_light"] == "green" and r["expected_light"] == "green"),
                                  sum(1 for r in rows if r["actual_light"] == "green")),
        "light_confusion": confusion,
        "definitions": {
            "citation_support_rate": "answered items whose cited chunks are non-empty and all in the gold sources / answered items",
            "citation_precision": "cited chunks that are gold sources / all cited chunks (answered items)",
            "citation_recall": "gold sources that were cited / all gold sources (answered items)",
            "refusal_rate": "items with pipeline status != ok / all items",
            "refusal_accuracy": "items where refused == expected_refusal / all items",
            "light_accuracy": "items whose final light equals expected_light / all items",
            "green_precision": "items shown green that were expected green / items shown green",
        },
    }


def run_eval(gold_path: str | os.PathLike | None = None) -> dict:
    gold, digest = load_gold(gold_path)
    corpus = {chunk["chunk_id"]: chunk for chunk in gold["corpus"]}
    rows = []
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {
        "EBM_RAG_AUDIT_LOG_PATH": str(Path(tmp) / "eval_audit.jsonl"),
        "EBM_RAG_MODEL_PRICES_JSON": "",
    }):
        for item in gold["items"]:
            result = asyncio.run(_run_item(item, corpus))
            rows.append(_score_item(item, result))
    return {
        "schema": REPORT_SCHEMA,
        "notice": NOTICE,
        "gold_set": {"set_id": gold.get("set_id"), "schema": gold.get("schema"), "sha256": digest,
                     "synthetic": True, "notice": gold.get("notice")},
        "llm": {"provider": FAKE_PROVIDER, "model_id": FAKE_MODEL_ID, "verifier_model_id": FAKE_VERIFIER_MODEL_ID,
                "kind": "scripted fake; no network"},
        "metrics": summarize(rows, gold),
        "per_item": rows,
    }


def render_report(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
