"""pytest hook for the browser e2e tests: expose each test's call result so a failure can save a screenshot.

模組定位: tests/e2e 專用 conftest；只把 rep_call 掛到 item 上（test_browser_e2e._screenshot_on_failure 使用）。
版本: v0.1（2026-12-12 Round 3 Fix-3 建立）
"""

import pytest


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        item.rep_call = report
