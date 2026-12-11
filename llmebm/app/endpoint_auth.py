# 模組定位: llmebm 會花錢或會寫入的公開 API 的 X-API-Key 驗證（Phase 4 M4-6）。
# 主要責任: 提供 FastAPI dependency require_llmebm_api_key，掛在 Medpilot 查詢、source-details、
#   搜尋、user-state 更新四個路由上；判斷邏輯完全沿用 Phase 0 的 service_auth（逐位元組相同的副本）。
# 呼叫來源: main_ebm.py 路由裝飾器的 dependencies=[Depends(require_llmebm_api_key)]。
# 輸入契約: 金鑰只從環境變數 LLMEBM_API_KEY 讀；request 只取 X-API-Key header（不收 cookie、query string）。
# 輸出契約: 金鑰正確才放行；header 缺失/錯誤回 401，伺服器沒設定（或太弱）回 503（fail closed）。
#   回應 body 與 ebm-rag / llmxx-server 的 middleware 相同形狀，前端 auth_fetch.js 收到 401 會請操作者輸入。
# 安全邊界: 不記錄、不回傳金鑰；dev bypass 只在 ROOTMEDICALS_ENV=local/dev/development/test 且
#   ROOTMEDICALS_AUTH_DEV_BYPASS=1 時生效，且一旦設定了金鑰就一律驗證。
# 維護提醒: llmebm 的閱讀頁（topic、sidebar、content、manifest）仍是公開的；這裡只保護 M4-6 列出的端點。
#   若改成整站 default-deny，請改用 service_auth.ApiKeyAuthMiddleware 並列出公開路由。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.service_auth import (
    configured_api_key,
    denial_body,
    dev_bypass_enabled,
    evaluate_api_key,
    extract_api_key,
)

LLMEBM_API_KEY_ENV = "LLMEBM_API_KEY"


class ApiKeyDenied(HTTPException):
    """Carries the shared denial body so the response matches the other RootMedicals services."""

    def __init__(self, status_code: int, body: dict, headers: dict | None = None):
        super().__init__(status_code=status_code, detail=body.get("message"), headers=headers)
        self.body = body


def check_llmebm_api_key(method: str, path: str, headers) -> tuple[bool, int, dict]:
    decision = evaluate_api_key(
        extract_api_key(method, path, {str(k).lower(): v for k, v in dict(headers).items()}),
        configured=configured_api_key(LLMEBM_API_KEY_ENV),
        dev_bypass=dev_bypass_enabled(),
    )
    return decision.allowed, decision.status_code, denial_body(decision, LLMEBM_API_KEY_ENV)


async def require_llmebm_api_key(request: Request) -> None:
    allowed, status_code, body = check_llmebm_api_key(request.method, request.url.path, request.headers)
    if allowed:
        return
    headers = {"Cache-Control": "no-store"}
    if status_code == 401:
        headers["WWW-Authenticate"] = 'ApiKey header="X-API-Key"'
    raise ApiKeyDenied(status_code, body, headers)


def install_api_key_error_handler(app: FastAPI) -> None:
    """Render ApiKeyDenied with the shared body instead of FastAPI's {"detail": ...} wrapper."""

    @app.exception_handler(ApiKeyDenied)
    async def _api_key_denied(_request: Request, exc: ApiKeyDenied):
        return JSONResponse(status_code=exc.status_code, content=exc.body, headers=exc.headers)
