# 模組定位: SAI 稽核 r1（M-4、M-5）llmxx-server 路由清單測試。
# 主要責任:
#   1. M0-1／SAI 第 7 節「所有服務沒設金鑰就拒絕」：列舉 app.routes 的每一條路由（含 FastAPI 自帶的
#      /openapi.json、/docs、/redoc 與 /static 掛載），不帶金鑰實際送一次請求；不在公開白名單的一律 401，
#      金鑰沒設定時一律 503。新增路由卻沒有分類，這個測試就會失敗。
#   2. SAI PB-01「系統不做臨床決定、不寫回 HIS、不開醫囑」：會寫入的 HTTP 方法（POST／PUT／PATCH／DELETE）
#      只能是 intake、醫師回饋，以及 middleware 處理的 /auth/session（換 session cookie）。沒有其他寫入路由。
# 輸入契約: 真的 llmxx-server FastAPI app（TestClient）；金鑰是測試時產生的隨機值；不連網、不呼叫模型。
# 維護提醒: 新增路由時，在 PUBLIC_ROUTES（必須是不含病人資料的唯讀頁）或「需要金鑰」之間做明確選擇，
#   會寫入的路由還要更新 WRITE_ROUTES 並在 SAI PB-01 說明為什麼不是臨床決定或 HIS 寫回。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import os
import re
import secrets
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.routing import APIRoute  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from starlette.routing import Mount, Route  # noqa: E402

SERVER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER_ROOT))

from server_app.api import main  # noqa: E402
from server_app.infra import service_auth  # noqa: E402

KEY_ENV = main.LLMXX_SERVER_API_KEY_ENV
AUTH_ENV_KEYS = (KEY_ENV, "ROOTMEDICALS_AUTH_DEV_BYPASS", "ROOTMEDICALS_ENV")

# 公開白名單：只有健康檢查、根路徑轉址、不含資料的結果頁外殼與靜態資源。
PUBLIC_ROUTES = {
    ("GET", "/api/health"),
    ("GET", "/"),
    ("GET", "/demo/latest"),
    ("GET", "/static/{path}"),
}

# PB-01：允許的寫入路由。/auth/session 不是 app.routes 裡的路由，由 ApiKeyAuthMiddleware 處理。
WRITE_ROUTES = {
    ("POST", "/api/intake"),
    ("POST", "/api/sessions/{session_id}/feedback"),
}
WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def route_inventory() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for route in main.app.routes:
        if isinstance(route, Mount):
            found.add(("GET", route.path.rstrip("/") + "/{path}"))
            continue
        if isinstance(route, (APIRoute, Route)):
            for method in route.methods or ():
                if method == "HEAD":
                    continue
                found.add((method, route.path))
    return found


def concrete(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "RM_ABCDEF12", path)


def _env(**values):
    base = {k: v for k, v in os.environ.items() if k not in AUTH_ENV_KEYS}
    base.update(values)
    return patch.dict(os.environ, base, clear=True)


class RouteInventoryTests(unittest.TestCase):
    def setUp(self):
        self.key = secrets.token_urlsafe(32)
        self.client = TestClient(main.app)

    def _call(self, method: str, path: str, **kwargs):
        return self.client.request(method, concrete(path), **kwargs)

    def test_inventory_is_the_known_route_set(self):
        inventory = route_inventory()
        # 防止列舉方式壞掉而「什麼都沒檢查」。
        self.assertGreaterEqual(len(inventory), 14)
        self.assertTrue(PUBLIC_ROUTES <= inventory, PUBLIC_ROUTES - inventory)
        self.assertTrue(WRITE_ROUTES <= inventory, WRITE_ROUTES - inventory)

    def test_every_route_outside_the_public_allowlist_needs_a_key(self):
        with _env(**{KEY_ENV: self.key}):
            for method, path in sorted(route_inventory()):
                if (method, path) in PUBLIC_ROUTES:
                    continue
                with self.subTest(route=f"{method} {path}"):
                    response = self._call(method, path, json={})
                    self.assertEqual(response.status_code, 401, f"{method} {path} answered without a key")

    def test_every_route_outside_the_public_allowlist_fails_closed_when_unconfigured(self):
        with _env():
            for method, path in sorted(route_inventory()):
                if (method, path) in PUBLIC_ROUTES:
                    continue
                with self.subTest(route=f"{method} {path}"):
                    self.assertEqual(self._call(method, path, json={}).status_code, 503)

    def test_wrong_key_is_rejected_on_every_protected_route(self):
        with _env(**{KEY_ENV: self.key}):
            for method, path in sorted(route_inventory()):
                if (method, path) in PUBLIC_ROUTES:
                    continue
                with self.subTest(route=f"{method} {path}"):
                    response = self._call(method, path, json={}, headers={"X-API-Key": "x" * 40})
                    self.assertEqual(response.status_code, 401)

    def test_public_allowlist_matches_the_middleware_configuration(self):
        for method, path in PUBLIC_ROUTES:
            with self.subTest(route=f"{method} {path}"):
                self.assertTrue(service_auth.is_public_route(method, concrete(path), main.LLMXX_PUBLIC_ROUTES))
        for method, path in route_inventory() - PUBLIC_ROUTES:
            with self.subTest(route=f"{method} {path}"):
                self.assertFalse(service_auth.is_public_route(method, concrete(path), main.LLMXX_PUBLIC_ROUTES))

    def test_public_routes_are_read_only(self):
        for method, _path in PUBLIC_ROUTES:
            self.assertNotIn(method, WRITE_METHODS)


class NoClinicalDecisionWritePathTests(unittest.TestCase):
    """SAI PB-01: the only write endpoints are intake (doctor's own capture) and the doctor's feedback."""

    def test_only_intake_and_feedback_accept_writes(self):
        writes = {(m, p) for m, p in route_inventory() if m in WRITE_METHODS}
        self.assertEqual(writes, WRITE_ROUTES)

    def test_no_route_names_a_his_write_or_an_order(self):
        for _method, path in route_inventory():
            with self.subTest(path=path):
                self.assertNotRegex(path.lower(), r"(^|/)(his|order|orders|prescri\w*|writeback|write-back)(/|$)")

    def test_session_cookie_exchange_is_the_middleware_path_not_an_app_route(self):
        self.assertEqual(service_auth.SESSION_PATH, "/auth/session")
        self.assertNotIn(service_auth.SESSION_PATH, {p for _m, p in route_inventory()})


if __name__ == "__main__":
    unittest.main()
