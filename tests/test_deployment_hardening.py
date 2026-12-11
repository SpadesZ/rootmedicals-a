"""M0-4 regression tests: published ports bind to loopback; auth secrets are wired but never committed."""

from __future__ import annotations

import pathlib
import re
import unittest

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
LOOPBACK = "127.0.0.1"


def _load(rel: str) -> dict:
    return yaml.safe_load((REPO_ROOT / rel).read_text(encoding="utf-8"))


def _host_ip(port_spec) -> str | None:
    """Return the host IP of a short-syntax port mapping, or None when it binds all interfaces."""
    if isinstance(port_spec, dict):
        return port_spec.get("host_ip")
    parts = str(port_spec).split(":")
    return parts[0] if len(parts) == 3 else None


class ComposeExposureTests(unittest.TestCase):
    def test_vm_compose_binds_every_published_port_to_loopback(self):
        services = _load("docker-compose.vm.yml")["services"]
        published = 0
        for name, service in services.items():
            for spec in service.get("ports", []) or []:
                published += 1
                with self.subTest(service=name, port=spec):
                    self.assertEqual(_host_ip(spec), LOOPBACK)
        self.assertEqual(published, 3)

    def test_vm_compose_has_no_wildcard_binding_text(self):
        text = (REPO_ROOT / "docker-compose.vm.yml").read_text(encoding="utf-8")
        mappings = re.findall(r'^\s*-\s*"([^"]*:\d+)"\s*$', text, re.M)
        self.assertTrue(mappings)
        for mapping in mappings:
            self.assertFalse(mapping.startswith("0.0.0.0:"), mapping)

    def test_vm_compose_documents_tls_reverse_proxy(self):
        text = (REPO_ROOT / "docker-compose.vm.yml").read_text(encoding="utf-8")
        self.assertIn("reverse_proxy 127.0.0.1:", text)
        self.assertIn("TLS", text)

    def test_root_compose_and_qdrant_bind_loopback(self):
        for rel in ("docker-compose.yml",):
            for name, service in _load(rel)["services"].items():
                for spec in service.get("ports", []) or []:
                    with self.subTest(file=rel, service=name, port=spec):
                        self.assertEqual(_host_ip(spec), LOOPBACK)
        qdrant = _load("ebm-rag/docker-compose-rag.yml")["services"]["qdrant"]
        for spec in qdrant.get("ports", []):
            self.assertEqual(_host_ip(spec), LOOPBACK)

    def test_services_that_need_api_keys_load_the_secret_file(self):
        services = _load("docker-compose.vm.yml")["services"]
        for name in ("ebm-rag-engine", "llmxx-server", "llmebm"):
            with self.subTest(service=name):
                self.assertIn(".env.topic", services[name].get("env_file", []))
        root = _load("docker-compose.yml")["services"]
        self.assertIn(".env.topic", root["llmxx-server"]["env_file"])


class SecretTemplateTests(unittest.TestCase):
    KEYS = ("EBM_RAG_API_KEY", "LLMXX_SERVER_API_KEY", "LLMEBM_API_KEY")

    def test_secret_template_lists_auth_keys_with_placeholders_only(self):
        text = (REPO_ROOT / ".env.topic.example").read_text(encoding="utf-8")
        for key in self.KEYS:
            match = re.search(rf"^{key}=(.*)$", text, re.M)
            self.assertIsNotNone(match, key)
            self.assertTrue(match.group(1).startswith("replace-with"), key)

    def test_tracked_profiles_hold_no_auth_secret_values(self):
        for rel in ("env-profiles/dev.env", "env-profiles/vm.env", ".env.example", "docker-compose.vm.yml",
                    "docker-compose.yml"):
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            for key in self.KEYS:
                with self.subTest(file=rel, key=key):
                    self.assertIsNone(re.search(rf"^\s*-?\s*{key}\s*=\s*\S", text, re.M))
            self.assertIsNone(re.search(r"^\s*ROOTMEDICALS_AUTH_DEV_BYPASS\s*=", text, re.M), rel)

    def test_secret_files_are_gitignored(self):
        text = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".env.*", text)
        self.assertIn("!.env.*.example", text)


if __name__ == "__main__":
    unittest.main()
