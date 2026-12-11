"""Browser end-to-end tests for the main Rootmedicals user tasks (Round 3 F1, F2, F3, F4, F5, F6).

模組定位: 真的瀏覽器（本機 WebKitGTK + xvfb-run；CI 用 Chrome）、真的三個服務（假 LLM / 合成文獻），
         走醫師、Medpilot、首頁/主題、上傳、Admin 的主要任務。
主要責任:
  1. 每個主要任務從登入到成功畫面都走一次（F1），含前端欄位錯誤顯示在欄位旁（F3）。
  2. 每個主要畫面在 1280x800 與 390x844 沒有水平捲動（F4）、axe-core 沒有 critical/serious（F5）、
     沒有 JS 錯誤或 console.error（F6）。
執行: xvfb-run -a python -m pytest -q tests/e2e   （ROOTMEDICALS_E2E_BROWSER=chrome 改用 Chrome）
跳過規則: 找不到瀏覽器時 skip；但 ROOTMEDICALS_REQUIRE_E2E=1（CI 的 e2e job）時改成失敗，axe-core 也必須可用。
安全邊界: 只用 harness 產生的合成金鑰與合成病例；不連真實 LLM provider。
維護提醒: 畫面 id 改了要同步 capture_screens.py 與這裡。
版本: v0.1（2026-12-11 Round 3 Fix-3 建立）
"""

from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import time

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import harness as H  # noqa: E402

REQUIRED = os.environ.get("ROOTMEDICALS_REQUIRE_E2E", "").strip() == "1"
WIDTHS = ((1280, 800), (390, 844))

if not H.browser_available():
    if REQUIRED:
        pytest.fail(f"ROOTMEDICALS_REQUIRE_E2E=1 but browser '{H.browser_name()}' is not available", pytrace=False)
    pytest.skip(f"browser '{H.browser_name()}' not available (set DISPLAY / install WebKitWebDriver or Chrome)",
                allow_module_level=True)

try:
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:  # pragma: no cover - depends on the environment
    if REQUIRED:
        raise
    pytest.skip("selenium not installed (pip install -r requirements-e2e.txt)", allow_module_level=True)


# ---------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def stack():
    s = H.Stack(pathlib.Path(tempfile.mkdtemp(prefix="rm-e2e-"))).start()
    yield s
    s.stop()


@pytest.fixture(scope="module")
def driver():
    d = H.make_driver(*WIDTHS[0])
    yield d
    d.quit()


@pytest.fixture(scope="module")
def axe():
    source = H.axe_source()
    if source is None:
        if REQUIRED:
            pytest.fail("axe-core could not be installed from registry.npmjs.org", pytrace=False)
        pytest.skip("axe-core not available (needs npm)")
    return source


def wait(driver, timeout: float = 15):
    return WebDriverWait(driver, timeout)


def visible(driver, by, value, timeout: float = 15):
    return wait(driver, timeout).until(EC.visibility_of_element_located((by, value)))


def text_present(driver, element_id: str, timeout: float = 15) -> str:
    wait(driver, timeout).until(lambda d: d.find_element(By.ID, element_id).text.strip() != "")
    return driver.find_element(By.ID, element_id).text.strip()


def no_native_dialog(driver) -> None:
    """A native alert/prompt/confirm would block the page; the product must never open one."""
    try:
        alert = driver.switch_to.alert
    except Exception:  # noqa: BLE001 - no native dialog: what we want
        return
    message = alert.text
    alert.dismiss()
    pytest.fail(f"page opened a native dialog: {message!r}")


def sign_in(driver, service: str) -> None:
    """Use the in-page sign-in form (auth_fetch v0.4), as a user would."""
    field = visible(driver, By.ID, "rm-signin-key")
    no_native_dialog(driver)
    field.send_keys(H.KEYS[H.SERVICE_KEY[service]])
    driver.find_element(By.ID, "rm-signin-submit").click()
    wait(driver).until(EC.invisibility_of_element_located((By.ID, "rm-signin-dialog")))


def open_page(driver, stack, service: str, path: str, settle: float = 1.0) -> None:
    driver.get(stack.url(service, path))
    H.install_error_hooks(driver)
    time.sleep(settle)
    no_native_dialog(driver)


def doctor_light(driver) -> str:
    return wait(driver).until(
        lambda d: (d.find_elements(By.CSS_SELECTOR, "#lightBadge [data-light]") or [None])[0]
    ).get_attribute("data-light")


# ---------------------------------------------------------------------------------------------
# Main tasks (F1, F3)
# ---------------------------------------------------------------------------------------------
def test_01_doctor_signs_in_reads_orange_result_opens_source_and_overrides(stack, driver):
    open_page(driver, stack, "llmxx-server", "/demo/latest")
    # Not signed in: an in-page form explains what to do (no window.prompt).
    dialog = visible(driver, By.ID, "rm-signin-dialog")
    assert dialog.text.strip(), "sign-in dialog has no explanation"
    # Wrong key shows an error next to the field and keeps the form open.
    driver.find_element(By.ID, "rm-signin-key").send_keys("not-the-key")
    driver.find_element(By.ID, "rm-signin-submit").click()
    assert text_present(driver, "rm-signin-error")
    driver.find_element(By.ID, "rm-signin-key").clear()
    sign_in(driver, "llmxx-server")

    stack.seed_intake(H.synthetic_intake("e2e-doctor-af", **H.AF_BLEEDING_CASE))
    driver.find_element(By.ID, "refreshBtn").click()
    assert doctor_light(driver) == "orange"
    conclusion = text_present(driver, "conclusion")
    assert "先覆核" in conclusion
    # The clinician's own record is shown as the input that was used.
    assert "apixaban" in driver.find_element(By.ID, "txValue").text

    # A citation opens the cited source text in a dialog; Esc closes it and focus returns.
    cite = driver.find_element(By.CSS_SELECTOR, "#claims [data-cite]")
    cite.click()
    cite_dialog = visible(driver, By.ID, "rm-cite-dialog")
    assert "apixaban" in cite_dialog.find_element(By.TAG_NAME, "blockquote").text
    driver.switch_to.active_element.send_keys(Keys.ESCAPE)
    wait(driver).until(lambda d: not d.find_elements(By.ID, "rm-cite-dialog"))

    # Override without a reason: the error is shown next to the reason field, nothing is sent.
    driver.find_element(By.ID, "fbOverride").click()
    visible(driver, By.ID, "overrideBox")
    driver.find_element(By.ID, "fbSubmit").click()
    assert text_present(driver, "reasonError") == "不採用時請選一個原因。"
    assert driver.find_element(By.ID, "feedbackStatus").text.strip() == ""
    driver.find_element(By.CSS_SELECTOR, "input[name='override_reason'][value='patient_differs']").click()
    driver.find_element(By.ID, "fbSubmit").click()
    assert "已記錄" in text_present(driver, "feedbackStatus")


def test_02_doctor_green_result_can_be_accepted(stack, driver):
    stack.seed_intake(H.synthetic_intake("e2e-doctor-ar", **H.AR_CASE))
    open_page(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "green"
    driver.find_element(By.ID, "fbAccept").click()
    assert "採用" in text_present(driver, "feedbackStatus")


def test_03_backend_rejects_bad_feedback_with_field_errors(stack):
    """F3 back-end half: the same rule the form checks is enforced by the server."""
    import json
    import urllib.error
    import urllib.request

    req = urllib.request.Request(
        stack.url("llmxx-server", "/api/sessions/e2e-doctor-af/feedback"), method="POST",
        data=json.dumps({"outcome": "overridden"}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": H.KEYS["LLMXX_SERVER_API_KEY"]})
    with pytest.raises(urllib.error.HTTPError) as info:
        urllib.request.urlopen(req, timeout=10)
    assert info.value.code == 422
    assert "override_reason" in json.loads(info.value.read().decode())["errors"]


def test_04_medpilot_answer_with_source_and_insufficient_evidence(stack, driver):
    open_page(driver, stack, "llmebm", "/")
    driver.find_element(By.ID, "medpilot-fab").click()
    box = visible(driver, By.ID, "llm-chat-input-float")
    box.send_keys("allergic rhinitis maintenance therapy")
    driver.find_element(By.ID, "btn-send-chat-float").click()
    sign_in(driver, "llmebm")
    answer = wait(driver, 30).until(
        lambda d: (d.find_elements(By.CSS_SELECTOR, "#chat-history-float .medpilot-answer") or [None])[-1])
    assert answer.find_element(By.CSS_SELECTOR, ".medpilot-conclusion").text.strip()
    answer.find_element(By.CSS_SELECTOR, "[data-cite]").click()
    assert visible(driver, By.ID, "rm-cite-dialog").find_element(By.TAG_NAME, "blockquote").text.strip()
    driver.find_element(By.ID, "rm-cite-close").click()

    box = driver.find_element(By.ID, "llm-chat-input-float")
    box.clear()
    box.send_keys("rare unknown syndrome treatment")
    driver.find_element(By.ID, "btn-send-chat-float").click()
    insufficient = wait(driver, 30).until(
        lambda d: (d.find_elements(By.CSS_SELECTOR, "#chat-history-float .medpilot-insufficient") or [None])[-1])
    assert "你可以這樣做" in insufficient.text
    assert not insufficient.find_elements(By.CSS_SELECTOR, "[data-cite]"), "insufficient evidence must not cite sources"


def test_05_home_specialty_tree_and_topic_page(stack, driver):
    open_page(driver, stack, "llmebm", "/", settle=1.5)
    first = wait(driver).until(lambda d: (d.find_elements(
        By.CSS_SELECTOR, "#specialties-grid-container button, #specialties-grid-container a") or [None])[0])
    first.click()
    wait(driver).until(lambda d: d.find_element(By.ID, "specialty-tree-container").text.strip() != "")
    open_page(driver, stack, "llmebm", "/topic/atrial-fibrillation", settle=2.0)
    assert "Atrial" in driver.find_element(By.TAG_NAME, "body").text


def test_06_upload_without_file_shows_error_next_to_the_field(stack, driver):
    open_page(driver, stack, "ebm-rag", "/")
    sign_in(driver, "ebm-rag")
    open_page(driver, stack, "ebm-rag", "/")
    driver.find_element(By.ID, "btn-execute").click()
    no_native_dialog(driver)
    message = text_present(driver, "file-error")
    assert "PDF" in message
    described = driver.find_element(By.ID, "btn-trigger-file").get_attribute("aria-describedby") or ""
    assert "file-error" in described


def test_07_admin_tabs_work_by_keyboard_and_query_form_validates(stack, driver):
    open_page(driver, stack, "ebm-rag", "/admin", settle=1.5)
    first_tab = driver.find_element(By.ID, "nav-viewer-tab")
    first_tab.click()
    driver.switch_to.active_element.send_keys(Keys.ARROW_RIGHT)
    rag_tab = driver.find_element(By.ID, "nav-rag-tab")
    wait(driver).until(lambda d: rag_tab.get_attribute("aria-selected") == "true")
    assert driver.switch_to.active_element.get_attribute("id") == "nav-rag-tab"
    icd = visible(driver, By.ID, "query-icd")
    icd.clear()
    icd.send_keys("not an icd")
    driver.find_element(By.ID, "btn-rag-query").click()
    assert "ICD-10" in text_present(driver, "query-icd-error")
    assert icd.get_attribute("aria-invalid") == "true"


# ---------------------------------------------------------------------------------------------
# Every main screen: layout, accessibility, console (F4, F5, F6)
# ---------------------------------------------------------------------------------------------
PAGES = [
    ("llmxx-server", "/demo/latest"),
    ("llmebm", "/"),
    ("llmebm", "/topic/atrial-fibrillation"),
    ("llmebm", "/admin"),
    ("ebm-rag", "/"),
    ("ebm-rag", "/admin"),
    ("ebm-rag", "/lava"),
]


def _quality_problems(driver, axe_js: str, label: str) -> list[str]:
    problems = []
    for width, height in WIDTHS:
        H.set_viewport(driver, width, height)
        time.sleep(0.4)
        scroll, inner = driver.execute_script("return [document.documentElement.scrollWidth, window.innerWidth]")
        if scroll > inner:
            problems.append(f"{label} @{width}: horizontal scroll ({scroll} > {inner})")
        for v in H.run_axe(driver, axe_js):
            problems.append(f"{label} @{width}: axe {v['impact']} {v['id']} {v['nodes'][:3]}")
    H.set_viewport(driver, *WIDTHS[0])
    problems += [f"{label}: {e}" for e in H.collected_errors(driver)]
    return problems


@pytest.mark.parametrize("service,path", PAGES, ids=[f"{s}{p}" for s, p in PAGES])
def test_08_main_screen_quality(stack, driver, axe, service, path):
    # The flow tests above signed in to every service in this browser; sign in here if run alone.
    open_page(driver, stack, service, path, settle=1.5)
    if driver.find_elements(By.ID, "rm-signin-dialog"):
        sign_in(driver, service)
        open_page(driver, stack, service, path, settle=1.5)
    H.clear_errors(driver)
    driver.refresh()
    H.install_error_hooks(driver)
    time.sleep(1.5)
    problems = _quality_problems(driver, axe, service + path)
    if service == "ebm-rag" and path == "/admin":
        for tab in ("nav-rag-tab", "nav-system-tab"):
            driver.find_element(By.ID, tab).click()
            time.sleep(0.6)
            problems += _quality_problems(driver, axe, f"{service}{path}#{tab}")
    assert not problems, "\n".join(problems)


def test_09_dialog_states_quality(stack, driver, axe):
    """Open dialogs and the Medpilot panel are screens too."""
    stack.seed_intake(H.synthetic_intake("e2e-quality-af", **H.AF_BLEEDING_CASE))
    open_page(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    if driver.find_elements(By.ID, "rm-signin-dialog"):
        sign_in(driver, "llmxx-server")
        open_page(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    H.clear_errors(driver)
    driver.find_element(By.CSS_SELECTOR, "#claims [data-cite]").click()
    visible(driver, By.ID, "rm-cite-dialog")
    problems = _quality_problems(driver, axe, "doctor citation dialog")
    driver.find_element(By.ID, "rm-cite-close").click()
    driver.find_element(By.ID, "fbOverride").click()
    problems += _quality_problems(driver, axe, "doctor override form")
    open_page(driver, stack, "llmebm", "/", settle=1.5)
    driver.find_element(By.ID, "medpilot-fab").click()
    visible(driver, By.ID, "llm-chat-input-float")
    problems += _quality_problems(driver, axe, "medpilot panel")
    assert not problems, "\n".join(problems)
