"""Loader for the INV-M1 bleeding/contraindication phrase table (fix 5, review r3b H-2, SAI r2 H-1).

模組定位: 測試共用的讀檔工具；ebm-rag、llmxx-server 與 repo 層的跨服務測試都讀同一份表。
主要責任:
  1. rows()：讀 hard_gate_bleeding_phrases.tsv，回傳 (id, lang, phrase, note)；lang=obf 的列把 \\uXXXX 解回真的字元。
  2. baseline()：讀 hard_gate_bleeding_phrases.baseline.sha256（「只能加不能減」的釘選）。
  3. row_hash()：一列的雜湊（id、lang、表裡寫的原樣 phrase）。
輸入契約: 只有合成片語；不含病人資料。
維護提醒: 新增列時把雜湊附加到 baseline 檔；不要刪列、不要改列（表只能變長）。
"""

from __future__ import annotations

import hashlib
import pathlib

FIXTURES = pathlib.Path(__file__).resolve().parent
TABLE = FIXTURES / "hard_gate_bleeding_phrases.tsv"
BASELINE = FIXTURES / "hard_gate_bleeding_phrases.baseline.sha256"


def raw_rows() -> list[tuple[str, str, str, str]]:
    out = []
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("HG-"):
            continue
        row_id, lang, phrase, note = line.split("\t")
        out.append((row_id, lang, phrase, note))
    return out


def decode(lang: str, phrase: str) -> str:
    return phrase.encode("ascii").decode("unicode_escape") if lang == "obf" else phrase


def rows() -> list[tuple[str, str, str, str]]:
    return [(row_id, lang, decode(lang, phrase), note) for row_id, lang, phrase, note in raw_rows()]


def row_hash(row_id: str, lang: str, phrase: str) -> str:
    return hashlib.sha256(f"{row_id}\t{lang}\t{phrase}".encode("utf-8")).hexdigest()


def baseline() -> list[tuple[str, str]]:
    out = []
    for line in BASELINE.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        digest, row_id = line.split()
        out.append((digest, row_id))
    return out
