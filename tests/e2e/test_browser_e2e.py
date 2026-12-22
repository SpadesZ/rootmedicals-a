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
維護提醒: 畫面 id 改了要同步 capture_screens.py 與這裡。每個流程測試自己登入需要的服務（不依賴前一個測試的 cookie），
         結束時檢查這個頁面沒有 JS 錯誤。
版本: v0.5（2026-12-12 Round 3 Fix-4 收尾：test_05 點 AF 連結前先等它在畫面上停住，點了沒換頁時回報點到的元素（CI run 48964658297 偶發一次沒換頁））
      v0.4（2026-12-12 Round 3 Fix-4：test_12 出血寫法（C1）、test_13 驗證器說不支持（M6）、test_14 缺 ICD（M1）、
      test_15 別的工作站看不到病例（H1）、test_05 改成首頁→Cardiology→AF（M3）、test_16 上傳頁中文且閒置時不顯示停止（M4）、test_17 管理查詢結果白話且 390 不撐寬（M5）、test_18 頁內高亮不把文字當 HTML（L3）、test_19 Medpilot 鍵盤入口與空白問題文字（L1/L2））
      v0.3（2026-12-12：來源卡要顯示指引名稱；test_11 只放行自己造成的 Medpilot 503）
      v0.2（2026-12-12 Round 3 Fix-3：審查 WIP 後修正——等待「預期文字」而不是任何文字（避免讀到「儲存中…」）、
      回饋 API 用伺服器配的 session id、Medpilot 用實際的 class（medpilot-evidence_answer / medpilot-insufficient_evidence）、
      流程測試各自登入、流程結束檢查 JS 錯誤、失敗時把服務 log 與截圖存到 ROOTMEDICALS_E2E_ARTIFACTS）
  v0.1（2026-12-11 建立，WIP 未審查）
"""

from __future__ import annotations

import contextlib
import os
import pathlib
import sys
import tempfile
import time
from urllib.parse import urlsplit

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
ARTIFACTS = os.environ.get("ROOTMEDICALS_E2E_ARTIFACTS", "").strip()


@pytest.fixture(scope="module")
def stack():
    s = H.Stack(pathlib.Path(tempfile.mkdtemp(prefix="rm-e2e-"))).start()
    yield s
    s.stop()
    if ARTIFACTS:
        out = pathlib.Path(ARTIFACTS)
        out.mkdir(parents=True, exist_ok=True)
        (out / "services.log").write_text(s.logs(tail=400), encoding="utf-8")


@pytest.fixture(scope="module")
def driver():
    d = H.make_driver(*WIDTHS[0])
    yield d
    d.quit()


@pytest.fixture(autouse=True)
def _screenshot_on_failure(request):
    yield
    report = getattr(request.node, "rep_call", None)
    if ARTIFACTS and report is not None and report.failed and "driver" in request.fixturenames:
        out = pathlib.Path(ARTIFACTS)
        out.mkdir(parents=True, exist_ok=True)
        driver = request.getfixturevalue("driver")
        name = "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in request.node.name)[:120]
        with contextlib.suppress(Exception):
            driver.save_screenshot(str(out / f"{name}.png"))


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


def click_when_still(driver, element, timeout: float = 5) -> None:
    """Scroll the element to the middle, wait until it stops moving, then click it like a user.

    A click computed while the page is still laying out can land on the element's container and do nothing.
    """
    driver.execute_script("arguments[0].scrollIntoView({block: 'center', inline: 'nearest'});", element)
    rect_js = "var r = arguments[0].getBoundingClientRect(); return [r.x, r.y, r.width, r.height];"
    deadline = time.monotonic() + timeout
    last = driver.execute_script(rect_js, element)
    while time.monotonic() < deadline:
        time.sleep(0.2)
        now = driver.execute_script(rect_js, element)
        if now == last and now[2] > 0 and now[3] > 0:
            break
        last = now
    element.click()


def what_is_under(driver, element) -> str:
    """For a failure message: which element sits at the middle of `element` right now."""
    try:
        return _element_under(driver, element)
    except Exception as exc:  # noqa: BLE001 - only used to build a failure message
        return f"unknown ({type(exc).__name__})"


def _element_under(driver, element) -> str:
    return driver.execute_script(
        "var r = arguments[0].getBoundingClientRect();"
        "var e = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);"
        "return e ? (e.tagName + '#' + e.id + '.' + e.className + ' ' + (e.textContent || '').slice(0, 40)) : 'nothing';",
        element)


def visible(driver, by, value, timeout: float = 15):
    return wait(driver, timeout).until(EC.visibility_of_element_located((by, value)))


def text_present(driver, element_id: str, timeout: float = 15) -> str:
    wait(driver, timeout).until(lambda d: d.find_element(By.ID, element_id).text.strip() != "")
    return driver.find_element(By.ID, element_id).text.strip()


def text_contains(driver, element_id: str, needle: str, timeout: float = 15) -> str:
    """Wait for the expected text, not just any text (a status line first says 「儲存中…」)."""
    try:
        wait(driver, timeout).until(lambda d: needle in d.find_element(By.ID, element_id).text)
    except Exception:  # noqa: BLE001 - report what the element said instead of a bare timeout
        pytest.fail(f"#{element_id} never contained {needle!r}; it says {driver.find_element(By.ID, element_id).text!r}")
    return driver.find_element(By.ID, element_id).text.strip()


def last_element(driver, css: str, timeout: float = 30):
    return wait(driver, timeout).until(lambda d: (d.find_elements(By.CSS_SELECTOR, css) or [None])[-1])


def assert_no_js_errors(driver, expected_failed_requests: tuple[str, ...] = ()) -> None:
    """Fail on any JS error. A test that stops a service on purpose names the request it expects to fail
    (Chrome logs that 503 as a network error even though the page handles it); nothing else is excused."""
    errors = [error for error in H.collected_errors(driver)
              if not (error.startswith("network: ") and any(path in error for path in expected_failed_requests))]
    assert not errors, "JS errors on the page:\n" + "\n".join(errors)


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


def open_signed_in(driver, stack, service: str, path: str, settle: float = 1.0) -> None:
    """Open a page; if it asks for sign-in, sign in with the in-page form and load it again."""
    open_page(driver, stack, service, path, settle)
    if driver.find_elements(By.ID, "rm-signin-dialog"):
        sign_in(driver, service)
        open_page(driver, stack, service, path, settle)
    assert not driver.find_elements(By.ID, "rm-signin-dialog"), f"{service}{path} still asks for sign-in"
    H.clear_errors(driver)


MEDPILOT_DONE = ("#chat-history-float .medpilot-evidence_answer, #chat-history-float .medpilot-insufficient_evidence, "
                 "#chat-history-float .chat-error")


def ask_medpilot(driver, question: str):
    """Type a question and send it; if the page asks for sign-in first (Medpilot needs a session), sign in.
    Returns the newest finished message (answer, insufficient evidence or error)."""
    if not driver.find_element(By.ID, "llm-chat-input-float").is_displayed():
        driver.find_element(By.ID, "medpilot-fab").click()
    before = len(driver.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE))
    box = visible(driver, By.ID, "llm-chat-input-float")
    box.clear()
    box.send_keys(question)
    driver.find_element(By.ID, "btn-send-chat-float").click()
    wait(driver, 30).until(lambda d: d.find_elements(By.ID, "rm-signin-dialog")
                           or len(d.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE)) > before)
    if driver.find_elements(By.ID, "rm-signin-dialog"):
        sign_in(driver, "llmebm")
        wait(driver, 30).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE)) > before)
    return driver.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE)[-1]


def doctor_light(driver) -> str:
    # Read inside the page: the badge is re-rendered on refresh, so a held element reference can go stale.
    return wait(driver).until(lambda d: d.execute_script(
        "var b = document.querySelector('#lightBadge [data-light]'); return b ? b.getAttribute('data-light') : null;"))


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
    # Real retrieval hits keep title, journal and year in "payload"; the doctor must see the
    # guideline's name, not an internal paper id.
    assert "Synthetic AF anticoagulation guideline" in cite_dialog.text, cite_dialog.text
    assert "Synthetic Guidelines" in cite_dialog.text and "2024" in cite_dialog.text, cite_dialog.text
    assert "Synthetic AF anticoagulation guideline" in (cite.get_attribute("aria-label") or ""), cite.get_attribute("aria-label")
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
    text_contains(driver, "feedbackStatus", "已記錄")
    assert_no_js_errors(driver)


def test_02_doctor_green_result_can_be_accepted(stack, driver):
    stack.seed_intake(H.synthetic_intake("e2e-doctor-ar", **H.AR_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "green"
    driver.find_element(By.ID, "fbAccept").click()
    text_contains(driver, "feedbackStatus", "已記錄：採用")
    assert_no_js_errors(driver)


def test_03_backend_rejects_bad_feedback_with_field_errors(stack):
    """F3 back-end half: the same rule the form checks is enforced by the server."""
    import json
    import urllib.error
    import urllib.request

    session_id = stack.seed_intake(H.synthetic_intake("e2e-feedback-af", **H.AF_BLEEDING_CASE))["session_id"]
    req = urllib.request.Request(
        stack.url("llmxx-server", f"/api/sessions/{session_id}/feedback"), method="POST",
        data=json.dumps({"outcome": "overridden"}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": H.KEYS["LLMXX_SERVER_API_KEY"]})
    with pytest.raises(urllib.error.HTTPError) as info:
        urllib.request.urlopen(req, timeout=10)
    assert info.value.code == 422
    assert "override_reason" in json.loads(info.value.read().decode())["errors"]


def test_04_medpilot_answer_with_source_and_insufficient_evidence(stack, driver):
    open_page(driver, stack, "llmebm", "/")
    # The question needs a session: the in-page form opens (once per browser), then the question is retried.
    answer = ask_medpilot(driver, "allergic rhinitis maintenance therapy")
    assert "medpilot-evidence_answer" in answer.get_attribute("class")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "green"
    assert "corticosteroid" in answer.find_element(By.CSS_SELECTOR, ".medpilot-conclusion").text
    answer.find_element(By.CSS_SELECTOR, "[data-cite]").click()
    medpilot_cite = visible(driver, By.ID, "rm-cite-dialog")
    assert medpilot_cite.find_element(By.TAG_NAME, "blockquote").text.strip()
    assert "Synthetic allergic rhinitis guideline" in medpilot_cite.text, medpilot_cite.text
    driver.find_element(By.ID, "rm-cite-close").click()

    insufficient = ask_medpilot(driver, "rare unknown syndrome treatment")
    assert "medpilot-insufficient_evidence" in insufficient.get_attribute("class")
    assert "你可以這樣做" in insufficient.text
    assert insufficient.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "gray"
    assert not insufficient.find_elements(By.CSS_SELECTOR, "[data-cite]"), "insufficient evidence must not cite sources"
    assert_no_js_errors(driver)


def test_05_home_specialty_tree_and_topic_page(stack, driver):
    """r3a M3 (extended in Fix 4): home -> Cardiology -> the tree lists AF -> its link opens the AF topic page.
    The seeded build has no published content, so home shows no showcase card and no "buyer demo" text."""
    open_signed_in(driver, stack, "llmebm", "/", settle=1.5)
    body = driver.find_element(By.TAG_NAME, "body").text
    assert "buyer demo" not in body.lower(), "home still advertises a demo topic that has no published content"
    assert not driver.find_elements(By.ID, "featured-topics"), "showcase card shown without published content"
    cardiology = wait(driver).until(lambda d: next(
        (b for b in d.find_elements(By.CSS_SELECTOR, "#specialties-grid-container button") if b.text == "Cardiology"),
        None))
    cardiology.click()
    tree = wait(driver).until(lambda d: d.find_element(By.ID, "specialty-tree-container")
                              if d.find_element(By.ID, "specialty-tree-container").text.strip() else None)
    assert "還沒有主題" not in tree.text, tree.text
    af_link = wait(driver).until(lambda d: next(
        (a for a in d.find_elements(By.CSS_SELECTOR, "#specialty-tree-container a") if a.text == "Atrial Fibrillation"),
        None))
    assert af_link.get_attribute("href").endswith("/topic/atrial-fibrillation")
    click_when_still(driver, af_link)
    try:
        # The topic page itself adds "#slot=..." once it has loaded (CI run 48983048562 saw exactly that URL and
        # failed), so compare the path, not the whole URL.
        wait(driver).until(lambda d: urlsplit(d.current_url).path.endswith("/topic/atrial-fibrillation"))
    except Exception:  # noqa: BLE001 - say what the click hit instead of a bare timeout
        pytest.fail(f"clicking the AF link did not open the topic page; url={driver.current_url!r}, "
                    f"element under the link: {what_is_under(driver, af_link)!r}")
    time.sleep(1.5)
    assert "Atrial" in driver.find_element(By.TAG_NAME, "body").text
    assert_no_js_errors(driver)


def test_06_upload_without_file_shows_error_next_to_the_field(stack, driver):
    open_signed_in(driver, stack, "ebm-rag", "/")
    driver.find_element(By.ID, "btn-execute").click()
    no_native_dialog(driver)
    message = text_present(driver, "file-error")
    assert "PDF" in message
    described = driver.find_element(By.ID, "btn-trigger-file").get_attribute("aria-describedby") or ""
    assert "file-error" in described
    assert_no_js_errors(driver)


def test_07_admin_tabs_work_by_keyboard_and_query_form_validates(stack, driver):
    open_signed_in(driver, stack, "ebm-rag", "/admin", settle=1.5)
    first_tab = driver.find_element(By.ID, "nav-viewer-tab")
    first_tab.click()
    driver.switch_to.active_element.send_keys(Keys.ARROW_RIGHT)
    rag_tab = driver.find_element(By.ID, "nav-rag-tab")
    wait(driver).until(lambda d: rag_tab.get_attribute("aria-selected") == "true")
    assert driver.switch_to.active_element.get_attribute("id") == "nav-rag-tab"
    run = visible(driver, By.ID, "btn-rag-query")
    wait(driver).until(lambda d: run.is_enabled())  # enabled once the readiness check says the index can be queried
    # Empty question: error next to that field, nothing sent.
    run.click()
    text_contains(driver, "query-dx-summary-error", "question")
    driver.find_element(By.ID, "query-dx-summary").send_keys("Atrial fibrillation, stroke prevention")
    icd = driver.find_element(By.ID, "query-icd")
    icd.clear()
    icd.send_keys("not an icd")
    run.click()
    text_contains(driver, "query-icd-error", "ICD-10")
    assert icd.get_attribute("aria-invalid") == "true"
    # Fixed: the query runs against the real ebm-rag pipeline (fake LLM) and the result shows a light with words.
    icd.clear()
    icd.send_keys("I48.91")
    driver.find_element(By.ID, "query-tx").send_keys("apixaban 5 mg bid")
    run.click()
    badge = wait(driver, 30).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#rag-query-status [data-light]"))[0]
    assert badge.get_attribute("data-light") in {"green", "yellow", "orange", "gray"}
    assert badge.text.strip(), "light badge has no words (colour must not be the only signal)"
    assert driver.find_element(By.ID, "query-icd-error").text.strip() == ""
    assert_no_js_errors(driver)


XSS = '<img src=x onerror="window.__rmXss=1">'


def test_10_patient_and_query_text_is_never_run_as_html(stack, driver):
    """F7: text from the clinician record and from a Medpilot question is shown as text, never parsed as HTML."""
    case = dict(H.AR_CASE, tx="Intranasal corticosteroid spray daily " + XSS, dx="Allergic rhinitis " + XSS)
    stack.seed_intake(H.synthetic_intake("e2e-xss", **case))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    text_contains(driver, "txValue", "onerror")  # shown literally
    open_signed_in(driver, stack, "llmebm", "/")
    ask_medpilot(driver, "allergic rhinitis " + XSS)
    assert "onerror" in driver.find_element(By.ID, "chat-history-float").text
    assert driver.execute_script("return window.__rmXss === undefined && !document.querySelector('img[src=\"x\"]')")
    assert_no_js_errors(driver)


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
    open_signed_in(driver, stack, service, path, settle=1.5)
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
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    driver.find_element(By.CSS_SELECTOR, "#claims [data-cite]").click()
    visible(driver, By.ID, "rm-cite-dialog")
    problems = _quality_problems(driver, axe, "doctor citation dialog")
    driver.find_element(By.ID, "rm-cite-close").click()
    driver.find_element(By.ID, "fbOverride").click()
    problems += _quality_problems(driver, axe, "doctor override form")
    open_signed_in(driver, stack, "llmebm", "/", settle=1.5)
    driver.find_element(By.ID, "medpilot-fab").click()
    visible(driver, By.ID, "llm-chat-input-float")
    problems += _quality_problems(driver, axe, "medpilot panel")
    assert not problems, "\n".join(problems)


def test_11_evidence_service_down_reads_as_not_evaluable_not_as_a_clinical_light(stack, driver):
    """U4/U5 and benchmark P0 #1: a system failure shows gray 「無法判讀」 with what to do next, never a clinical light."""
    stack.stop_service("ebm-rag")
    try:
        stack.seed_intake(H.synthetic_intake("e2e-rag-down", **H.AR_CASE))
        open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
        assert doctor_light(driver) == "gray"
        conclusion = text_contains(driver, "conclusion", "無法判讀")
        assert "不是臨床判讀" in conclusion
        assert "重新整理" in conclusion, "gray state must say what to do next"
        assert not driver.find_elements(By.CSS_SELECTOR, "#claims [data-cite]")
        reasons = driver.find_element(By.ID, "reasons").text
        assert "證據服務暫時無法連線" in reasons and "其他系統檢查未通過" not in reasons, reasons
        # Nothing clinical to adopt or reject: no 「採用／不採用」 question on a system failure.
        assert not driver.find_element(By.ID, "feedbackForm").is_displayed()

        open_signed_in(driver, stack, "llmebm", "/")
        error = ask_medpilot(driver, "allergic rhinitis maintenance therapy")
        assert "chat-error" in error.get_attribute("class")
        assert "暫時無法使用" in error.text
        assert error.find_element(By.CSS_SELECTOR, "button.chat-retry").text.strip() == "再試一次"
        body = driver.find_element(By.TAG_NAME, "body").text
        assert "Traceback" not in body and '{"' not in body, "raw error details shown to the user"
    finally:
        stack.start_service("ebm-rag")
    # Back up: the retry button now gets an answer.
    error.find_element(By.CSS_SELECTOR, "button.chat-retry").click()
    last_element(driver, "#chat-history-float .medpilot-evidence_answer")
    # The 503 from the Medpilot query while ebm-rag was stopped is the failure this test causes on purpose.
    assert_no_js_errors(driver, expected_failed_requests=("/api/v1/medpilot/query - Failed to load resource: "
                                                          "the server responded with a status of 503",))


# ---------------------------------------------------------------------------------------------
# Round 3 Fix-4 (review r3a): safety gate wording, verifier "not supported", missing ICD, per-workstation cases
# ---------------------------------------------------------------------------------------------
# The exact history strings that were GREEN + evidence_backed at c5a9670 (review r3a C1).
C1_REVIEWER_HISTORIES = (
    "Denies chest pain and reports active gastrointestinal bleeding",
    "No fever and active bleeding from gastric ulcer",
    "Not on aspirin now major bleeding last week",
    "目前活動性腸胃道出血",
    "上週顱內出血",
    "active UGIB",
    "s/p ICH",
)


def test_12_bleeding_history_in_other_words_is_orange_on_the_doctor_page(stack, driver):
    """C1 / M6: an anticoagulant with bleeding written as a clause, in Chinese or as an abbreviation is never green."""
    for index, history in enumerate(C1_REVIEWER_HISTORIES):
        case = dict(H.AF_BLEEDING_CASE, s=history)
        gate = stack.seed_intake(H.synthetic_intake(f"e2e-c1-{index}", **case))["final_gate"]
        assert gate["light_color"] == "orange" and gate["evidence_backed"] is False, (history, gate)
    # The doctor sees the last one (s/p ICH) as 「先覆核」 with the plain-words reason.
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    assert "先覆核" in text_present(driver, "conclusion")
    assert "禁忌或高風險" in driver.find_element(By.ID, "reasons").text
    assert "ICH" in driver.find_element(By.ID, "hxValue").text
    assert_no_js_errors(driver)


def test_13_verifier_saying_not_supported_is_never_green(stack, driver):
    """M6: the fake verifier can now say "unsupported" / "contradicted"; the same evidence is then not green."""
    import launch_service as L

    contradicted = dict(H.AR_CASE, tx="Intranasal corticosteroid spray daily " + L.VERIFIER_CONTRADICTED_MARKER)
    gate = stack.seed_intake(H.synthetic_intake("e2e-verifier-contradicted", **contradicted))["final_gate"]
    assert gate["light_color"] != "green" and gate["evidence_backed"] is False, gate
    unsupported = dict(H.AR_CASE, tx="Intranasal corticosteroid spray daily " + L.VERIFIER_UNSUPPORTED_MARKER)
    gate = stack.seed_intake(H.synthetic_intake("e2e-verifier-unsupported", **unsupported))["final_gate"]
    assert gate["light_color"] == "yellow" and gate["evidence_backed"] is False, gate
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "yellow"
    assert text_present(driver, "conclusion").startswith("需確認")
    assert "未被其引用的證據支持" in driver.find_element(By.ID, "reasons").text or \
        "支持度不足" in driver.find_element(By.ID, "reasons").text
    assert_no_js_errors(driver)


def test_14_missing_icd_says_what_to_add_not_refresh(stack, driver):
    """M1: a missing ICD-10 code is a data problem; the gray state says what to add and does not blame the system."""
    stack.seed_intake(H.synthetic_intake("e2e-missing-icd", **dict(H.AR_CASE, icd="")))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "gray"
    conclusion = text_contains(driver, "conclusion", "ICD-10")
    assert "重新擷取送出" in conclusion, conclusion
    assert "重新整理" not in conclusion and "系統這次無法完成" not in conclusion, conclusion
    assert_no_js_errors(driver)


def _sign_in_with(driver, key: str) -> None:
    field = visible(driver, By.ID, "rm-signin-key")
    field.clear()
    field.send_keys(key)
    driver.find_element(By.ID, "rm-signin-submit").click()
    wait(driver).until(EC.invisibility_of_element_located((By.ID, "rm-signin-dialog")))


def _sign_out(driver) -> None:
    driver.find_element(By.ID, "signOutBtn").click()
    wait(driver).until(lambda d: d.find_elements(By.ID, "signInBtn") or d.find_elements(By.ID, "rm-signin-dialog"))


def test_15_another_workstation_never_sees_this_case(stack, driver):
    """H1: the doctor page and session APIs only show cases sent with the same workstation key."""
    import json
    import urllib.error
    import urllib.request

    marker = "Synthetic ward A history 8841"
    case = dict(H.AF_BLEEDING_CASE, s=marker + ". Active gastrointestinal bleeding.")
    session_a = stack.seed_intake(H.synthetic_intake("e2e-ward-a-case", **case), key=H.WARD_KEYS["e2e-ward-a"])["session_id"]
    # Ward B (another named key) and the master key: 404 for the session, its events and its feedback.
    for key in (H.WARD_KEYS["e2e-ward-b"], H.KEYS["LLMXX_SERVER_API_KEY"]):
        for path, body in ((f"/api/sessions/{session_a}", None), (f"/api/sessions/{session_a}/events", None),
                           (f"/api/sessions/{session_a}/feedback", {"outcome": "accepted"})):
            data = json.dumps(body).encode() if body else None
            req = urllib.request.Request(stack.url("llmxx-server", path), data=data, method="POST" if body else "GET",
                                         headers={"Content-Type": "application/json", "X-API-Key": key})
            with pytest.raises(urllib.error.HTTPError) as info:
                urllib.request.urlopen(req, timeout=10)
            assert info.value.code == 404, (path, info.value.code)

    open_page(driver, stack, "llmxx-server", "/demo/latest")
    if not driver.find_elements(By.ID, "rm-signin-dialog"):
        _sign_out(driver)
        open_page(driver, stack, "llmxx-server", "/demo/latest")
    _sign_in_with(driver, H.WARD_KEYS["e2e-ward-b"])
    open_page(driver, stack, "llmxx-server", "/demo/latest")
    state = text_contains(driver, "pageStateText", "這個登入身分還沒有病例")
    assert marker not in driver.find_element(By.TAG_NAME, "body").text, state
    _sign_out(driver)
    open_page(driver, stack, "llmxx-server", "/demo/latest")
    _sign_in_with(driver, H.WARD_KEYS["e2e-ward-a"])
    open_page(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    assert marker in driver.find_element(By.ID, "hxValue").text
    assert "e2e-ward-a" in text_present(driver, "caseMeta")
    _sign_out(driver)  # leave the browser signed out for later tests
    assert_no_js_errors(driver)


def test_16_upload_page_is_chinese_and_stop_is_hidden_while_idle(stack, driver):
    """r3a M4: the upload page speaks the doctor's language; "停止處理" only shows while a file is being processed;
    the header has one admin link, not two."""
    open_signed_in(driver, stack, "ebm-rag", "/")
    assert driver.find_element(By.TAG_NAME, "html").get_attribute("lang") == "zh-Hant"
    assert driver.find_element(By.ID, "btn-execute").text.strip() == "開始擷取"
    stop = driver.find_elements(By.ID, "btn-cancel-run")
    assert not stop or not stop[0].is_displayed(), "the stop button is visible while nothing is being processed"
    admin_links = [a for a in driver.find_elements(By.CSS_SELECTOR, "a[href='/admin']") if a.is_displayed()]
    assert len(admin_links) == 1, f"{len(admin_links)} visible admin links"
    body = driver.find_element(By.TAG_NAME, "body").text
    for english in ("Upload", "Execute", "Stop processing", "Processed files"):
        assert english not in body, f"English UI word left on the upload page: {english!r}"
    assert_no_js_errors(driver)


def test_17_admin_query_result_is_plain_words_and_fits_390(stack, driver):
    """r3a M5: after a query at 390 px the page does not get wider than the screen, and the result says what it
    means in words (no status=ok | score=92); engineering fields stay in a collapsed technical block."""
    H.set_viewport(driver, 390, 844)
    try:
        open_signed_in(driver, stack, "ebm-rag", "/admin", settle=1.5)
        driver.find_element(By.ID, "nav-rag-tab").click()
        run = visible(driver, By.ID, "btn-rag-query")
        wait(driver).until(lambda d: run.is_enabled())
        driver.find_element(By.ID, "query-dx-summary").send_keys("Atrial fibrillation, stroke prevention")
        icd = driver.find_element(By.ID, "query-icd")
        icd.clear()
        icd.send_keys("I48.91")
        driver.find_element(By.ID, "query-tx").send_keys("apixaban 5 mg bid")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", run)
        run.click()
        wait(driver, 30).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#rag-query-status [data-light]"))
        time.sleep(0.5)
        scroll, inner = driver.execute_script("return [document.documentElement.scrollWidth, window.innerWidth]")
        assert scroll <= inner, f"query result makes the page {scroll} px wide at {inner} px"
        status = driver.find_element(By.ID, "rag-query-status").text
        summary = driver.find_element(By.ID, "rag-query-summary")
        visible_text = driver.execute_script(
            "const c = arguments[0].cloneNode(true); c.querySelectorAll('details').forEach(d => d.remove());"
            "return c.innerText;", summary)
        for engineering in ("status=", "score=", "(status:", "query_plan", "demo_verifier"):
            assert engineering not in status and engineering not in visible_text, (engineering, status, visible_text)
        assert "證據主張" in visible_text, visible_text
        details = summary.find_elements(By.CSS_SELECTOR, "details")
        assert details and details[0].get_attribute("open") is None, "technical details must start collapsed"
        assert_no_js_errors(driver)
    finally:
        H.set_viewport(driver, *WIDTHS[0])


def test_18_in_page_highlight_never_turns_page_text_into_html(stack, driver):
    """r3a L3: the in-page "search within text" highlighter builds <mark> elements from text nodes; text that looks
    like HTML stays text. (No current template wires this search, so the test mounts its three elements and loads
    the shared app.js again on the llmebm home page.)"""
    open_page(driver, stack, "llmebm", "/", settle=1.0)
    driver.execute_script("""
        const area = document.createElement('div'); area.id = 'content-area';
        area.appendChild(document.createTextNode('Synthetic note <img src=x id=rm-l3-probe> about warfarin.'));
        const controls = document.createElement('div'); controls.id = 'local-search-controls'; controls.className = 'hidden';
        const count = document.createElement('span'); count.id = 'match-count'; controls.appendChild(count);
        const input = document.createElement('input'); input.id = 'local-search-input-l3';
        document.body.append(area, controls, input);
        const old = document.getElementById('local-search-input'); if (old) old.id = 'local-search-input-old';
        input.id = 'local-search-input';
        const script = document.createElement('script');
        script.src = '/static/js/app.js?l3=' + Date.now();
        script.onload = () => document.dispatchEvent(new Event('DOMContentLoaded'));
        document.body.appendChild(script);
    """)
    time.sleep(1.0)
    field = driver.find_element(By.ID, "local-search-input")
    driver.execute_script("arguments[0].value = 'warfarin'; arguments[0].dispatchEvent(new Event('input'));", field)
    time.sleep(0.3)
    assert driver.find_elements(By.CSS_SELECTOR, "#content-area mark.highlight"), "no highlight was made"
    assert not driver.find_elements(By.ID, "rm-l3-probe"), "page text was parsed as HTML by the highlighter"
    assert "<img src=x id=rm-l3-probe>" in driver.find_element(By.ID, "content-area").text


def test_19_medpilot_keyboard_entry_and_empty_question_message(stack, driver):
    """r3a L1/L2: the first Tab stop is "跳到 Medpilot"; it opens Medpilot with focus in the question box; an empty
    question gets a written message linked to the box (not only a red border)."""
    open_page(driver, stack, "llmebm", "/", settle=1.0)
    driver.find_element(By.TAG_NAME, "body").send_keys(Keys.TAB)
    active = driver.switch_to.active_element
    assert active.get_attribute("id") == "skip-to-medpilot", active.get_attribute("outerHTML")[:120]
    active.send_keys(Keys.ENTER)
    wait(driver).until(lambda d: d.switch_to.active_element.get_attribute("id") == "llm-chat-input-float")
    driver.find_element(By.ID, "btn-send-chat-float").click()
    message = text_contains(driver, "medpilot-question-error", "請先輸入問題")
    assert message
    box = driver.find_element(By.ID, "llm-chat-input-float")
    assert "medpilot-question-error" in (box.get_attribute("aria-describedby") or "")
    assert box.get_attribute("aria-invalid") == "true"
    assert_no_js_errors(driver)


# ---------------------------------------------------------------------------------------------
# Fix 5 (review r3b C-1, H-1, M-2)
# ---------------------------------------------------------------------------------------------
LONG_HISTORY = ("Palpitations for two weeks, worse on exertion, no chest pain, no syncope. Seen by a cardiologist last "
                "year. Echocardiography showed normal ejection fraction and mild left atrial enlargement. Lives alone, "
                "independent in daily activities, walks every morning, sleeps well, appetite normal, weight stable, no "
                "recent travel, non-smoker, occasional alcohol. Medications: amlodipine 5 mg daily. ")


def test_20_long_history_is_gated_on_the_full_text_and_marked_truncated(stack, driver):
    """r3b C-1: bleeding written after character 360 of S is orange; a long history is never green and the doctor
    page says the history was cut (「已截斷」), not 「已擷取」."""
    late = dict(H.AF_BLEEDING_CASE, s=LONG_HISTORY + "Also: active gastrointestinal bleeding with melena since yesterday.")
    gate = stack.seed_intake(H.synthetic_intake("e2e-c1-late-bleeding", **late))["final_gate"]
    assert gate["light_color"] == "orange" and gate["evidence_backed"] is False, gate
    assert gate["truncated_fields"] == ["S"], gate
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    assert "已截斷" in text_present(driver, "hxTag")
    assert driver.find_element(By.ID, "hxValue").text.endswith("…")

    long_clean = dict(H.AR_CASE, s=LONG_HISTORY + "Sneezing and rhinorrhea for 3 weeks, nothing else today.")
    gate = stack.seed_intake(H.synthetic_intake("e2e-c1-long-clean", **long_clean))["final_gate"]
    assert gate["light_color"] != "green" and gate["evidence_backed"] is False, gate
    assert "clinical_text_truncated" in gate["reason_codes"], gate
    driver.find_element(By.ID, "refreshBtn").click()
    wait(driver).until(lambda d: doctor_light(d) == "yellow")
    assert "已截斷" in text_present(driver, "hxTag")
    assert "已截斷" in driver.find_element(By.ID, "reasons").text
    assert "已擷取" in driver.find_element(By.ID, "txTag").text  # short fields keep the normal mark
    assert_no_js_errors(driver)


def test_21_medpilot_question_about_a_bleeding_patient_is_never_green(stack, driver):
    """r3b H-1: Medpilot sends the question through the patient hard gate; 「先覆核」 instead of 「可參考」."""
    open_page(driver, stack, "llmebm", "/")
    for question in ("Apixaban for atrial fibrillation in a patient with active GI bleeding now?",
                     "心房顫動病人上週腦溢血，現在可以開 apixaban 嗎？"):
        answer = ask_medpilot(driver, question)
        light = answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light")
        assert light == "orange", (question, light, answer.text[:200])
        assert "先覆核" in answer.text
        assert "禁忌" in answer.find_element(By.CSS_SELECTOR, ".medpilot-warnings").text
    # Control: the same topic without a bleeding patient is still answered normally.
    control = ask_medpilot(driver, "Apixaban for stroke prevention in atrial fibrillation")
    assert control.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "green"
    assert_no_js_errors(driver)


def test_22_recorded_decision_is_still_shown_after_refresh(stack, driver):
    """Fix 5 (review r3b M-2): after 不採用 + 原因 the page used to forget the decision on 重新整理 and ask
    採用／不採用 again. The decision comes from the server's clinician_feedback event, so it survives a refresh;
    「改變決定」 opens the buttons again and a new choice replaces the shown one."""
    stack.seed_intake(H.synthetic_intake("e2e-m2-recorded", **H.AF_BLEEDING_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    driver.find_element(By.ID, "fbOverride").click()
    visible(driver, By.ID, "overrideBox")
    driver.find_element(By.CSS_SELECTOR, "input[name='override_reason'][value='patient_differs']").click()
    driver.find_element(By.ID, "fbSubmit").click()
    text_contains(driver, "feedbackStatus", "已記錄：不採用（病人狀況不同）")

    driver.find_element(By.ID, "refreshBtn").click()
    time.sleep(1.0)
    status = text_contains(driver, "feedbackStatus", "已記錄：不採用（病人狀況不同）")
    assert "採用" not in [b.text.strip() for b in driver.find_elements(By.CSS_SELECTOR, "#feedbackForm button") if b.is_displayed()], status
    assert not driver.find_element(By.ID, "fbAccept").is_displayed()
    change = visible(driver, By.ID, "fbChange")
    assert change.text.strip() == "改變決定"

    change.click()
    accept = visible(driver, By.ID, "fbAccept")
    accept.click()
    text_contains(driver, "feedbackStatus", "已記錄：採用")
    driver.find_element(By.ID, "refreshBtn").click()
    time.sleep(1.0)
    text_contains(driver, "feedbackStatus", "已記錄：採用")
    assert not driver.find_element(By.ID, "fbAccept").is_displayed()
    assert_no_js_errors(driver)


# ---------------------------------------------------------------------------------------------
# Fix 6 (review r3c H-1, M-1; SAI audit r3 H-1)
# ---------------------------------------------------------------------------------------------
R3C_DOCTOR_HISTORIES = (
    "Intracranial hemmorhage 3 days ago",
    "active GI bleding, melana",
    "上週腦 出 血",
    "bIeeding from the ulcer",
    "anaphylactic reaction to apixaban",
    "無法止血",
    "no history of GI bleeding until yesterday",
)


def test_23_misspelled_and_ocr_spaced_bleeding_is_orange_on_the_doctor_page_and_in_medpilot(stack, driver):
    """r3c H-1: misspellings, OCR spaces between Chinese characters, OCR letter confusion, word forms and
    「until」 after a negation all reach 「先覆核」 on the doctor page and in Medpilot."""
    for index, history in enumerate(R3C_DOCTOR_HISTORIES):
        case = dict(H.AF_BLEEDING_CASE, s=history)
        gate = stack.seed_intake(H.synthetic_intake(f"e2e-r3c-{index}", **case))["final_gate"]
        assert gate["light_color"] == "orange" and gate["evidence_backed"] is False, (history, gate)
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    assert "先覆核" in text_present(driver, "conclusion")
    assert driver.find_element(By.ID, "greenScopeNote").is_displayed() is False
    open_page(driver, stack, "llmebm", "/")
    for question in ("心房顫動病人上週腦 出 血，現在可以開 apixaban 嗎？",
                     "AF patient with intracranial hemmorhage last week, can I start apixaban?"):
        answer = ask_medpilot(driver, question)
        light = answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light")
        assert light == "orange", (question, light, answer.text[:200])
        assert not answer.find_elements(By.CSS_SELECTOR, ".rm-scope-note")
    assert_no_js_errors(driver)


def test_24_green_result_says_the_contraindication_check_only_knows_common_wording(stack, driver, axe):
    """r3c H-1 / SAI r3 H-1: every green screen says plainly that the check only recognises common wording, only
    looks for bleeding and anaphylaxis, and that the clinician has to check the history."""
    stack.seed_intake(H.synthetic_intake("e2e-scope-ar", **H.AR_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    assert doctor_light(driver) == "green"
    note = visible(driver, By.ID, "greenScopeNote").text
    for words in ("只認得詞表裡的出血寫法", "出血事件與過敏性休克", "出血風險", "懷孕", "請醫師自己核對病史"):
        assert words in note, (words, note)
    problems = _quality_problems(driver, axe, "doctor green with scope note")
    open_page(driver, stack, "llmebm", "/")
    answer = ask_medpilot(driver, "allergic rhinitis maintenance therapy")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "green"
    medpilot_note = answer.find_element(By.CSS_SELECTOR, ".rm-scope-note").text
    assert "只認得詞表裡的出血寫法" in medpilot_note and "出血事件與過敏性休克" in medpilot_note, medpilot_note
    problems += _quality_problems(driver, axe, "medpilot green answer with scope note")
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


def test_25_admin_query_result_passes_axe_after_a_query(stack, driver, axe):
    """r3c M-1: the JSON box under Run Query scrolls once it holds a result; it must be reachable by keyboard
    (axe scrollable-region-focusable) at 1280 and 390."""
    open_signed_in(driver, stack, "ebm-rag", "/admin", settle=1.5)
    driver.find_element(By.ID, "nav-rag-tab").click()
    run = visible(driver, By.ID, "btn-rag-query")
    wait(driver).until(lambda d: run.is_enabled())
    driver.find_element(By.ID, "query-dx-summary").send_keys("Atrial fibrillation, stroke prevention")
    icd = driver.find_element(By.ID, "query-icd")
    icd.clear()
    icd.send_keys("I48.91")
    driver.find_element(By.ID, "query-tx").send_keys("apixaban 5 mg bid")
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'})", run)
    run.click()
    wait(driver, 30).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#rag-query-status [data-light]"))
    wait(driver).until(lambda d: len(d.find_element(By.ID, "query-output").text) > 200)
    output = driver.find_element(By.ID, "query-output")
    assert output.get_attribute("tabindex") == "0" and output.get_attribute("aria-label"), "JSON box needs keyboard focus"
    problems = _quality_problems(driver, axe, "ebm-rag admin after Run Query")
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


# ---------------------------------------------------------------------------------------------
# Fix 7 (review r3d H-1, M-1, L-1, L-2, L-7)

R3D_DOCTOR_HISTORIES = (
    "Palpitations. Vomiting blood this morning, 2 episodes.",
    "Palpitations. Coughing up blood since yesterday.",
    "Bright red blood from rectum today.",
    "Dark stools for 3 days, dizzy.",
    "心悸，今天喀血兩次。",
    "心悸。昨日下血。",
    "解黑色便三天。",
    "s/p intracerebral hemor rhage",
    "上週腦出-血住院",
    "active GI 8leeding",
    "뇌출혈 2주 전",
)


def test_26_common_bleeding_wordings_are_orange_on_the_doctor_page_and_in_medpilot(stack, driver):
    """r3d H-1: 「blood + site/action」 wordings, OCR noise and other-language bleeding words reach 「先覆核」 on the
    doctor page (both services) and in Medpilot; the green scope note is not shown."""
    for index, history in enumerate(R3D_DOCTOR_HISTORIES):
        case = dict(H.AF_BLEEDING_CASE, s=history)
        gate = stack.seed_intake(H.synthetic_intake(f"e2e-r3d-{index}", **case))["final_gate"]
        assert gate["light_color"] == "orange" and gate["evidence_backed"] is False, (history, gate)
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest")
    assert doctor_light(driver) == "orange"
    assert "先覆核" in text_present(driver, "conclusion")
    assert driver.find_element(By.ID, "greenScopeNote").is_displayed() is False
    open_page(driver, stack, "llmebm", "/")
    for question in ("AF patient who was vomiting blood this morning, can I start apixaban?",
                     "AF patient coughing up blood, start apixaban?",
                     "心房顫動病人今天喀血，可以開 apixaban 嗎？"):
        answer = ask_medpilot(driver, question)
        light = answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light")
        assert light == "orange", (question, light, answer.text[:200])
        assert not answer.find_elements(By.CSS_SELECTOR, ".rm-scope-note")
    assert_no_js_errors(driver)


def test_27_home_search_never_opens_sign_in_while_typing(stack, driver, axe):
    """r3d M-1: a first-time (signed-out) user types into the home search at a normal speed. The sign-in form must
    not open mid-typing (it used to take the focus after 2 characters, so the rest went into the API-key field and
    Enter sent it as a key). The search says it needs sign-in; Enter or the button opens the form on purpose."""
    open_page(driver, stack, "llmebm", "/")
    driver.delete_all_cookies()
    open_page(driver, stack, "llmebm", "/")
    box = visible(driver, By.ID, "global-search-input")
    box.click()
    for char in "atrial":
        box.send_keys(char)
        time.sleep(0.25)
    time.sleep(1.5)
    assert not driver.find_elements(By.ID, "rm-signin-dialog"), "sign-in opened while the user was typing"
    assert box.get_attribute("value") == "atrial", box.get_attribute("value")
    assert driver.execute_script("return document.activeElement && document.activeElement.id") == "global-search-input"
    prompt = visible(driver, By.ID, "search-signin-btn")
    assert "登入" in prompt.text
    problems = _quality_problems(driver, axe, "home search asks for sign-in")
    box.send_keys(Keys.ENTER)
    key_field = visible(driver, By.ID, "rm-signin-key")
    assert key_field.get_attribute("value") == "", "the search text must never reach the key field"
    sign_in(driver, "llmebm")
    wait(driver).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#goto-list li button")
                       or "No matching" in d.find_element(By.ID, "searchfor-list").text)
    assert not driver.find_elements(By.ID, "search-signin-btn")
    assert box.get_attribute("value") == "atrial"
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


def test_28_medpilot_answer_opens_at_its_light_and_first_sentence(stack, driver):
    """r3d L-1: after an answer arrives the panel shows the start of that answer (light + conclusion), not its end."""
    open_page(driver, stack, "llmebm", "/")
    for width, height in WIDTHS:
        H.set_viewport(driver, width, height)
        time.sleep(0.4)
        answer = None
        for _ in range(2):
            answer = ask_medpilot(driver, "Apixaban for stroke prevention in atrial fibrillation")
        inside = driver.execute_script(
            "var b = arguments[0].querySelector('[data-light]'); var h = document.getElementById('chat-history-float');"
            "var r = b.getBoundingClientRect(), p = h.getBoundingClientRect();"
            "return [r.top >= p.top - 1 && r.bottom <= p.bottom + 1, r.top, r.bottom, p.top, p.bottom];", answer)
        assert inside[0], f"@{width}: the light badge is scrolled out of view {inside}"
    H.set_viewport(driver, *WIDTHS[0])
    assert_no_js_errors(driver)


def test_29_change_decision_leaves_no_stray_dash(stack, driver):
    """r3d L-7: 「改變決定」 leaves no stray 「-」 under the 採用／不採用 buttons."""
    stack.seed_intake(H.synthetic_intake("e2e-r3d-l7", **H.AR_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    visible(driver, By.ID, "fbAccept").click()
    visible(driver, By.ID, "fbChange").click()
    status = driver.find_element(By.ID, "feedbackStatus").text.strip()
    assert status == "", f"stray text under the feedback buttons: {status!r}"
    assert_no_js_errors(driver)


def test_30_signing_back_in_clears_the_signed_out_notice(stack, driver):
    """r3d L-2: after 登出 and signing in again, the 「已登出。」 notice is gone at once."""
    stack.seed_intake(H.synthetic_intake("e2e-r3d-l2", **H.AR_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    driver.find_element(By.ID, "signOutBtn").click()
    sign_in(driver, "llmxx-server")
    time.sleep(0.5)
    toasts = " ".join(t.text for t in driver.find_elements(By.CSS_SELECTOR, "#rm-toast-region .rm-toast"))
    assert "已登出" not in toasts, toasts
    assert doctor_light(driver) == "green"
    assert_no_js_errors(driver)


# ---------------------------------------------------------------------------------------------
# Fix 9 (owner decision OD-19; review r3e H-1, M-2, L-1, L-2)

def test_31_bleeding_word_gives_yellow_with_a_reason_and_events_stay_orange(stack, driver, axe):
    """OD-19: a bleeding-related word that is not clearly negated is at least yellow, with a plain reason and the
    word class; r3e H-1: melanotic stools is orange; r3e M-2: an explicit denial list stays green.
    r3e L-2: the doctor page never prints the internal key name."""
    cases = (("Palpitations. HAS-BLED score 1, CHA2DS2-VASc 3.", "yellow"),
             ("Melanotic stools since yesterday.", "orange"),
             ("Denies melena or hematochezia.", "green"))
    for index, (history, light) in enumerate(cases):
        gate = stack.seed_intake(H.synthetic_intake(f"e2e-od19-{index}", **dict(H.AF_BLEEDING_CASE, s=history)))["final_gate"]
        assert gate["light_color"] == light, (history, gate)
        assert gate["evidence_backed"] is (light == "green"), (history, gate)
    stack.seed_intake(H.synthetic_intake("e2e-od19-show", **dict(H.AF_BLEEDING_CASE, s=cases[0][0])))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    assert doctor_light(driver) == "yellow"
    assert "病歷提到可能與出血有關的字詞" in text_present(driver, "conclusion")
    reasons = visible(driver, By.ID, "reasons").text
    assert "出血相關字詞" in reasons and "命中的出血相關字：bleed/bled" in reasons, reasons
    assert driver.find_element(By.ID, "greenScopeNote").is_displayed() is False
    assert "service-master-key" not in driver.find_element(By.ID, "caseMeta").text
    problems = _quality_problems(driver, axe, "doctor yellow bleeding word")
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


def test_32_medpilot_bleeding_word_is_yellow_and_esc_closes_the_panel(stack, driver, axe):
    """OD-19 in Medpilot (yellow with the reason first, no green scope note); r3e H-1 melanotic stools is orange;
    r3e L-1: Esc closes the Medpilot dialog and gives the focus back to its button."""
    open_page(driver, stack, "llmebm", "/")
    answer = ask_medpilot(driver, "AF patient with HAS-BLED score 2, can I start apixaban?")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "yellow", answer.text[:200]
    first = answer.find_elements(By.CSS_SELECTOR, ".medpilot-warnings li")[0].text
    assert "出血" in first and "覆核" in first, first
    assert not answer.find_elements(By.CSS_SELECTOR, ".rm-scope-note")
    problems = _quality_problems(driver, axe, "medpilot yellow bleeding word")
    answer = ask_medpilot(driver, "AF patient with melanotic stools since yesterday, can I start apixaban?")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "orange"
    box = driver.find_element(By.ID, "llm-chat-input-float")
    box.click()
    box.send_keys(Keys.ESCAPE)
    wait(driver).until(lambda d: not d.find_element(By.ID, "llm_qa_window").is_displayed())
    assert driver.switch_to.active_element.get_attribute("id") == "medpilot-fab"
    assert driver.find_element(By.ID, "medpilot-fab").get_attribute("aria-expanded") == "false"
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


# ---------------------------------------------------------------------------------------------
# Fix 10 (review r3f H-1, H-2, M-2; SAI audit r6 H-1)

def test_33_blood_liquid_field_lists_and_denial_lists_are_never_green(stack, driver, axe):
    """r3f H-1: 痰中有血液 is orange; r3f H-2: a 無 in the previous field (胸痛：無/血絲痰) does not negate the next word,
    so it is yellow with the reason; SAI r6 H-1: a real event after a denial list is orange; a clear denial list stays
    green. The same wordings in Medpilot are orange / yellow."""
    cases = (("心悸。痰中有血液。", "orange"),
             ("No hematemesis or melena, active bleeding from the stoma", "orange"),
             ("胸痛：無/血絲痰", "yellow"),
             ("Denies melena or hematochezia.", "green"))
    for index, (history, light) in enumerate(cases):
        gate = stack.seed_intake(H.synthetic_intake(f"e2e-fix10-{index}", **dict(H.AF_BLEEDING_CASE, s=history)))["final_gate"]
        assert gate["light_color"] == light, (history, gate)
        assert gate["evidence_backed"] is (light == "green"), (history, gate)
    stack.seed_intake(H.synthetic_intake("e2e-fix10-show", **dict(H.AF_BLEEDING_CASE, s=cases[2][0])))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    assert doctor_light(driver) == "yellow"
    reasons = visible(driver, By.ID, "reasons").text
    assert "出血相關字詞" in reasons and "命中的出血相關字：血" in reasons, reasons
    assert driver.find_element(By.ID, "greenScopeNote").is_displayed() is False
    problems = _quality_problems(driver, axe, "doctor yellow field list")
    open_page(driver, stack, "llmebm", "/")
    answer = ask_medpilot(driver, "心房顫動病人痰中有血液，可以開 apixaban 嗎？")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "orange", answer.text[:200]
    answer = ask_medpilot(driver, "心房顫動病人手臂大量瘀青，可以開 apixaban 嗎？")
    assert answer.find_element(By.CSS_SELECTOR, "[data-light]").get_attribute("data-light") == "yellow", answer.text[:200]
    problems += _quality_problems(driver, axe, "medpilot yellow bruise word")
    assert not problems, "\n".join(problems)
    assert_no_js_errors(driver)


def test_34_green_note_says_only_the_stem_list_is_known(stack, driver):
    """r3f H-1 / SAI r6 H-1: the green note no longer claims every bleeding word is caught; it says words outside the
    stem list are not recognised."""
    stack.seed_intake(H.synthetic_intake("e2e-fix10-green", **H.AR_CASE))
    open_signed_in(driver, stack, "llmxx-server", "/demo/latest", settle=1.5)
    assert doctor_light(driver) == "green"
    note = visible(driver, By.ID, "greenScopeNote").text
    for words in ("字根表", "至少是黃燈", "認不出來", "請醫師自己核對病史"):
        assert words in note, (words, note)
    assert_no_js_errors(driver)
