"""Round 2 M5-5 / G8 regression tests (audit F4): every deploy entry binds loopback only; Qdrant needs a key.

模組定位: 掃描 repo 內「所有」部署入口（compose / override、.sh、.ps1、.cmd、.bat、直接執行的 main_*.py），
主要責任: 鎖定 (1) compose 發布的埠只綁 127.0.0.1；(2) 啟動腳本不把 uvicorn/伺服器綁 0.0.0.0；
         (3) Qdrant 一律要求 API key（compose 由 .env.topic 提供，control.sh 缺金鑰拒絕啟動、只綁本機）；
         (4) ebm-rag 連 Qdrant 時帶同一把 key；(5) demo 模式的啟動腳本會設定 ROOTMEDICALS_ENV=dev。
維護提醒: 新增任何部署檔都會自動被掃到；Dockerfile 的 CMD 綁容器內 0.0.0.0 是必要的（對外埠由 compose 綁本機），
         compose 的 `command:` 同理，因此這兩者不在 (2) 的範圍內。
"""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import unittest

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LOOPBACK = "127.0.0.1"
SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "__pycache__", "site-packages"}


def _tracked_files() -> list[pathlib.Path]:
    try:
        out = subprocess.run(["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
        return [REPO_ROOT / line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        files = []
        for root, dirs, names in os.walk(REPO_ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            files.extend(pathlib.Path(root) / n for n in names)
        return files


def _compose_files() -> list[pathlib.Path]:
    out = []
    for path in _tracked_files():
        name = path.name.lower()
        if not name.endswith((".yml", ".yaml")):
            continue
        if "compose" in name or "override" in name:
            out.append(path)
    return out


def _launcher_files() -> list[pathlib.Path]:
    out = []
    for path in _tracked_files():
        name = path.name.lower()
        if name.endswith((".sh", ".ps1", ".cmd", ".bat")):
            out.append(path)
        elif re.fullmatch(r"main_[a-z0-9_]+\.py", name) or name == "run_server.py":
            out.append(path)
    return out


def _host_ip(port_spec) -> str | None:
    if isinstance(port_spec, dict):
        return port_spec.get("host_ip")
    parts = str(port_spec).split(":")
    return parts[0] if len(parts) == 3 else None


WILDCARD_BIND = re.compile(
    r"""(--host[\s"',=]+(0\.0\.0\.0|::)\b)"""          # uvicorn --host 0.0.0.0 / "--host", "0.0.0.0"
    r"""|(\bhost\s*=\s*["'](0\.0\.0\.0|::)["'])"""      # uvicorn.run(host="0.0.0.0")
    r"""|(QDRANT__SERVICE__HOST\s*=\s*["']?(0\.0\.0\.0|::))""",
    re.I,
)


class ComposeLoopbackTests(unittest.TestCase):
    def test_compose_files_are_found(self):
        names = {p.relative_to(REPO_ROOT).as_posix() for p in _compose_files()}
        for rel in ("docker-compose.yml", "docker-compose.vm.yml", "ebm-rag/docker-compose-rag.yml",
                    "llmebm/docker-compose.yml"):
            self.assertIn(rel, names)

    def test_every_published_port_binds_loopback(self):
        for path in _compose_files():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for name, service in (data.get("services") or {}).items():
                for spec in (service or {}).get("ports", []) or []:
                    with self.subTest(file=path.relative_to(REPO_ROOT).as_posix(), service=name, port=spec):
                        self.assertEqual(_host_ip(spec), LOOPBACK)

    def test_every_qdrant_service_loads_the_api_key_file(self):
        found = 0
        for path in _compose_files():
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            for name, service in (data.get("services") or {}).items():
                image = str((service or {}).get("image") or "")
                if "qdrant" not in image:
                    continue
                found += 1
                env_files = service.get("env_file") or []
                env_files = [env_files] if isinstance(env_files, str) else env_files
                with self.subTest(file=path.relative_to(REPO_ROOT).as_posix(), service=name):
                    self.assertTrue(any(str(f).endswith(".env.topic") for f in env_files), env_files)
        self.assertGreaterEqual(found, 2)

    def test_plain_compose_up_is_not_dev_mode(self):
        for path in _compose_files():
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.relative_to(REPO_ROOT).as_posix()):
                self.assertNotRegex(text, r"(?m)^\s*-?\s*ROOTMEDICALS_ENV\s*[=:]\s*['\"]?dev\b")
                self.assertNotRegex(text, r"(?m)^\s*-?\s*ENV\s*=\s*development")
                self.assertNotRegex(text, r"(?m)^\s*-?\s*ROOTMEDICALS_AUTH_DEV_BYPASS\s*[=:]")
                self.assertNotRegex(text, r"--reload\b")


class LauncherLoopbackTests(unittest.TestCase):
    def test_launchers_are_found(self):
        names = {p.relative_to(REPO_ROOT).as_posix() for p in _launcher_files()}
        for rel in ("rootmedicals-control.sh", "llmxx-server/scripts/Start-LLMXX-Server.ps1",
                    "ebm-rag/main_rag.py", "llmebm/main_ebm.py"):
            self.assertIn(rel, names)

    def test_no_launcher_binds_all_interfaces(self):
        for path in _launcher_files():
            text = path.read_text(encoding="utf-8", errors="replace")
            hits = [m.group(0) for m in WILDCARD_BIND.finditer(text)]
            with self.subTest(file=path.relative_to(REPO_ROOT).as_posix()):
                self.assertEqual(hits, [])

    def test_control_script_binds_each_service_to_loopback(self):
        text = (REPO_ROOT / "rootmedicals-control.sh").read_text(encoding="utf-8")
        hosts = re.findall(r"uvicorn\s+\S+\s+--host\s+(\S+)", text)
        self.assertEqual(len(hosts), 3, hosts)
        self.assertEqual(set(hosts), {LOOPBACK})
        self.assertRegex(text, r'export QDRANT__SERVICE__HOST="?127\.0\.0\.1"?')


class ControlScriptQdrantKeyTests(unittest.TestCase):
    """Run the real start() up to the Qdrant step with a fake qdrant binary; no services are launched."""

    def _run(self, env_extra: dict, mode: str = "Live") -> subprocess.CompletedProcess:
        import shutil
        import tempfile

        tmp = pathlib.Path(tempfile.mkdtemp(prefix="rm-ctl-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copy(REPO_ROOT / "rootmedicals-control.sh", tmp / "rootmedicals-control.sh")
        marker = tmp / "qdrant-env.txt"
        fake = tmp / "qdrant"
        fake.write_text(f'#!/bin/bash\nenv | grep -E "^(QDRANT__|ROOTMEDICALS_ENV)" > "{marker}"\n', encoding="utf-8")
        fake.chmod(0o755)
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(tmp)}
        env.update(env_extra)
        proc = subprocess.run(["bash", str(tmp / "rootmedicals-control.sh"), "start", mode], cwd=tmp, env=env,
                              capture_output=True, text=True, timeout=60)
        proc.marker = marker.read_text(encoding="utf-8") if marker.exists() else ""
        return proc

    def setUp(self):
        if sys.platform.startswith("win"):
            self.skipTest("bash launcher")

    def test_qdrant_refuses_to_start_without_api_key(self):
        proc = self._run({})
        self.assertNotEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(proc.marker, "")
        self.assertIn("QDRANT__SERVICE__API_KEY", proc.stdout + proc.stderr)

    def test_qdrant_starts_on_loopback_with_api_key(self):
        proc = self._run({"QDRANT__SERVICE__API_KEY": "synthetic-test-key-0123456789abcdef"})
        import time
        for _ in range(50):
            if proc.marker:
                break
            time.sleep(0.1)
            marker = pathlib.Path(proc.args[1]).parent / "qdrant-env.txt"
            proc.marker = marker.read_text(encoding="utf-8") if marker.exists() else ""
        self.assertIn("QDRANT__SERVICE__HOST=127.0.0.1", proc.marker)
        self.assertIn("QDRANT__SERVICE__API_KEY=synthetic-test-key-0123456789abcdef", proc.marker)

    def test_demo_mode_refuses_non_dev_environment(self):
        proc = self._run({"QDRANT__SERVICE__API_KEY": "synthetic-test-key-0123456789abcdef",
                          "ROOTMEDICALS_ENV": "vm"}, mode="DemoFixture")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("ROOTMEDICALS_ENV=dev", proc.stdout + proc.stderr)


class QdrantClientKeyTests(unittest.TestCase):
    def test_ebm_rag_qdrant_clients_pass_the_api_key(self):
        for rel in ("ebm-rag/rag_core/core3_vector_store/qdrant_client.py",
                    "ebm-rag/rag_core/core3_vector_store/collections.py"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            calls = re.findall(r"QdrantClient\(([^)]*)\)", text)
            with self.subTest(file=rel):
                self.assertTrue(calls)
                for call in calls:
                    self.assertIn("api_key=", call)

    def test_secret_template_lists_qdrant_key_placeholder(self):
        text = (REPO_ROOT / ".env.topic.example").read_text(encoding="utf-8")
        match = re.search(r"^QDRANT__SERVICE__API_KEY=(.*)$", text, re.M)
        self.assertIsNotNone(match)
        self.assertTrue(match.group(1).startswith("replace-with"))


class DemoLauncherEnvTests(unittest.TestCase):
    def test_powershell_demo_launcher_sets_dev_environment(self):
        text = (REPO_ROOT / "llmxx-server/scripts/Start-LLMXX-Server.ps1").read_text(encoding="utf-8")
        self.assertRegex(text, r'\$env:ROOTMEDICALS_ENV\s*=\s*"dev"')


if __name__ == "__main__":
    unittest.main()
