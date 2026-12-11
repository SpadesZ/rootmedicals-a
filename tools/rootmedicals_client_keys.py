#!/usr/bin/env python3
# 模組定位: Round 2 M5-6（審查 F5）具名、可撤銷 client key 的管理工具。
# 主要責任: 在 ROOTMEDICALS_CLIENT_KEYS_FILE（或 --file）指定的 JSON 登錄檔新增 / 撤銷 / 列出 client。
#   檔案只存 SHA-256 指紋；新金鑰只在 add 時印出一次，之後無法從檔案還原。
# 呼叫來源: 維運人員（例如 `python tools/rootmedicals_client_keys.py add ward-3 --service LLMXX_SERVER_API_KEY`）。
# 輸入契約: client_id 只允許英數、底線、點、冒號、連字號（1-80 字元）；service 是各服務主金鑰的環境變數名稱或 "*"。
# 輸出契約: 原子寫入（暫存檔 + rename，權限 0600）；服務每次請求依 mtime 重新載入，撤銷不需重啟。
# 安全邊界: 不讀、不寫任何主金鑰；不把新金鑰寫進檔案或 log。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
from datetime import datetime, timezone

CLIENT_KEYS_FILE_ENV = "ROOTMEDICALS_CLIENT_KEYS_FILE"
KNOWN_SERVICES = ("EBM_RAG_API_KEY", "LLMXX_SERVER_API_KEY", "LLMEBM_API_KEY", "*")
_CLIENT_ID_RE = re.compile(r"^[A-Za-z0-9_.:\-]{1,80}$")
RESERVED = {"service-master-key", "dev-bypass-unauthenticated"}


def _load(path: str) -> dict:
    if not os.path.exists(path):
        return {"clients": []}
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or not isinstance(data.get("clients"), list):
        raise SystemExit(f"{path}: not a client key registry")
    return data


def _save(path: str, data: dict) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".client-keys-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2, sort_keys=True)
            handle.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def add(path: str, client_id: str, services: list[str]) -> str:
    if not _CLIENT_ID_RE.fullmatch(client_id) or client_id in RESERVED:
        raise SystemExit(f"invalid client_id: {client_id!r}")
    for service in services:
        if service not in KNOWN_SERVICES:
            raise SystemExit(f"unknown service {service!r}; use one of {', '.join(KNOWN_SERVICES)}")
    data = _load(path)
    if any(entry.get("client_id") == client_id for entry in data["clients"]):
        raise SystemExit(f"client_id already exists: {client_id} (revoke it and add a new id to rotate)")
    key = secrets.token_urlsafe(32)
    data["clients"].append({
        "client_id": client_id,
        "sha256": hashlib.sha256(key.encode("utf-8")).hexdigest(),
        "services": sorted(set(services)),
        "revoked": False,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    _save(path, data)
    return key


def revoke(path: str, client_id: str) -> None:
    data = _load(path)
    hit = False
    for entry in data["clients"]:
        if entry.get("client_id") == client_id:
            entry["revoked"] = True
            entry["revoked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            hit = True
    if not hit:
        raise SystemExit(f"no such client_id: {client_id}")
    _save(path, data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Manage RootMedicals named client keys (hash-only registry).")
    parser.add_argument("--file", default=os.environ.get(CLIENT_KEYS_FILE_ENV, ""),
                        help=f"registry path (default: ${CLIENT_KEYS_FILE_ENV})")
    sub = parser.add_subparsers(dest="command", required=True)
    p_add = sub.add_parser("add", help="create a client and print its key once")
    p_add.add_argument("client_id")
    p_add.add_argument("--service", action="append", required=True, help="service key env name or '*'")
    p_rev = sub.add_parser("revoke", help="revoke a client (takes effect on the next request)")
    p_rev.add_argument("client_id")
    sub.add_parser("list", help="list clients (no keys)")
    args = parser.parse_args(argv)
    if not args.file:
        parser.error(f"--file or ${CLIENT_KEYS_FILE_ENV} is required")
    if args.command == "add":
        key = add(args.file, args.client_id, args.service)
        print(key)
        print(f"# client {args.client_id} added; this key is shown only once.", file=sys.stderr)
    elif args.command == "revoke":
        revoke(args.file, args.client_id)
        print(f"revoked {args.client_id}")
    else:
        for entry in _load(args.file)["clients"]:
            state = "revoked" if entry.get("revoked") else "active"
            print(f"{entry.get('client_id')}\t{state}\t{','.join(entry.get('services') or [])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
