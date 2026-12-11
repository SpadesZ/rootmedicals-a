# 檔案路徑: rootmedicals/<service>/.../body_limit.py（ebm-rag、llmebm、llmxx-server 三份內容必須完全相同）
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: ASGI request body 大小上限（M5-10，審查 F12）。
# 主要責任:
#   1. Content-Length 超過上限時，在讀 body 之前就回 413。
#   2. 沒有 Content-Length（chunked）或宣告不實時，邊收邊數，超過上限立刻中止並回 413，
#      不讓 Starlette 先把整個 multipart body 落到暫存檔才檢查。
# 輸入契約: BodyLimitRule(method, path, max_bytes 或回傳上限的函式, prefix=False)；只套用在符合的路徑。
# 輸出契約: 超限時回 {"ok": false, "error_code": "request_body_too_large"}，HTTP 413。
# 安全邊界: 只限制有設定的路徑；其他路徑仍需反向代理的 body 上限。
# 維護提醒: 三份 copy 由測試檢查內容相同；改一份就要同步另外兩份。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import json
from typing import Callable, Iterable


class BodyTooLarge(Exception):
    pass


class BodyLimitRule:
    def __init__(self, method: str, path: str, max_bytes: int | Callable[[], int], prefix: bool = False):
        self.method = method.upper()
        self.path = path
        self.prefix = prefix
        self._max_bytes = max_bytes

    def matches(self, method: str, path: str) -> bool:
        if method.upper() != self.method:
            return False
        if self.prefix:
            return path.startswith(self.path)
        return path == self.path

    @property
    def max_bytes(self) -> int:
        value = self._max_bytes() if callable(self._max_bytes) else self._max_bytes
        return max(0, int(value))


class BodySizeLimitMiddleware:
    def __init__(self, app, rules: Iterable[BodyLimitRule]):
        self.app = app
        self.rules = tuple(rules)

    def _rule_for(self, scope) -> BodyLimitRule | None:
        for rule in self.rules:
            if rule.matches(scope.get("method", ""), scope.get("path", "")):
                return rule
        return None

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        rule = self._rule_for(scope)
        if rule is None:
            await self.app(scope, receive, send)
            return
        limit = rule.max_bytes
        for name, value in scope.get("headers") or []:
            if name.lower() == b"content-length":
                try:
                    declared = int(value.decode("latin-1").strip())
                except ValueError:
                    await _send_413(send, limit)
                    return
                if declared > limit:
                    await _send_413(send, limit)
                    return
        received = 0
        response_started = False

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message.get("type") == "http.request":
                received += len(message.get("body") or b"")
                if received > limit:
                    raise BodyTooLarge()
            return message

        async def tracking_send(message):
            nonlocal response_started
            if message.get("type") == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except BodyTooLarge:
            if not response_started:
                await _send_413(send, limit)
        except Exception as error:  # Starlette may wrap the error while parsing multipart
            if _caused_by_body_too_large(error) and not response_started:
                await _send_413(send, limit)
                return
            raise


def _caused_by_body_too_large(error: BaseException) -> bool:
    seen = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        if isinstance(current, BodyTooLarge):
            return True
        seen.add(id(current))
        current = current.__cause__ or current.__context__
    return False


async def _send_413(send, limit: int) -> None:
    body = json.dumps({
        "ok": False,
        "status": "rejected",
        "error_code": "request_body_too_large",
        "message": f"Request body exceeds the {limit} byte limit.",
    }).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": 413,
        "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(body)).encode("ascii")),
            (b"connection", b"close"),
        ],
    })
    await send({"type": "http.response.body", "body": body})
