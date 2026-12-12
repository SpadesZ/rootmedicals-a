# 模組定位: RootMedicals 服務間與管理端 API 的 API key 驗證（純 ASGI，無 FastAPI 相依）。
# 主要責任: 預設拒絕（default-deny）所有非公開路徑；以常數時間比對 X-API-Key；未設定金鑰時 fail closed。
# 呼叫來源: ebm-rag main_rag.py 與 llmxx-server api/main.py 以 app.add_middleware 掛載；
#   llmebm app/endpoint_auth.py 以 FastAPI dependency 逐路由使用同一組判斷（M4-6）。
# 輸入契約: ASGI scope 的 method/path/headers；金鑰只從環境變數讀取，不從 request、檔案或 query string 讀取。
# 輸出契約: 公開路徑或金鑰正確時放行；否則回 401（金鑰缺失/錯誤）或 503（伺服器未設定金鑰）JSON。
# 安全邊界: 不記錄、不回傳金鑰值；dev bypass 只在 ROOTMEDICALS_ENV 為 local/dev/development/test 且明確開啟時生效。
# Round 2 M5-6（2026-12-11, v0.2，審查 F5）:
#   1. 具名、可撤銷的 client key：ROOTMEDICALS_CLIENT_KEYS_FILE 指向 JSON 登錄檔，只存每把金鑰的 SHA-256、
#      client_id、可用的服務（key_env 名稱或 "*"）與 revoked 旗標；每次請求依檔案 mtime 重新載入，撤銷即時生效。
#      主金鑰（key_env）仍可用，身分記為 service-master-key（給服務間呼叫用）。
#   2. 稽核身分：驗證通過後把 client_id 放進 contextvar（current_client_id()）與 scope["state"]，
#      ebm-rag / llmxx-server 的稽核紀錄寫入 client_id。
#   3. 瀏覽器不再保存金鑰：POST /auth/session（帶 X-API-Key）換到伺服器簽發的 HttpOnly、SameSite=Strict
#      session cookie（rm_session，內容是 HMAC 簽章的 client_id+到期時間，不是金鑰）。舊的 JS 可讀
#      rm_api_key cookie 一律不再接受。session cookie 可用於：帶 X-RM-Session header 的請求（CSRF 防護），
#      或 cookie_paths 底下的 GET/HEAD（<img> 載入）。client 被撤銷或主金鑰輪替時，session 立即失效。
# Round 2 Fix-2（2026-12-11, v0.3，審查 N8）: DELETE /auth/session 會在伺服器端撤銷該 session token
#   （以 token 的隨機 nonce 記入行程內撤銷表，保留到 token 原本的到期時間）。限制：撤銷表在記憶體中，
#   服務重啟後消失（token 最長 12 小時仍會自然到期）；多 worker 部署時只有收到 DELETE 的那個行程知道。
#   要立即全面失效仍需撤銷 client 或輪替主金鑰。
# Round 3 Fix-3（2026-12-12, v0.4，瀏覽器 e2e 發現）: session cookie 名稱依服務分開（rm_session_<服務>，
#   由 key_env 推導，例如 EBM_RAG_API_KEY → rm_session_ebm_rag）。瀏覽器的 cookie 不分 port，三個服務在同一台主機
#   （compose 綁 127.0.0.1 不同 port）時，原本同名的 rm_session 會互相覆蓋：登入 ebm-rag 之後 llmebm 的 Medpilot
#   又要求重新登入。token 本來就用各服務自己的金鑰簽章，改名不改變任何驗證規則。
# Round 3 Fix-4（2026-12-12, v0.5，審查 r3a L5）: POST /auth/session 依來源 IP 限制錯誤次數：5 分鐘內錯 10 次
#   之後回 429（too_many_attempts，附 Retry-After），直到最早那次錯誤滿 5 分鐘；登入成功會清掉該 IP 的紀錄。
#   限制：計數在行程記憶體內（重啟歸零、多 worker 各算各的）；放在反向代理後面時所有人共用代理的 IP，
#   正式部署應在代理層另設限流。
# 維護提醒: 本檔在 ebm-rag、llmxx-server、llmebm 各有一份且必須逐位元組相同
#   （llmxx-server/tests/test_security_hardening.py 與 llmebm/tests/test_endpoint_auth.py 會比對）。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import base64
import contextvars
import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from dataclasses import dataclass
from http.cookies import CookieError, SimpleCookie
from typing import Any, Awaitable, Callable, Iterable, Mapping

LOGGER = logging.getLogger("rootmedicals.auth")

API_KEY_HEADER = "x-api-key"
# 舊版 auth_fetch.js 把金鑰寫進這個 JS 可讀 cookie（審查 F5）；v0.2 起伺服器不再接受它。
API_KEY_COOKIE = "rm_api_key"
SESSION_COOKIE = "rm_session"  # prefix; the real cookie name is per service: session_cookie_name(key_env)
SESSION_HEADER = "x-rm-session"
SESSION_PATH = "/auth/session"
SESSION_TTL_ENV = "ROOTMEDICALS_SESSION_TTL_SECONDS"
DEFAULT_SESSION_TTL_SECONDS = 8 * 3600
CLIENT_KEYS_FILE_ENV = "ROOTMEDICALS_CLIENT_KEYS_FILE"
MASTER_CLIENT_ID = "service-master-key"
DEV_BYPASS_CLIENT_ID = "dev-bypass-unauthenticated"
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
    client_id: str | None = None


_CURRENT_CLIENT: contextvars.ContextVar = contextvars.ContextVar("rootmedicals_client_id", default=None)


def current_client_id() -> str | None:
    """client_id of the request being handled (set by the middleware / llmebm dependency), for audit records."""
    return _CURRENT_CLIENT.get()


def set_current_client_id(client_id: str | None):
    """Returns a token for _CURRENT_CLIENT.reset(); used by the middleware and llmebm's route dependency."""
    return _CURRENT_CLIENT.set(client_id)


def reset_current_client_id(token) -> None:
    _CURRENT_CLIENT.reset(token)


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


def key_fingerprint(key: str) -> str:
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


class ClientKeyRegistry:
    """Named, revocable client keys from a JSON file that stores only SHA-256 fingerprints.

    File shape: {"clients": [{"client_id": "ward-3-workstation", "sha256": "<hex>",
                              "services": ["LLMXX_SERVER_API_KEY"] | ["*"], "revoked": false}]}
    The file is re-read whenever its mtime/size changes, so revocation needs no restart.
    An unreadable or malformed file yields no clients (fail closed) and is logged.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._signature: tuple | None = None
        self._clients: tuple = ()

    def _load(self, path: str) -> tuple:
        try:
            stat = os.stat(path)
        except OSError:
            self._signature, self._clients = None, ()
            return ()
        signature = (path, stat.st_mtime_ns, stat.st_size)
        with self._lock:
            if signature == self._signature:
                return self._clients
            clients = []
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                for entry in data.get("clients", []) if isinstance(data, dict) else []:
                    if not isinstance(entry, dict):
                        continue
                    client_id = str(entry.get("client_id") or "").strip()
                    digest = str(entry.get("sha256") or "").strip().lower()
                    services = entry.get("services") or []
                    if not client_id or len(digest) != 64 or client_id in {MASTER_CLIENT_ID, DEV_BYPASS_CLIENT_ID}:
                        continue
                    clients.append((client_id[:80], digest, frozenset(str(x) for x in services),
                                    bool(entry.get("revoked"))))
            except (OSError, ValueError, AttributeError) as exc:
                LOGGER.error("Client key registry %s unreadable (%s); no named client keys accepted.",
                             path, type(exc).__name__)
                clients = []
            self._signature, self._clients = signature, tuple(clients)
            return self._clients

    def entries(self, environ: Mapping[str, str] | None = None) -> tuple:
        env = os.environ if environ is None else environ
        path = str(env.get(CLIENT_KEYS_FILE_ENV, "") or "").strip()
        return self._load(path) if path else ()

    def lookup(self, provided: str | None, key_env: str, environ: Mapping[str, str] | None = None) -> str | None:
        if not provided or len(provided) < MIN_KEY_LENGTH:
            return None
        digest = key_fingerprint(provided)
        found = None
        for client_id, stored, services, revoked in self.entries(environ):
            match = hmac.compare_digest(digest, stored)
            if match and not revoked and ("*" in services or key_env in services):
                found = client_id
        return found

    def is_active(self, client_id: str, key_env: str, environ: Mapping[str, str] | None = None) -> bool:
        return any(cid == client_id and not revoked and ("*" in services or key_env in services)
                   for cid, _digest, services, revoked in self.entries(environ))


CLIENT_REGISTRY = ClientKeyRegistry()


def identify_api_key(provided: str | None, *, key_env: str, configured: str | None,
                     environ: Mapping[str, str] | None = None) -> str | None:
    """client_id for a presented key: the master key, or an active named key allowed on this service."""
    if not provided or not configured:
        return None
    if keys_match(provided, configured):
        return MASTER_CLIENT_ID
    return CLIENT_REGISTRY.lookup(provided, key_env, environ)


def client_is_active(client_id: str | None, *, key_env: str, environ: Mapping[str, str] | None = None) -> bool:
    if not client_id or not configured_api_key(key_env, environ):
        return False
    if client_id == MASTER_CLIENT_ID:
        return True
    return CLIENT_REGISTRY.is_active(client_id, key_env, environ)


def session_ttl_seconds(environ: Mapping[str, str] | None = None) -> int:
    env = os.environ if environ is None else environ
    try:
        value = int(str(env.get(SESSION_TTL_ENV, "") or DEFAULT_SESSION_TTL_SECONDS))
    except ValueError:
        value = DEFAULT_SESSION_TTL_SECONDS
    return max(300, min(value, 12 * 3600))


def _session_secret(key_env: str, environ: Mapping[str, str] | None = None) -> bytes | None:
    master = configured_api_key(key_env, environ)
    if not master:
        return None
    return hmac.new(master.encode("utf-8"), b"rootmedicals-session-v1|" + key_env.encode("utf-8"),
                    hashlib.sha256).digest()


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def issue_session_token(client_id: str, *, key_env: str, environ: Mapping[str, str] | None = None,
                        now: float | None = None) -> str | None:
    """Signed, expiring session token. It carries the client_id, never the key."""
    secret = _session_secret(key_env, environ)
    if not secret or not client_id:
        return None
    expires = int((time.time() if now is None else now) + session_ttl_seconds(environ))
    body = f"v1.{_b64(client_id.encode('utf-8'))}.{expires}.{secrets.token_urlsafe(12)}"
    signature = _b64(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    return f"{body}.{signature}"


# 審查 N8：伺服器端 session 撤銷表。key 是 (key_env, nonce)，值是 token 原本的到期時間（過期即清掉）。
_REVOKED_SESSIONS: dict[tuple[str, str], int] = {}
_REVOKED_LOCK = threading.Lock()


def _signed_session_parts(token: str | None, *, key_env: str, environ: Mapping[str, str] | None = None,
                          now: float | None = None) -> tuple[str, int, str] | None:
    """(client_id, expires, nonce) of a correctly signed, unexpired token; otherwise None."""
    secret = _session_secret(key_env, environ)
    if not secret or not token:
        return None
    parts = str(token).split(".")
    if len(parts) != 5 or parts[0] != "v1":
        return None
    try:
        body = ".".join(parts[:4])
        expected = _b64(hmac.new(secret, body.encode("ascii"), hashlib.sha256).digest())
    except UnicodeEncodeError:
        return None
    if not hmac.compare_digest(expected, parts[4]):
        return None
    try:
        client_id = _unb64(parts[1]).decode("utf-8")
        expires = int(parts[2])
    except (ValueError, UnicodeDecodeError):
        return None
    if expires < (time.time() if now is None else now):
        return None
    return client_id, expires, parts[3]


def session_is_revoked(nonce: str, *, key_env: str, now: float | None = None) -> bool:
    current = time.time() if now is None else now
    with _REVOKED_LOCK:
        for key in [k for k, expires in _REVOKED_SESSIONS.items() if expires < current]:
            _REVOKED_SESSIONS.pop(key, None)
        return (key_env, nonce) in _REVOKED_SESSIONS


def revoke_session_token(token: str | None, *, key_env: str, environ: Mapping[str, str] | None = None,
                         now: float | None = None) -> bool:
    """Server-side sign-out: a correctly signed, unexpired token is refused from now on (until it expires)."""
    parsed = _signed_session_parts(token, key_env=key_env, environ=environ, now=now)
    if parsed is None:
        return False
    _client_id, expires, nonce = parsed
    with _REVOKED_LOCK:
        _REVOKED_SESSIONS[(key_env, nonce)] = expires
    return True


def verify_session_token(token: str | None, *, key_env: str, environ: Mapping[str, str] | None = None,
                         now: float | None = None) -> str | None:
    """client_id of a valid, unexpired, unrevoked token whose client is still active; otherwise None."""
    parsed = _signed_session_parts(token, key_env=key_env, environ=environ, now=now)
    if parsed is None:
        return None
    client_id, _expires, nonce = parsed
    if session_is_revoked(nonce, key_env=key_env, now=now):
        return None
    return client_id if client_is_active(client_id, key_env=key_env, environ=environ) else None


def evaluate_api_key(provided: str | None, *, configured: str | None, dev_bypass: bool,
                     key_env: str | None = None, environ: Mapping[str, str] | None = None) -> AuthDecision:
    """Pure decision function. A configured key is always enforced, even when the dev flag is set.

    With key_env, named client keys from the registry are accepted too (M5-6); the result names the client.
    """
    if configured:
        client_id = (identify_api_key(provided, key_env=key_env, configured=configured, environ=environ)
                     if key_env else (MASTER_CLIENT_ID if keys_match(provided, configured) else None))
        if client_id:
            return AuthDecision(True, 200, "api_key_ok", client_id)
        return AuthDecision(False, 401, "invalid_or_missing_api_key")
    if dev_bypass:
        return AuthDecision(True, 200, "dev_bypass_unauthenticated", DEV_BYPASS_CLIENT_ID)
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
    """Only the X-API-Key header carries a key. The legacy JS-readable rm_api_key cookie is ignored (M5-6 / F5)."""
    header_value = str(headers.get(API_KEY_HEADER, "") or "").strip()
    return header_value or None


def session_cookie_name(key_env: str) -> str:
    """rm_session_<service>: browsers share cookies across ports, so each service needs its own name."""
    slug = "".join(ch if ch.isalnum() else "_" for ch in str(key_env or "").lower()).strip("_")
    if slug.endswith("_api_key"):
        slug = slug[: -len("_api_key")]
    return f"{SESSION_COOKIE}_{slug or 'default'}"


def extract_session_token(method: str, path: str, headers: Mapping[str, str],
                          cookie_paths: Iterable[str] = (), *, key_env: str = "") -> str | None:
    """The HttpOnly session cookie counts when the request carries X-RM-Session (a header a cross-site form
    cannot send), or for GET/HEAD under cookie_paths (e.g. <img> loads)."""
    if path_is_suspicious(path):
        return None
    token = _cookie_value(headers.get("cookie", ""), session_cookie_name(key_env))
    if not token:
        return None
    if str(headers.get(SESSION_HEADER, "") or "").strip():
        return token
    if method.upper() in _SAFE_METHODS and any(path.startswith(prefix) for prefix in cookie_paths):
        return token
    return None


def authenticate(
    method: str,
    path: str,
    headers: Mapping[str, str],
    *,
    key_env: str,
    cookie_paths: Iterable[str] = (),
    environ: Mapping[str, str] | None = None,
) -> AuthDecision:
    """X-API-Key (master or named client key) first, then a valid server-issued session cookie."""
    provided = extract_api_key(method, path, headers, cookie_paths)
    decision = evaluate_api_key(
        provided,
        configured=configured_api_key(key_env, environ),
        dev_bypass=dev_bypass_enabled(environ),
        key_env=key_env,
        environ=environ,
    )
    if decision.allowed or decision.status_code != 401 or provided:
        return decision
    client_id = verify_session_token(extract_session_token(method, path, headers, cookie_paths, key_env=key_env),
                                     key_env=key_env, environ=environ)
    if client_id:
        return AuthDecision(True, 200, "session_ok", client_id)
    return decision


def _request_is_https(headers: Mapping[str, str], scheme: str = "") -> bool:
    forwarded = str(headers.get("x-forwarded-proto", "") or "").split(",")[0].strip().lower()
    return scheme.lower() in {"https", "wss"} or forwarded == "https"


def session_cookie_header(token: str, *, secure: bool, environ: Mapping[str, str] | None = None,
                          key_env: str = "") -> str:
    parts = [f"{session_cookie_name(key_env)}={token}", "Path=/", f"Max-Age={session_ttl_seconds(environ)}", "HttpOnly",
             "SameSite=Strict"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def clear_session_cookie_header(*, secure: bool, key_env: str = "") -> str:
    parts = [f"{session_cookie_name(key_env)}=", "Path=/", "Max-Age=0", "HttpOnly", "SameSite=Strict"]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


SIGNIN_FAILURE_LIMIT = 10
SIGNIN_FAILURE_WINDOW_SECONDS = 300
_SIGNIN_FAILURES_MAX_CLIENTS = 10000
_SIGNIN_FAILURES: dict[str, list[float]] = {}
_SIGNIN_LOCK = threading.Lock()


def _signin_retry_after(client_ip: str, now: float) -> int:
    """Seconds until this address may try again (0 = allowed). Prunes old failures as a side effect."""
    if not client_ip:
        return 0
    with _SIGNIN_LOCK:
        recent = [t for t in _SIGNIN_FAILURES.get(client_ip, []) if now - t < SIGNIN_FAILURE_WINDOW_SECONDS]
        if recent:
            _SIGNIN_FAILURES[client_ip] = recent
        else:
            _SIGNIN_FAILURES.pop(client_ip, None)
        if len(recent) < SIGNIN_FAILURE_LIMIT:
            return 0
        return max(1, int(SIGNIN_FAILURE_WINDOW_SECONDS - (now - recent[0])) + 1)


def _record_signin_result(client_ip: str, ok: bool, now: float) -> None:
    if not client_ip:
        return
    with _SIGNIN_LOCK:
        if ok:
            _SIGNIN_FAILURES.pop(client_ip, None)
            return
        if client_ip not in _SIGNIN_FAILURES and len(_SIGNIN_FAILURES) >= _SIGNIN_FAILURES_MAX_CLIENTS:
            # Bounded memory: drop the address whose newest failure is oldest.
            oldest = min(_SIGNIN_FAILURES, key=lambda ip: _SIGNIN_FAILURES[ip][-1])
            _SIGNIN_FAILURES.pop(oldest, None)
        _SIGNIN_FAILURES.setdefault(client_ip, []).append(now)


def reset_signin_failures() -> None:
    """Test helper: forget all recorded sign-in failures."""
    with _SIGNIN_LOCK:
        _SIGNIN_FAILURES.clear()


def session_endpoint_response(method: str, headers: Mapping[str, str], *, key_env: str, scheme: str = "",
                              environ: Mapping[str, str] | None = None,
                              client_ip: str = "") -> tuple[int, dict, list[tuple[str, str]]]:
    """POST /auth/session with X-API-Key -> HttpOnly session cookie; DELETE revokes it server-side and clears it.

    Only the header is accepted here (never a cookie), so a session cannot extend itself.
    """
    secure = _request_is_https(headers, scheme)
    method = method.upper()
    if method == "DELETE":
        revoked = revoke_session_token(_cookie_value(headers.get("cookie", ""), session_cookie_name(key_env)),
                                       key_env=key_env, environ=environ)
        return (200, {"ok": True, "status": "signed_out", "session_revoked": revoked},
                [("set-cookie", clear_session_cookie_header(secure=secure, key_env=key_env))])
    if method != "POST":
        return 405, {"ok": False, "status": "method_not_allowed"}, [("allow", "POST, DELETE")]
    now = time.time()
    retry_after = _signin_retry_after(client_ip, now)
    if retry_after:
        return (429, {"ok": False, "status": "unauthorized", "error_code": "too_many_attempts",
                      "message": "Too many wrong keys from this address; wait and try again.",
                      "retry_after": retry_after}, [("retry-after", str(retry_after))])
    decision = evaluate_api_key(
        extract_api_key(method, SESSION_PATH, headers),
        configured=configured_api_key(key_env, environ),
        dev_bypass=False,
        key_env=key_env,
        environ=environ,
    )
    if not decision.allowed:
        if decision.status_code == 401:
            _record_signin_result(client_ip, False, now)
        return decision.status_code, denial_body(decision, key_env), []
    _record_signin_result(client_ip, True, now)
    token = issue_session_token(decision.client_id or "", key_env=key_env, environ=environ)
    if not token:
        return 503, denial_body(AuthDecision(False, 503, "auth_not_configured"), key_env), []
    body = {"ok": True, "status": "session_issued", "client_id": decision.client_id,
            "expires_in": session_ttl_seconds(environ)}
    return 200, body, [("set-cookie", session_cookie_header(token, secure=secure, environ=environ, key_env=key_env))]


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
    return authenticate(method, path, headers, key_env=key_env, cookie_paths=cookie_paths, environ=environ)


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
        headers = _header_map(scope.get("headers") or [])
        if scope_type == "http" and path == SESSION_PATH:
            client = scope.get("client") or ("", 0)
            status, payload, extra = session_endpoint_response(
                method, headers, key_env=self.key_env, scheme=str(scope.get("scheme") or ""), environ=self._environ,
                client_ip=str(client[0] or ""),
            )
            await self._send_json(send, status, payload, extra)
            return
        decision = authorize_request(
            method,
            path,
            headers,
            key_env=self.key_env,
            public_routes=self.public_routes,
            cookie_paths=self.cookie_paths,
            environ=self._environ,
        )
        if decision.allowed:
            if decision.reason == "dev_bypass_unauthenticated":
                self._warn_bypass()
            if decision.client_id:
                state = scope.setdefault("state", {})
                if isinstance(state, dict):
                    state["rootmedicals_client_id"] = decision.client_id
            token = set_current_client_id(decision.client_id)
            try:
                await self.app(scope, receive, send)
            finally:
                reset_current_client_id(token)
            return
        if scope_type == "websocket":
            await send({"type": "websocket.close", "code": 1008})
            return
        extra = [("www-authenticate", 'ApiKey header="X-API-Key"')] if decision.status_code == 401 else []
        await self._send_json(send, decision.status_code, denial_body(decision, self.key_env), extra)

    @staticmethod
    async def _send_json(send, status: int, payload: dict, extra: Iterable[tuple[str, str]] = ()) -> None:
        body = json.dumps(payload).encode("utf-8")
        headers = [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
            (b"cache-control", b"no-store"),
        ]
        headers.extend((name.encode("latin-1"), value.encode("latin-1")) for name, value in extra)
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})


def outbound_auth_headers(key_env: str, environ: Mapping[str, str] | None = None) -> dict[str, str]:
    """Headers a service client adds when calling a protected RootMedicals service."""
    env = os.environ if environ is None else environ
    value = str(env.get(key_env, "") or "").strip()
    return {"X-API-Key": value} if value else {}
