# 模組定位: RootMedicals 稽核 JSONL 的雜湊鏈與 fail-closed 判斷（Round 2 M5-8，審查 F9）。純標準函式庫。
# 主要責任:
#   1. append_chained：在檔案鎖內讀上一筆的 record_hash，寫入 prev_hash + record_hash（SHA-256），O_APPEND、0600、fsync。
#      任何一筆被改、刪或插入，之後的鏈就對不上，verify_chain 會指出第一個壞掉的行號。
#   2. verify_chain：從頭重算整條鏈；也可當指令列工具：python audit_chain.py verify <path>。
#   3. audit_fail_closed：正式環境稽核寫不進去時是否要拒絕回傳臨床結果。
#      ROOTMEDICALS_AUDIT_FAIL_CLOSED=1/0 明確指定；未設定時，ROOTMEDICALS_ENV 為 local/dev/development/test
#      才 fail open，其餘（含未設定）一律 fail closed。
# 安全邊界: 雜湊鏈是「竄改可被發現」，不是「不能竄改」：能改檔的人也能重算整條鏈。要防這點，請定期把
#   最新 record_hash 抄到另一個系統（見 SECURITY.md）。本檔不記錄任何紀錄內容到 log。
# 維護提醒: 本檔在 ebm-rag/rag_core/common 與 llmxx-server/server_app/infra 各一份，必須逐位元組相同
#   （llmxx-server/tests/test_m5_audit_integrity.py 會比對）。Windows 沒有 fcntl，只用行程內鎖。
#   Round 3 Fix-4（2026-12-12，審查 r3a L4）：verify_chain 拒絕有重複 JSON key 的紀錄（reason=duplicate_key）；
#   雜湊算的是原始行，但讀的人可能拿到第一個值，兩者會不一致。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
import threading
from typing import Any, Mapping

try:  # POSIX advisory lock; Windows falls back to an in-process lock only.
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None

LOGGER = logging.getLogger("rootmedicals.audit")

GENESIS_HASH = "0" * 64
FAIL_CLOSED_ENV = "ROOTMEDICALS_AUDIT_FAIL_CLOSED"
ENVIRONMENT_ENV = "ROOTMEDICALS_ENV"
FAIL_OPEN_ENVIRONMENTS = frozenset({"local", "dev", "development", "test"})
_TRUE = frozenset({"1", "true", "yes", "on"})
_FALSE = frozenset({"0", "false", "no", "off"})
_HASH_FIELDS = ("prev_hash", "record_hash")
_PROCESS_LOCK = threading.Lock()


def audit_fail_closed(environ: Mapping[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    explicit = str(env.get(FAIL_CLOSED_ENV, "") or "").strip().lower()
    if explicit in _TRUE:
        return True
    if explicit in _FALSE:
        return False
    return str(env.get(ENVIRONMENT_ENV, "") or "").strip().lower() not in FAIL_OPEN_ENVIRONMENTS


def _canonical(record: Mapping[str, Any]) -> bytes:
    body = {k: v for k, v in record.items() if k not in _HASH_FIELDS}
    return json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def record_digest(prev_hash: str, record: Mapping[str, Any]) -> str:
    return hashlib.sha256(prev_hash.encode("ascii") + b"\n" + _canonical(record)).hexdigest()


def _last_line(fd: int) -> bytes:
    size = os.lseek(fd, 0, os.SEEK_END)
    if size == 0:
        return b""
    block = 4096
    buffer = b""
    position = size
    while position > 0:
        step = min(block, position)
        position -= step
        buffer = os.pread(fd, step, position) + buffer if hasattr(os, "pread") else _read_at(fd, position, step) + buffer
        stripped = buffer.rstrip(b"\n")
        if b"\n" in stripped:
            return stripped.rsplit(b"\n", 1)[1]
    return buffer.rstrip(b"\n")


def _read_at(fd: int, position: int, length: int) -> bytes:  # pragma: no cover - platforms without pread
    os.lseek(fd, position, os.SEEK_SET)
    return os.read(fd, length)


def _hash_of_line(line: bytes) -> str:
    if not line.strip():
        return GENESIS_HASH
    try:
        value = json.loads(line.decode("utf-8")).get("record_hash")
    except (ValueError, UnicodeDecodeError, AttributeError):
        value = None
    if isinstance(value, str) and len(value) == 64:
        return value
    # 上一行不是鏈上的紀錄（舊格式或已損毀）：仍然串在它後面，verify_chain 會把那一行標成壞掉。
    return hashlib.sha256(line).hexdigest()


def append_chained(record: Mapping[str, Any], path: str) -> bool:
    """Append one hash-chained JSON line. Returns False (and logs only the error type) on failure."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with _PROCESS_LOCK:
            fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o600)
            try:
                if fcntl is not None:
                    fcntl.flock(fd, fcntl.LOCK_EX)
                prev_hash = _hash_of_line(_last_line(fd))
                chained = {k: v for k, v in record.items() if k not in _HASH_FIELDS}
                chained["prev_hash"] = prev_hash
                chained["record_hash"] = record_digest(prev_hash, chained)
                line = (json.dumps(chained, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
                written = os.write(fd, line)
                if written != len(line):
                    raise OSError("short write")
                os.fsync(fd)
            finally:
                if fcntl is not None:
                    try:
                        fcntl.flock(fd, fcntl.LOCK_UN)
                    except OSError:
                        pass
                os.close(fd)
        return True
    except (OSError, TypeError, ValueError) as exc:
        LOGGER.error("Audit write failed (%s).", type(exc).__name__)
        return False


class _DuplicateKey(ValueError):
    pass


def _reject_duplicate_keys(pairs):
    record = {}
    for key, value in pairs:
        if key in record:
            raise _DuplicateKey(key)
        record[key] = value
    return record


def verify_chain(path: str) -> dict:
    """Recompute the chain. ok=False names the first line (1-based) that does not link or hash correctly."""
    prev_hash = GENESIS_HASH
    count = 0
    try:
        with open(path, "rb") as handle:
            for number, raw in enumerate(handle, start=1):
                if not raw.strip():
                    continue
                try:
                    record = json.loads(raw.decode("utf-8"), object_pairs_hook=_reject_duplicate_keys)
                except _DuplicateKey:
                    return {"ok": False, "records": count, "first_bad_line": number, "reason": "duplicate_key"}
                except (ValueError, UnicodeDecodeError):
                    return {"ok": False, "records": count, "first_bad_line": number, "reason": "not_json"}
                if not isinstance(record, dict) or record.get("prev_hash") != prev_hash:
                    return {"ok": False, "records": count, "first_bad_line": number, "reason": "broken_link"}
                if record.get("record_hash") != record_digest(prev_hash, record):
                    return {"ok": False, "records": count, "first_bad_line": number, "reason": "hash_mismatch"}
                prev_hash = record["record_hash"]
                count += 1
    except FileNotFoundError:
        return {"ok": True, "records": 0, "first_bad_line": None, "reason": None, "head": GENESIS_HASH}
    return {"ok": True, "records": count, "first_bad_line": None, "reason": None, "head": prev_hash}


if __name__ == "__main__":  # pragma: no cover - operator tool
    if len(sys.argv) != 3 or sys.argv[1] != "verify":
        print("usage: python audit_chain.py verify <audit.jsonl>", file=sys.stderr)
        raise SystemExit(2)
    result = verify_chain(sys.argv[2])
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if result["ok"] else 1)
