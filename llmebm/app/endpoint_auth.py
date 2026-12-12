# 模組定位: llmebm 會花錢或會寫入的公開 API 的 X-API-Key 驗證（Phase 4 M4-6）。
# 主要責任: 提供 FastAPI dependency require_llmebm_api_key，掛在 Medpilot 查詢、source-details、
#   搜尋、user-state 更新四個路由上；判斷邏輯完全沿用 Phase 0 的 service_auth（逐位元組相同的副本）。
# 呼叫來源: main_ebm.py 路由裝飾器的 dependencies=[Depends(require_llmebm_api_key)]。
# 輸入契約: 金鑰只從環境變數 LLMEBM_API_KEY 讀；request 只取 X-API-Key header（不收 cookie、query string）。
# 輸出契約: 金鑰正確才放行；header 缺失/錯誤回 401，伺服器沒設定（或太弱）回 503（fail closed）。
#   回應 body 與 ebm-rag / llmxx-server 的 middleware 相同形狀，前端 auth_fetch.js 收到 401 會請操作者輸入。
# 安全邊界: 不記錄、不回傳金鑰；dev bypass 只在 ROOTMEDICALS_ENV=local/dev/development/test 且
#   ROOTMEDICALS_AUTH_DEV_BYPASS=1 時生效，且一旦設定了金鑰就一律驗證。
# Round 2 M5-6（2026-12-11, v0.2，審查 F5）: 改用 service_auth.authenticate()，接受主金鑰或具名 client key
#   （ROOTMEDICALS_CLIENT_KEYS_FILE），以及伺服器簽發的 HttpOnly session cookie（需同時帶 X-RM-Session header）；
#   不再接受 JS 可讀的 rm_api_key cookie。驗證通過的 client_id 放進 request.state 與 contextvar。
#   install_session_route() 提供 POST/DELETE /auth/session（與 ebm-rag / llmxx-server middleware 相同行為）。
# Round 2 Fix-2（2026-12-11, v0.3，審查 N8）: DELETE /auth/session 由共用 service_auth 在伺服器端撤銷該 session。
# Round 3 Fix-4（2026-12-12，審查 r3a L5）: 把來源 IP 傳給 session_endpoint_response，錯太多次回 429。
# 維護提醒: llmebm 的閱讀頁（topic、sidebar、content、manifest）仍是公開的；這裡只保護 M4-6 列出的端點。
#   若改成整站 default-deny，請改用 service_auth.ApiKeyAuthMiddleware 並列出公開路由。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.service_auth import (
    SESSION_PATH,
    authenticate,
    denial_body,
    session_endpoint_response,
    set_current_client_id,
)

LLMEBM_API_KEY_ENV = "LLMEBM_API_KEY"


class ApiKeyDenied(HTTPException):
    """Carries the shared denial body so the response matches the other RootMedicals services."""

    def __init__(self, status_code: int, body: dict, headers: dict | None = None):
        super().__init__(status_code=status_code, detail=body.get("message"), headers=headers)
        self.body = body


def _lower_headers(headers) -> dict:
    return {str(k).lower(): v for k, v in dict(headers).items()}


def authenticate_llmebm(method: str, path: str, headers):
    return authenticate(method, path, _lower_headers(headers), key_env=LLMEBM_API_KEY_ENV)


def check_llmebm_api_key(method: str, path: str, headers) -> tuple[bool, int, dict]:
    decision = authenticate_llmebm(method, path, headers)
    return decision.allowed, decision.status_code, denial_body(decision, LLMEBM_API_KEY_ENV)


async def require_llmebm_api_key(request: Request) -> None:
    decision = authenticate_llmebm(request.method, request.url.path, request.headers)
    if decision.allowed:
        request.state.rootmedicals_client_id = decision.client_id
        # 只在這個請求的 context 內有效（FastAPI 依賴與路由在同一個 task context）。
        set_current_client_id(decision.client_id)
        return
    status_code, body = decision.status_code, denial_body(decision, LLMEBM_API_KEY_ENV)
    headers = {"Cache-Control": "no-store"}
    if status_code == 401:
        headers["WWW-Authenticate"] = 'ApiKey header="X-API-Key"'
    raise ApiKeyDenied(status_code, body, headers)


def install_session_route(app: FastAPI) -> None:
    """POST /auth/session (X-API-Key header) -> HttpOnly session cookie; DELETE revokes it server-side and clears it."""

    async def _session(request: Request):
        status, payload, extra = session_endpoint_response(
            request.method, _lower_headers(request.headers), key_env=LLMEBM_API_KEY_ENV,
            scheme=request.url.scheme, client_ip=request.client.host if request.client else "",
        )
        response = JSONResponse(status_code=status, content=payload, headers={"Cache-Control": "no-store"})
        for name, value in extra:
            response.headers.append(name, value)
        return response

    app.add_api_route(SESSION_PATH, _session, methods=["POST", "DELETE"], include_in_schema=False)


def install_api_key_error_handler(app: FastAPI) -> None:
    """Render ApiKeyDenied with the shared body instead of FastAPI's {"detail": ...} wrapper."""

    @app.exception_handler(ApiKeyDenied)
    async def _api_key_denied(_request: Request, exc: ApiKeyDenied):
        return JSONResponse(status_code=exc.status_code, content=exc.body, headers=exc.headers)
