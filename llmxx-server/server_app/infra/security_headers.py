# 檔案路徑: rootmedicals/<service>/.../security_headers.py（ebm-rag、llmebm、llmxx-server 三份內容必須完全相同）
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1（Round 3 Fix-3，F7）
# 模組定位: 每個回應加上瀏覽器安全標頭：Content-Security-Policy、X-Content-Type-Options、Referrer-Policy、
#          X-Frame-Options、Permissions-Policy。
# 主要責任:
#   1. CSP 只允許同源 script（不允許 inline script、eval、外部 CDN）；同源 fetch；圖片可用 data:/blob:。
#   2. 頁面不能被別的網站嵌入（frame-ancestors 'none'），表單只能送回同源。
# 已知例外（寫在 SECURITY 文件）: style-src 允許 'unsafe-inline'，因為既有模板大量使用 style="" 屬性；
#   script 仍然只有 'self'，所以 inline style 不能執行程式。
# 維護提醒: 三份 copy 由 tests/test_r3_shared_ui_kit.py 檢查內容相同；改一份就要同步另外兩份。
#   新增外部資源（字型、CDN）時要改 CSP 並說明理由。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

CONTENT_SECURITY_POLICY = "; ".join((
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: blob:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "frame-src 'self'",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
))

SECURITY_HEADERS = (
    (b"content-security-policy", CONTENT_SECURITY_POLICY.encode("ascii")),
    (b"x-content-type-options", b"nosniff"),
    (b"referrer-policy", b"no-referrer"),
    (b"x-frame-options", b"DENY"),
    (b"permissions-policy", b"camera=(), microphone=(), geolocation=()"),
)


class SecurityHeadersMiddleware:
    """Pure ASGI middleware: adds the headers above unless the app already set them."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers") or [])
                present = {name.lower() for name, _ in headers}
                headers.extend((name, value) for name, value in SECURITY_HEADERS if name not in present)
                message = dict(message, headers=headers)
            await send(message)

        await self.app(scope, receive, send_with_headers)
