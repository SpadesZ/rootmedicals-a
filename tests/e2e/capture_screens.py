"""Capture UX screenshots of every main task, screen and state at 1280x800 and 390x844 (Round 3 U3).

模組定位: 截圖腳本（不是測試）。用 harness 啟動真的三個服務（假 LLM / 合成資料），用 Selenium 走 UX_TASKS.md 的主要任務並截圖。
用法: xvfb-run -a python tests/e2e/capture_screens.py <out_dir>
     （ROOTMEDICALS_E2E_BROWSER=chrome 改用 Chrome）。檔名 <nn>-<task>-<state>-<width>.png，nn 對應 UX_TASKS.md 的任務編號。
     截圖不 commit 進 repo。
維護提醒: 畫面 id 改了要同步這裡與 test_browser_e2e.py；新增任務或狀態時同步 docs/commercial-grade/UX_TASKS.md。
版本: v0.5（2026-12-22 Fix 10：新增 01-doctor-orange-sputum-blood-zh、01-doctor-yellow-field-list-zh、
      01-doctor-orange-after-denial-list、04-medpilot-orange-sputum-blood-zh、04-medpilot-yellow-bruise-zh（審查 r3f H-1、H-2、M-1，SAI r6 H-1））
  v0.4（2026-12-22 Fix 9：新增 01-doctor-yellow-bleeding-word、01-doctor-orange-melanotic（OD-19、審查 r3e H-1、M-2）、
      04-medpilot-yellow-bleeding-word、04-medpilot-orange-melanotic）
  v0.3（2026-12-12 Round 3 Fix-4：新增 01-doctor-orange-bleeding-words（C1）、01-doctor-other-workstation（H1）、
      03-doctor-missing-icd 改用會變灰燈的病例（M1）、05 走首頁→Cardiology→AF（M3）、07-admin-query-result 含整頁（M5））
  v0.2（2026-12-12 Round 3 Fix-3：重寫成依任務命名、等待畫面狀態而不是固定秒數、補 loading／error／
      欄位錯誤／服務停機（灰色無法判讀）狀態；拿掉 before 模式——修正前的截圖已在 before/ 資料夾）
  v0.1（2026-12-11 建立，WIP 未審查）
"""

from __future__ import annotations

import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import harness as H  # noqa: E402

from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

WIDTHS = ((1280, 800), (390, 844))
SAVED: list[str] = []


def shoot(driver, out: pathlib.Path, name: str, full: bool = False, element_id: str | None = None) -> None:
    """Save <name>-<width>.png at both widths. full=True grows the window to the page height (max 2400 px)."""
    for width, height in WIDTHS:
        H.set_viewport(driver, width, height)
        time.sleep(0.4)
        if element_id:
            driver.execute_script("var e=document.getElementById(arguments[0]); if (e) e.scrollIntoView({block:'start'});",
                                  element_id)
            time.sleep(0.2)
        if full:
            body = driver.execute_script("return Math.min(document.documentElement.scrollHeight, 2400)")
            H.set_viewport(driver, width, max(height, int(body)))
            time.sleep(0.3)
        path = out / f"{name}-{width}.png"
        driver.save_screenshot(str(path))
        SAVED.append(path.name)
        print("saved", path.name, flush=True)
    H.set_viewport(driver, *WIDTHS[0])


def wait(driver, timeout: float = 20):
    return WebDriverWait(driver, timeout)


def sign_in(driver, service: str, key: str | None = None) -> None:
    field = wait(driver).until(EC.visibility_of_element_located((By.ID, "rm-signin-key")))
    field.clear()
    field.send_keys(key or H.KEYS[H.SERVICE_KEY[service]])
    driver.find_element(By.ID, "rm-signin-submit").click()
    if key is None:
        wait(driver).until(EC.invisibility_of_element_located((By.ID, "rm-signin-dialog")))


def switch_doctor_key(driver, stack, key: str) -> None:
    """Sign out of the doctor page and sign in again with another workstation key."""
    driver.find_element(By.ID, "signOutBtn").click()
    wait(driver).until(lambda d: d.find_elements(By.ID, "signInBtn") or d.find_elements(By.ID, "rm-signin-dialog"))
    driver.get(stack.url("llmxx-server", "/demo/latest"))
    sign_in(driver, "llmxx-server", key=key)
    wait(driver).until(EC.invisibility_of_element_located((By.ID, "rm-signin-dialog")))
    driver.get(stack.url("llmxx-server", "/demo/latest"))
    time.sleep(1.0)


def open_signed_in(driver, stack, service: str, path: str) -> None:
    driver.get(stack.url(service, path))
    time.sleep(1.0)
    if driver.find_elements(By.ID, "rm-signin-dialog"):
        sign_in(driver, service)
        driver.get(stack.url(service, path))
        time.sleep(1.0)


def doctor_ready(driver, light: str | None = None) -> None:
    def ready(d):
        current = d.execute_script("var b = document.querySelector('#lightBadge [data-light]');"
                                   " return b ? b.getAttribute('data-light') : null;")
        return current and (light is None or current == light)
    wait(driver).until(ready)


MEDPILOT_DONE = ("#chat-history-float .medpilot-evidence_answer, #chat-history-float .medpilot-insufficient_evidence, "
                 "#chat-history-float .chat-error")


def medpilot_send(driver, question: str) -> int:
    if not driver.find_element(By.ID, "llm-chat-input-float").is_displayed():
        driver.find_element(By.ID, "medpilot-fab").click()
    before = len(driver.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE))
    box = wait(driver).until(EC.visibility_of_element_located((By.ID, "llm-chat-input-float")))
    box.clear()
    box.send_keys(question)
    driver.find_element(By.ID, "btn-send-chat-float").click()
    return before


def medpilot_done(driver, before: int, timeout: float = 30) -> None:
    wait(driver, timeout).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE)) > before)
    time.sleep(0.3)


def main(out_dir: str) -> None:
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stack = H.Stack(pathlib.Path(tempfile.mkdtemp(prefix="rm-shots-"))).start()
    driver = H.make_driver(*WIDTHS[0])
    try:
        # ---- 01 doctor reads the result and checks the source (llmxx-server /demo/latest) ----
        driver.get(stack.url("llmxx-server", "/demo/latest"))
        wait(driver).until(EC.visibility_of_element_located((By.ID, "rm-signin-dialog")))
        shoot(driver, out, "01-doctor-signin")
        sign_in(driver, "llmxx-server", key="not-the-right-key")
        wait(driver).until(lambda d: d.find_element(By.ID, "rm-signin-error").text.strip())
        shoot(driver, out, "01-doctor-signin-error")
        sign_in(driver, "llmxx-server")
        time.sleep(1.0)
        shoot(driver, out, "01-doctor-empty")
        stack.seed_intake(H.synthetic_intake("shot-af-bleeding", **H.AF_BLEEDING_CASE))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "orange")
        shoot(driver, out, "01-doctor-orange")
        shoot(driver, out, "01-doctor-orange-full", full=True)
        driver.find_element(By.CSS_SELECTOR, "#claims [data-cite]").click()
        wait(driver).until(EC.visibility_of_element_located((By.ID, "rm-cite-dialog")))
        shoot(driver, out, "01-doctor-citation")
        driver.find_element(By.ID, "rm-cite-close").click()
        # C1: bleeding written as an abbreviation after "s/p" is still orange (shown, then the original case again).
        stack.seed_intake(H.synthetic_intake("shot-c1-ich", **dict(H.AF_BLEEDING_CASE, s="Not on aspirin now major bleeding last week")))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "orange")
        shoot(driver, out, "01-doctor-orange-bleeding-words")
        # Fix 9（OD-19、r3e M-2）：AF 例行寫法 HAS-BLED 只到黃燈並寫出原因；r3e H-1：melanotic stools 是橘燈。
        stack.seed_intake(H.synthetic_intake("shot-od19-hasbled", **dict(H.AF_BLEEDING_CASE, s="Palpitations. HAS-BLED score 1, CHA2DS2-VASc 3.")))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "yellow")
        shoot(driver, out, "01-doctor-yellow-bleeding-word")
        stack.seed_intake(H.synthetic_intake("shot-r3e-melanotic", **dict(H.AF_BLEEDING_CASE, s="Melanotic stools since yesterday.")))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "orange")
        shoot(driver, out, "01-doctor-orange-melanotic")
        # Fix 10（r3f H-1、H-2；SAI r6 H-1）：痰中有血液 → 橘燈；「胸痛：無/血絲痰」→ 黃燈；否認清單後的真事件 → 橘燈。
        for shot_id, history, light in (("01-doctor-orange-sputum-blood-zh", "心悸。痰中有血液。", "orange"),
                                        ("01-doctor-yellow-field-list-zh", "胸痛：無/血絲痰", "yellow"),
                                        ("01-doctor-orange-after-denial-list",
                                         "No hematemesis or melena, active bleeding from the stoma", "orange")):
            stack.seed_intake(H.synthetic_intake("shot-" + shot_id, **dict(H.AF_BLEEDING_CASE, s=history)))
            driver.find_element(By.ID, "refreshBtn").click()
            doctor_ready(driver, light)
            shoot(driver, out, shot_id)
        # H1: another workstation's key sees none of these cases.
        switch_doctor_key(driver, stack, H.WARD_KEYS["e2e-ward-b"])
        wait(driver).until(lambda d: "這個登入身分還沒有病例" in d.find_element(By.ID, "pageStateText").text)
        shoot(driver, out, "01-doctor-other-workstation")
        switch_doctor_key(driver, stack, H.KEYS[H.SERVICE_KEY["llmxx-server"]])
        stack.seed_intake(H.synthetic_intake("shot-af-bleeding-2", **H.AF_BLEEDING_CASE))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "orange")

        # ---- 02 doctor accepts or overrides with a reason ----
        driver.find_element(By.ID, "fbOverride").click()
        driver.find_element(By.ID, "fbSubmit").click()
        wait(driver).until(lambda d: d.find_element(By.ID, "reasonError").text.strip())
        shoot(driver, out, "02-feedback-override-error", element_id="feedbackForm")
        driver.find_element(By.CSS_SELECTOR, "input[name='override_reason'][value='patient_differs']").click()
        driver.find_element(By.ID, "fbSubmit").click()
        wait(driver).until(lambda d: "已記錄" in d.find_element(By.ID, "feedbackStatus").text)
        shoot(driver, out, "02-feedback-override-saved", element_id="feedbackForm")
        stack.seed_intake(H.synthetic_intake("shot-ar", **H.AR_CASE))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "green")
        shoot(driver, out, "01-doctor-green")
        driver.find_element(By.ID, "fbAccept").click()
        wait(driver).until(lambda d: "已記錄" in d.find_element(By.ID, "feedbackStatus").text)
        shoot(driver, out, "02-feedback-accept-saved", element_id="feedbackForm")

        # ---- 03 incomplete record / evidence service down ----
        stack.seed_intake(H.synthetic_intake("shot-no-icd", **dict(H.AR_CASE, icd="")))
        driver.find_element(By.ID, "refreshBtn").click()
        time.sleep(1.5)
        doctor_ready(driver)
        shoot(driver, out, "03-doctor-missing-icd", full=True)
        stack.stop_service("ebm-rag")
        stack.seed_intake(H.synthetic_intake("shot-rag-down", **H.AR_CASE))
        driver.find_element(By.ID, "refreshBtn").click()
        doctor_ready(driver, "gray")
        shoot(driver, out, "03-doctor-service-down")

        # ---- 04 Medpilot question (llmebm) ----
        open_signed_in(driver, stack, "llmebm", "/")
        driver.find_element(By.ID, "medpilot-fab").click()
        time.sleep(0.5)
        shoot(driver, out, "04-medpilot-open")
        before = medpilot_send(driver, "allergic rhinitis maintenance therapy")
        wait(driver).until(lambda d: d.find_elements(By.ID, "rm-signin-dialog")
                           or len(d.find_elements(By.CSS_SELECTOR, MEDPILOT_DONE)) > before)
        if driver.find_elements(By.ID, "rm-signin-dialog"):
            shoot(driver, out, "04-medpilot-signin")
            sign_in(driver, "llmebm")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-service-down")
        stack.start_service("ebm-rag")
        driver.find_element(By.CSS_SELECTOR, "#chat-history-float .chat-error button.chat-retry").click()
        medpilot_done(driver, before + 1)
        shoot(driver, out, "04-medpilot-answer")
        driver.find_elements(By.CSS_SELECTOR, "#chat-history-float .medpilot-evidence_answer [data-cite]")[0].click()
        wait(driver).until(EC.visibility_of_element_located((By.ID, "rm-cite-dialog")))
        shoot(driver, out, "04-medpilot-citation")
        driver.find_element(By.ID, "rm-cite-close").click()
        # Fix 9（OD-19）：問題提到 HAS-BLED（出血相關字、沒否定）→ 黃燈＋原因；melanotic stools → 橘燈。
        before = medpilot_send(driver, "AF patient with HAS-BLED score 2, can I start apixaban?")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-yellow-bleeding-word")
        before = medpilot_send(driver, "AF patient with melanotic stools since yesterday, can I start apixaban?")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-orange-melanotic")
        # Fix 10（r3f H-1、M-1）：痰中有血液 → 橘燈；大量瘀青 → 黃燈。
        before = medpilot_send(driver, "心房顫動病人痰中有血液，可以開 apixaban 嗎？")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-orange-sputum-blood-zh")
        before = medpilot_send(driver, "心房顫動病人手臂大量瘀青，可以開 apixaban 嗎？")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-yellow-bruise-zh")
        before = medpilot_send(driver, "slow-demo rare unknown syndrome treatment")
        wait(driver).until(lambda d: d.find_elements(By.ID, "medpilot-cancel"))
        time.sleep(3.0)
        shoot(driver, out, "04-medpilot-loading")
        medpilot_done(driver, before)
        shoot(driver, out, "04-medpilot-insufficient")
        box = driver.find_element(By.ID, "llm-chat-input-float")
        box.clear()
        driver.find_element(By.ID, "btn-send-chat-float").click()
        time.sleep(0.4)
        shoot(driver, out, "04-medpilot-empty-question")

        # ---- 05 browse a topic ----
        open_signed_in(driver, stack, "llmebm", "/")
        shoot(driver, out, "05-home-specialties")
        cardiology = wait(driver).until(lambda d: next(
            (b for b in d.find_elements(By.CSS_SELECTOR, "#specialties-grid-container button") if b.text == "Cardiology"),
            None))
        cardiology.click()
        wait(driver).until(lambda d: d.find_element(By.ID, "specialty-tree-container").text.strip() != "")
        time.sleep(0.5)
        shoot(driver, out, "05-home-tree")
        af = next(a for a in driver.find_elements(By.CSS_SELECTOR, "#specialty-tree-container a")
                  if a.text == "Atrial Fibrillation")
        af.click()
        wait(driver).until(lambda d: d.current_url.endswith("/topic/atrial-fibrillation"))
        time.sleep(2.0)
        shoot(driver, out, "05-topic-af")

        # ---- 06 admin uploads a guideline PDF (ebm-rag /) ----
        driver.get(stack.url("ebm-rag", "/"))
        wait(driver).until(EC.visibility_of_element_located((By.ID, "rm-signin-dialog")))
        shoot(driver, out, "06-upload-signin")
        sign_in(driver, "ebm-rag")
        open_signed_in(driver, stack, "ebm-rag", "/")
        shoot(driver, out, "06-upload-idle")
        driver.find_element(By.ID, "btn-execute").click()
        wait(driver).until(lambda d: d.find_element(By.ID, "file-error").text.strip())
        shoot(driver, out, "06-upload-no-file-error")

        # ---- 07 admin checks why a case got its light (ebm-rag /admin Query Tester) ----
        open_signed_in(driver, stack, "ebm-rag", "/admin")
        shoot(driver, out, "07-admin-literature")
        driver.find_element(By.ID, "nav-rag-tab").click()
        run = wait(driver).until(EC.visibility_of_element_located((By.ID, "btn-rag-query")))
        wait(driver).until(lambda d: run.is_enabled())
        shoot(driver, out, "07-admin-rag-operations")
        driver.find_element(By.ID, "query-dx-summary").send_keys("Atrial fibrillation, stroke prevention")
        driver.find_element(By.ID, "query-icd").send_keys("not an icd")
        run.click()
        wait(driver).until(lambda d: d.find_element(By.ID, "query-icd-error").text.strip())
        shoot(driver, out, "07-admin-query-field-error", element_id="query-dx-summary")
        icd = driver.find_element(By.ID, "query-icd")
        icd.clear()
        icd.send_keys("I48.91")
        driver.find_element(By.ID, "query-tx").send_keys("apixaban 5 mg bid")
        driver.find_element(By.ID, "query-hx").send_keys("active gastrointestinal bleeding")
        run.click()
        wait(driver, 30).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#rag-query-status [data-light]"))
        shoot(driver, out, "07-admin-query-result", element_id="rag-query-status")
        shoot(driver, out, "07-admin-query-result-full", full=True)
        driver.find_element(By.ID, "nav-system-tab").click()
        time.sleep(0.6)
        shoot(driver, out, "07-admin-system")

        # ---- 08 reviewer approves a topic section (llmebm /admin) ----
        open_signed_in(driver, stack, "llmebm", "/admin")
        time.sleep(1.0)
        shoot(driver, out, "08-review-admin")

        # ---- 09 operator sets up the LLM connections (ebm-rag /lava) ----
        open_signed_in(driver, stack, "ebm-rag", "/lava")
        shoot(driver, out, "09-llm-setup")
    finally:
        driver.quit()
        stack.stop()
    print(f"{len(SAVED)} screenshots in {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
