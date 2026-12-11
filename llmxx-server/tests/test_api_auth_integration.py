"""M0-1 end-to-end check against the real llmxx-server FastAPI app.

Needs FastAPI + httpx (installed in CI from requirements-ci.txt). Where they are absent the module
is skipped; the same behaviour is covered without FastAPI by test_security_hardening.py.
"""

from __future__ import annotations

import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api.main import app  # noqa: E402


class ApiAuthIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.client = TestClient(app)

    def test_health_is_open_without_configuration(self):
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_SERVER_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(self.client.get("/api/health").status_code, 200)

    def test_patient_data_routes_fail_closed_when_unconfigured(self):
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_SERVER_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            self.assertEqual(self.client.get("/api/demo/latest").status_code, 503)
            self.assertEqual(self.client.post("/api/intake", json={}).status_code, 503)
            self.assertEqual(self.client.get("/openapi.json").status_code, 503)

    def test_key_required_and_accepted(self):
        with patch.dict(os.environ, {"LLMXX_SERVER_API_KEY": self.key}):
            self.assertEqual(self.client.get("/api/sessions/does-not-exist").status_code, 401)
            self.assertEqual(
                self.client.get("/api/sessions/does-not-exist", headers={"X-API-Key": "x" * 40}).status_code, 401
            )
            response = self.client.get("/api/sessions/does-not-exist", headers={"X-API-Key": self.key})
            self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
