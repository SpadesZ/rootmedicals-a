# 模組定位: RootMedicals 服務間與管理端 API 的 API key 驗證（純 ASGI，無 FastAPI 相依）。
# 主要責任: 預設拒絕（default-deny）所有非公開路徑；以常數時間比對 X-API-Key；未設定金鑰時 fail closed。
# 呼叫來源: ebm-rag main_rag.py 與 llmxx-server api/main.py 以 app.add_middleware 掛載；
#   llmebm app/endpoint_auth.py 以 FastAPI dependency 逐路由使用同一組判斷（M4-6）。
# 輸入契約: ASGI scope 的 method/path/headers；金鑰只從環境變數讀取，不從 request、檔案或 query string 讀取。
# 輸出契約: 公開路徑或金鑰正確時放行；否則回 401（金鑰缺失/錯誤）或 503（伺服器未設定金鑰）JSON。
# 安全邊界: 不記錄、不回傳金鑰值；dev bypass 只在 ROOTMEDICALS_ENV 為 local/dev/development/test 且明確開啟時生效。
# 維護提醒: 本檔在 ebm-rag、llmxx-server、llmebm 各有一份且必須逐位元組相同
#   （llmxx-server/tests/test_security_hardening.py 與 llmebm/tests/test_endpoint_auth.py 會比對）。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import hmac
import json
import logging
import os
from dataclasses import dataclass
from http.cookies import CookieError, SimpleCookie
from typing import Any, Awaitable, Callable, Iterable, Mapping

LOGGER = logging.getLogger("rootmedicals.auth")

API_KEY_HEADER = "x-api-key"
API_KEY_COOKIE = "rm_api_key"
DEV_BYPASS_ENV = "ROOTMEDICALS_AUTH_DEV_BYPASS"
ENVIRONMENT_ENV = "ROOTMEDICALS_ENV"
DEV_ENVIRONMENTS = frozenset({"local", "dev", "development", "test"})
MIN_KEY_LENGTH = 24
_PLACEHOLDER_MARKERS = ("replace-with", "changeme", "change-me", "your-key", "<")
_SAFE_METHODS = frozenset({"GET", "HEAD"})
_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})


@dataclass(frozen=True)
class AuthDecision:
    allowed: bool
    status_code: int
    reason: str


@dataclass(frozen=True)
class PublicRoute:
    """A route reachable without a key: exact match, or (prefix=True, path ending in '/') a subtree."""

    path: str
    prefix: bool = False
    methods: frozenset = _SAFE_METHODS

    def matches(self, method: str, path: str) -> bool:
        if method.upper() not in self.methods:
            return False
        if self.prefix:
            return self.path.endswith("/") and path.startswith(self.path) and len(path) > len(self.path)
        return path == self.path


def configured_api_key(env_name: str, environ: Mapping[str, str] | None = None) -> str | None:
    """Return the configured key, or None when it is missing, too short or an obvious placeholder."""
    env = os.environ if environ is None else environ
    value = str(env.get(env_name, "") or "").strip()
    if not value:
        return None
    lowered = value.lower()
    if len(value) < MIN_KEY_LENGTH or any(marker in lowered for marker in _PLACEHOLDER_MARKERS):
        return None
    return value


def dev_bypass_enabled(environ: Mapping[str, str] | None = None) -> bool:
    """The unauthenticated dev mode needs BOTH an explicit flag and a non-production environment label."""
    env = os.environ if environ is None else environ
    flag = str(env.get(DEV_BYPASS_ENV, "") or "").strip().lower() in _TRUE_VALUES
    environment = str(env.get(ENVIRONMENT_ENV, "") or "").strip().lower()
    return flag and environment in DEV_ENVIRONMENTS


def keys_match(provided: str | None, configured: str | None) -> bool:
    if not provided or not configured:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), configured.encode("utf-8"))


def evaluate_api_key(provided: str | None, *, configured: str | None, dev_bypass: bool) -> AuthDecision:
    """Pure decision function. A configured key is always enforced, even when the dev flag is set."""
    if configured:
        if keys_match(provided, configured):
            return AuthDecision(True, 200, "api_key_ok")
        return AuthDecision(False, 401, "invalid_or_missing_api_key")
    if dev_bypass:
        return AuthDecision(True, 200, "dev_bypass_unauthenticated")
    return AuthDecision(False, 503, "auth_not_configured")


def path_is_suspicious(path: str) -> bool:
    """Paths with dot segments or empty segments never qualify for a public rule."""
    if "\\" in path or "//" in path or "\x00" in path:
        return True
    segments = path.split("/")
    return any(segment in {".", ".."} for segment in segments)


def is_public_route(method: str, path: str, public_routes: Iterable[PublicRoute]) -> bool:
    if path_is_suspicious(path):
        return False
    return any(route.matches(method, path) for route in public_routes)


def _header_map(raw_headers: Iterable[tuple[bytes, bytes]]) -> dict[str, str]:
    headers: dict[str, str] = {}
    for name, value in raw_headers or []:
        try:
            headers[name.decode("latin-1").lower()] = value.decode("latin-1")
        except Exception:
            continue
    return headers


def _cookie_value(cookie_header: str, name: str) -> str | None:
    if not cookie_header:
        return None
    try:
        jar = SimpleCookie()
        jar.load(cookie_header)
    except CookieError:
        return None
    morsel = jar.get(name)
    return morsel.value if morsel is not None else None


def extract_api_key(
    method: str,
    path: str,
    headers: Mapping[str, str],
    cookie_paths: Iterable[str] = (),
) -> str | None:
    """Header first. A cookie is accepted only for read-only requests under explicit prefixes (e.g. <img> loads)."""
    header_value = str(headers.get(API_KEY_HEADER, "") or "").strip()
    if header_value:
        return header_value
    if method.upper() in _SAFE_METHODS and not path_is_suspicious(path):
        if any(path.startswith(prefix) for prefix in cookie_paths):
            return _cookie_value(headers.get("cookie", ""), API_KEY_COOKIE)
    return None


def authorize_request(
    method: str,
    path: str,
    headers: Mapping[str, str],
    *,
    key_env: str,
    public_routes: Iterable[PublicRoute],
    cookie_paths: Iterable[str] = (),
    environ: Mapping[str, str] | None = None,
) -> AuthDecision:
    if is_public_route(method, path, public_routes):
        return AuthDecision(True, 200, "public_route")
    return evaluate_api_key(
        extract_api_key(method, path, headers, cookie_paths),
        configured=configured_api_key(key_env, environ),
        dev_bypass=dev_bypass_enabled(environ),
    )


def denial_body(decision: AuthDecision, key_env: str) -> dict[str, Any]:
    if decision.status_code == 503:
        message = f"Server authentication is not configured ({key_env} is unset or too weak); request refused."
    else:
        message = "A valid X-API-Key header is required."
    return {"ok": False, "status": "unauthorized", "error_code": decision.reason, "message": message}


class ApiKeyAuthMiddleware:
    """Default-deny ASGI middleware. Every HTTP/WebSocket path needs a key unless listed in public_routes."""

    def __init__(
        self,
        app: Callable[..., Awaitable[None]],
        *,
        key_env: str,
        public_routes: Iterable[PublicRoute] = (),
        cookie_paths: Iterable[str] = (),
        service_name: str = "service",
        environ: Mapping[str, str] | None = None,
    ) -> None:
        self.app = app
        self.key_env = key_env
        self.public_routes = tuple(public_routes)
        self.cookie_paths = tuple(cookie_paths)
        self.service_name = service_name
        self._environ = environ
        self._bypass_warned = False
        self._log_startup_state()

    def _log_startup_state(self) -> None:
        if configured_api_key(self.key_env, self._environ):
            LOGGER.info("[%s] API key authentication enabled (%s).", self.service_name, self.key_env)
        elif dev_bypass_enabled(self._environ):
            self._warn_bypass()
        else:
            LOGGER.error(
                "[%s] %s is not configured or too weak; all protected endpoints will return 503 (fail closed).",
                self.service_name,
                self.key_env,
            )

    def _warn_bypass(self) -> None:
        if self._bypass_warned:
            return
        self._bypass_warned = True
        banner = "!" * 78
        LOGGER.warning(
            "\n%s\n[%s] AUTHENTICATION DISABLED by %s=1 in a %s environment.\n"
            "Every protected endpoint is reachable WITHOUT a key. Never use this outside local development.\n%s",
            banner,
            self.service_name,
            DEV_BYPASS_ENV,
            ENVIRONMENT_ENV,
            banner,
        )

    async def __call__(self, scope, receive, send) -> None:
        scope_type = scope.get("type")
        if scope_type not in {"http", "websocket"}:
            await self.app(scope, receive, send)
            return
        method = "GET" if scope_type == "websocket" else str(scope.get("method") or "GET").upper()
        path = str(scope.get("path") or "/")
        decision = authorize_request(
            method,
            path,
            _header_map(scope.get("headers") or []),
            key_env=self.key_env,
            public_routes=self.public_routes,
            cookie_paths=self.cookie_paths,
            environ=self._environ,
        )
        if decision.allowed:
            if decision.reason == "dev_bypass_unauthenticated":
                self._warn_bypass()
            await self.app(scope, receive, send)
            return
        if scope_type == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        body = json.dumps(denial_body(decision, self.key_env)).encode("utf-8")
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
            (b"cache-control", b"no-store"),
        ]
        if decision.status_code == 401:
            headers.append((b"www-authenticate", b'ApiKey header="X-API-Key"'))
        await send({"type": "http.response.start", "status": decision.status_code, "headers": headers})
        await send({"type": "http.response.body", "body": body})


def outbound_auth_headers(key_env: str, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Headers a service client adds when calling a protected RootMedicals service."""
    env = os.environ if environ is None else environ
    value = str(env.get(key_env, "") or "").strip()
    return {"X-API-Key": value} if value else {}
