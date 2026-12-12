"""Round 3 Fix-3 regression (found by the browser e2e): signing in to one service must not sign the user out of another.

模組定位: 共用 service_auth 的回歸測試。
情境: 三個服務在同一台主機的不同 port（compose 綁 127.0.0.1:8001/8002/...）。瀏覽器的 cookie 只看主機、不看 port，
     所以三個服務的 session cookie 若同名，後登入的會蓋掉先登入的：Medpilot（llmebm）登入後，到 ebm-rag 管理頁登入，
     回到 Medpilot 又被要求登入。
主要責任: 用一個「只看主機」的 cookie jar 模擬瀏覽器，依序登入兩個服務，兩個服務都要還認得自己的 session；
         另外確認 cookie 仍是 HttpOnly、SameSite=Strict，登出只清掉該服務自己的 cookie。
輸入契約: 合成金鑰；不連網。
版本: v0.1（2026-12-12 建立）
"""

from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ebm-rag"))

from rag_core.common import service_auth as sa  # noqa: E402

ENV = {
    "ROOTMEDICALS_ENV": "vm",
    "EBM_RAG_API_KEY": "synthetic-ebm-rag-key-for-cookie-test-0001",
    "LLMEBM_API_KEY": "synthetic-llmebm-key-for-cookie-test-00001",
}


class HostCookieJar:
    """What a browser does for http://127.0.0.1:<any port>: one cookie per name for the whole host."""

    def __init__(self):
        self.cookies: dict[str, str] = {}

    def store(self, headers):
        for name, value in headers:
            if name.lower() == "set-cookie":
                pair = value.split(";", 1)[0]
                cookie_name, cookie_value = pair.split("=", 1)
                self.cookies[cookie_name] = cookie_value

    def header(self) -> dict:
        return {"cookie": "; ".join(f"{k}={v}" for k, v in self.cookies.items()), "x-rm-session": "1"}


def sign_in(jar: HostCookieJar, key_env: str):
    status, _body, headers = sa.session_endpoint_response("POST", {"x-api-key": ENV[key_env]}, key_env=key_env, environ=ENV)
    assert status == 200, status
    jar.store(headers)
    return headers


def allowed(jar: HostCookieJar, key_env: str) -> bool:
    return sa.authenticate("GET", "/api/protected", jar.header(), key_env=key_env, environ=ENV).allowed


class SessionCookiePerServiceTests(unittest.TestCase):
    def test_signing_in_to_a_second_service_keeps_the_first_session(self):
        jar = HostCookieJar()
        sign_in(jar, "LLMEBM_API_KEY")
        self.assertTrue(allowed(jar, "LLMEBM_API_KEY"))
        sign_in(jar, "EBM_RAG_API_KEY")
        self.assertTrue(allowed(jar, "EBM_RAG_API_KEY"))
        self.assertTrue(allowed(jar, "LLMEBM_API_KEY"), "signing in to ebm-rag signed the user out of llmebm")

    def test_cookie_stays_httponly_strict_and_does_not_hold_the_key(self):
        headers = sign_in(HostCookieJar(), "EBM_RAG_API_KEY")
        cookie = next(value for name, value in headers if name.lower() == "set-cookie")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        self.assertNotIn(ENV["EBM_RAG_API_KEY"], cookie)

    def test_sign_out_clears_only_that_service(self):
        jar = HostCookieJar()
        sign_in(jar, "LLMEBM_API_KEY")
        sign_in(jar, "EBM_RAG_API_KEY")
        _status, _body, headers = sa.session_endpoint_response("DELETE", jar.header(), key_env="EBM_RAG_API_KEY", environ=ENV)
        jar.store(headers)
        self.assertFalse(allowed(jar, "EBM_RAG_API_KEY"))
        self.assertTrue(allowed(jar, "LLMEBM_API_KEY"))


if __name__ == "__main__":
    unittest.main()
