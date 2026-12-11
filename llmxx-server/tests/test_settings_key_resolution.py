"""M0-3 regression tests: settings.py used to read the key VALUE as an env var NAME.

With LLMXX_SERVER_AES256_KEY_B64=<key> set, Settings.aes_key_env_var became <key>, the second
lookup os.environ.get(<key>) returned "", and every AES-GCM envelope failed with
aes_key_unavailable; the patient UID HMAC silently fell back to [REDACTED] the same way.
"""

from __future__ import annotations

import base64
import importlib
import json
import os
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))


def _reload_security_modules():
    from server_app.infra import settings as settings_module
    from server_app.infra import security as security_module

    importlib.reload(settings_module)
    importlib.reload(security_module)
    return settings_module, security_module


class SettingsKeyResolutionTests(unittest.TestCase):
    """M0-3: the configured key value must be used as the key, not looked up as an env var name."""

    def tearDown(self):
        _reload_security_modules()

    def test_aes_envelope_decrypts_with_configured_key(self):
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except Exception:  # pragma: no cover - cryptography is in requirements
            self.fail("cryptography is required for AES envelope tests")
        key = secrets.token_bytes(32)
        nonce = secrets.token_bytes(12)
        inner = {"schema_version": "llmxx-client-local-ocr.v0.1", "patient_uid": "P-1"}
        ciphertext = AESGCM(key).encrypt(nonce, json.dumps(inner).encode("utf-8"), None)
        envelope = {
            "algorithm": "AES-256-GCM",
            "nonce_b64": base64.b64encode(nonce).decode(),
            "ciphertext_b64": base64.b64encode(ciphertext).decode(),
        }
        with patch.dict(os.environ, {"LLMXX_SERVER_AES256_KEY_B64": base64.b64encode(key).decode()}):
            settings_module, security_module = _reload_security_modules()
            self.assertEqual(settings_module.settings.aes_key_env_var, "LLMXX_SERVER_AES256_KEY_B64")
            self.assertEqual(security_module.decrypt_envelope(envelope), inner)

    def test_missing_aes_key_still_fails_closed(self):
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_SERVER_AES256_KEY_B64"}
        with patch.dict(os.environ, env, clear=True):
            _, security_module = _reload_security_modules()
            with self.assertRaises(security_module.SafeIntakeError) as ctx:
                security_module.decrypt_envelope(
                    {"algorithm": "AES-256-GCM", "nonce_b64": "AAAA", "ciphertext_b64": "AAAA"}
                )
            self.assertEqual(ctx.exception.error_code, "aes_key_unavailable")

    def test_patient_uid_is_hmac_when_key_configured(self):
        hmac_key = secrets.token_urlsafe(32)
        with patch.dict(os.environ, {"LLMXX_PATIENT_HMAC_KEY": hmac_key}):
            settings_module, security_module = _reload_security_modules()
            self.assertEqual(settings_module.settings.patient_hmac_key_env_var, "LLMXX_PATIENT_HMAC_KEY")
            ref = security_module.patient_uid_ref("P-12345")
        self.assertTrue(ref.startswith("hmac-sha256:"), ref)
        self.assertNotIn("P-12345", ref)

    def test_patient_uid_redacted_without_key(self):
        env = {k: v for k, v in os.environ.items() if k != "LLMXX_PATIENT_HMAC_KEY"}
        with patch.dict(os.environ, env, clear=True):
            _, security_module = _reload_security_modules()
            self.assertEqual(security_module.patient_uid_ref("P-12345"), "[REDACTED]")

    def test_env_var_name_indirection_only_accepts_names(self):
        hmac_key = secrets.token_urlsafe(32)
        with patch.dict(os.environ, {"LLMXX_PATIENT_HMAC_KEY_ENV_VAR": "CUSTOM_HMAC", "CUSTOM_HMAC": hmac_key}):
            settings_module, security_module = _reload_security_modules()
            self.assertEqual(settings_module.settings.patient_hmac_key_env_var, "CUSTOM_HMAC")
            self.assertTrue(security_module.patient_uid_ref("P-1").startswith("hmac-sha256:"))
        with patch.dict(os.environ, {"LLMXX_PATIENT_HMAC_KEY_ENV_VAR": "not a name/=="}):
            settings_module, _ = _reload_security_modules()
            self.assertEqual(settings_module.settings.patient_hmac_key_env_var, "LLMXX_PATIENT_HMAC_KEY")


if __name__ == "__main__":
    unittest.main()
