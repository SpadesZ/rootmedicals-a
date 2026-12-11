"""Round 2 Fix-2 regression test (review N5): every compose Qdrant service fails closed without an API key.

模組定位: 對 repo 內每個 compose 檔的 qdrant 服務，模擬容器啟動：用 compose 設定的 entrypoint/command
         （沒設就用 qdrant 映像預設的 ./entrypoint.sh），在暫存目錄放一支假的 ./entrypoint.sh。
主要責任: 環境沒有 QDRANT__SERVICE__API_KEY（.env.topic 漏寫）時必須以非零碼結束、且不會啟動 Qdrant；
         有 key 時要照常 exec 映像原本的 ./entrypoint.sh。
維護提醒: compose 字串裡的 `$$` 是字面 `$`，這裡照 compose 規則還原後交給 /bin/sh 執行；不需要 docker。
"""

from __future__ import annotations

import os
import pathlib
import stat
import subprocess
import tempfile
import unittest

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
QDRANT_IMAGE_DEFAULT = ["./entrypoint.sh"]  # qdrant/qdrant: WORKDIR /qdrant, CMD ["./entrypoint.sh"]


def _qdrant_services() -> list[tuple[str, dict]]:
    out = subprocess.run(["git", "ls-files", "*.yml", "*.yaml"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
    found = []
    for rel in out.splitlines():
        if "compose" not in pathlib.Path(rel).name:
            continue
        data = yaml.safe_load((REPO_ROOT / rel).read_text(encoding="utf-8")) or {}
        for name, svc in (data.get("services") or {}).items():
            if isinstance(svc, dict) and str(svc.get("image", "")).startswith("qdrant/"):
                found.append((f"{rel}:{name}", svc))
    return found


def _as_list(value) -> list[str]:
    if value is None:
        return []
    return [value] if isinstance(value, str) else [str(v) for v in value]


def _startup_argv(svc: dict) -> list[str]:
    entrypoint = _as_list(svc.get("entrypoint"))
    command = _as_list(svc.get("command"))
    argv = entrypoint + command if entrypoint else (command or QDRANT_IMAGE_DEFAULT)
    return [part.replace("$$", "$") for part in argv]


class QdrantComposeKeyGuardTests(unittest.TestCase):
    def _start(self, svc: dict, key: str | None) -> tuple[subprocess.CompletedProcess, bool]:
        with tempfile.TemporaryDirectory() as tmp:
            marker = pathlib.Path(tmp) / "started"
            fake = pathlib.Path(tmp) / "entrypoint.sh"
            fake.write_text(f"#!/bin/sh\ntouch '{marker}'\n", encoding="utf-8")
            fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
            env = {k: v for k, v in os.environ.items() if k != "QDRANT__SERVICE__API_KEY"}
            if key is not None:
                env["QDRANT__SERVICE__API_KEY"] = key
            proc = subprocess.run(_startup_argv(svc), cwd=tmp, env=env, capture_output=True, text=True, timeout=20)
            return proc, marker.exists()

    def test_qdrant_services_are_found(self):
        self.assertGreaterEqual(len(_qdrant_services()), 2)

    def test_qdrant_refuses_to_start_without_api_key(self):
        for label, svc in _qdrant_services():
            for key in (None, ""):
                with self.subTest(service=label, key=key):
                    proc, started = self._start(svc, key)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertFalse(started)
                    self.assertIn("QDRANT__SERVICE__API_KEY", proc.stderr)

    def test_qdrant_refuses_placeholder_or_short_key(self):
        # Round 3 Fix-3（審查 NEW-7）：照抄 .env.topic.example 會得到公開的 placeholder key；也不接受很短的 key。
        example = (REPO_ROOT / ".env.topic.example").read_text(encoding="utf-8")
        placeholder = next(line.split("=", 1)[1].strip() for line in example.splitlines()
                           if line.startswith("QDRANT__SERVICE__API_KEY="))
        for label, svc in _qdrant_services():
            for key in (placeholder, "replace-with-anything-long-enough", "short-key"):
                with self.subTest(service=label, key=key):
                    proc, started = self._start(svc, key)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertFalse(started)

    def test_qdrant_starts_with_api_key(self):
        for label, svc in _qdrant_services():
            with self.subTest(service=label):
                proc, started = self._start(svc, "synthetic-test-key-0123456789")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                self.assertTrue(started)


if __name__ == "__main__":
    unittest.main()
