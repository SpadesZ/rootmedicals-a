"""Capture UX screenshots of every main screen and state at 1280x800 and 390x844 (Round 3 U3).

模組定位: 截圖腳本（不是測試）。用 harness 啟動真的服務（假 LLM / 合成資料），用 Selenium 走主要任務並截圖。
用法: xvfb-run -a python tests/e2e/capture_screens.py <out_dir> [before|after]
     檔名格式 <nn>-<task>-<state>-<width>.png。截圖不 commit 進 repo。
維護提醒: 畫面 id 改了要同步這裡；after 版本用頁面上的登入表單，before 版本（舊 UI 用 window.prompt）改用頁內 fetch 換 session。
版本: v0.1（2026-12-11 Round 3 Fix-3 建立）
"""

from __future__ import annotations

import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import harness as H  # noqa: E402

WIDTHS = ((1280, 800), (390, 844))


def shoot(driver, out: pathlib.Path, name: str, full: bool = False) -> None:
    for width, height in WIDTHS:
        H.set_viewport(driver, width, height)
        time.sleep(0.4)
        path = out / f"{name}-{width}.png"
        if full:
            body = driver.execute_script("return Math.min(document.documentElement.scrollHeight, 3000)")
            H.set_viewport(driver, width, max(height, int(body)))
            time.sleep(0.3)
        driver.save_screenshot(str(path))
        print("saved", path.name)
    H.set_viewport(driver, *WIDTHS[0])


def legacy_sign_in(driver, stack, service: str) -> None:
    key = H.KEYS[H.SERVICE_KEY[service]]
    driver.execute_async_script(
        "var done = arguments[1]; fetch('/auth/session', {method: 'POST', headers: {'X-API-Key': arguments[0]},"
        " credentials: 'same-origin'}).then(function (r) { done(r.status); }, function () { done(0); });", key)


def sign_in(driver, stack, service: str, phase: str) -> None:
    if phase == "before":
        legacy_sign_in(driver, stack, service)
        return
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import WebDriverWait

    field = WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.ID, "rm-signin-key")))
    field.send_keys(H.KEYS[H.SERVICE_KEY[service]])
    driver.find_element(By.ID, "rm-signin-submit").click()
    WebDriverWait(driver, 10).until(EC.invisibility_of_element_located((By.ID, "rm-signin-dialog")))


def dismiss_alerts(driver) -> None:
    try:
        driver.switch_to.alert.dismiss()
    except Exception:  # noqa: BLE001 - no native dialog open
        pass


def main(out_dir: str, phase: str = "after") -> None:
    from selenium.webdriver.common.by import By

    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stack = H.Stack(pathlib.Path(tempfile.mkdtemp(prefix="rm-e2e-"))).start()
    driver = H.make_driver(*WIDTHS[0])
    try:
        # 01 doctor review page (llmxx-server): sign-in, empty, orange, green.
        driver.get(stack.url("llmxx-server", "/demo/latest"))
        time.sleep(1.0)
        dismiss_alerts(driver)
        if phase == "after":
            shoot(driver, out, "01-doctor-signin")
        sign_in(driver, stack, "llmxx-server", phase)
        driver.get(stack.url("llmxx-server", "/demo/latest"))
        time.sleep(1.0)
        shoot(driver, out, "01-doctor-empty")
        stack.seed_intake(H.synthetic_intake("e2e-shot-af", **H.AF_BLEEDING_CASE))
        driver.refresh()
        time.sleep(1.2)
        shoot(driver, out, "01-doctor-orange", full=True)
        if phase == "after":
            try:
                driver.find_element(By.CSS_SELECTOR, "[data-cite]").click()
                time.sleep(0.5)
                shoot(driver, out, "01-doctor-citation")
                driver.find_element(By.ID, "rm-cite-close").click()
                driver.find_element(By.ID, "fbOverride").click()
                time.sleep(0.4)
                shoot(driver, out, "01-doctor-override")
            except Exception as exc:  # noqa: BLE001 - screenshot script keeps going
                print("doctor interactions skipped:", exc)
        stack.seed_intake(H.synthetic_intake("e2e-shot-ar", **H.AR_CASE))
        driver.refresh()
        time.sleep(1.2)
        shoot(driver, out, "01-doctor-green", full=True)

        # 02 Medpilot (llmebm home): open, answer, insufficient.
        driver.get(stack.url("llmebm", "/"))
        time.sleep(1.2)
        shoot(driver, out, "04-home-specialties")
        driver.find_element(By.ID, "medpilot-fab").click()
        time.sleep(0.5)
        shoot(driver, out, "02-medpilot-open")
        box = driver.find_element(By.ID, "llm-chat-input-float")
        box.send_keys("allergic rhinitis maintenance therapy")
        driver.find_element(By.ID, "btn-send-chat-float").click()
        time.sleep(1.0)
        dismiss_alerts(driver)
        if phase == "before":
            legacy_sign_in(driver, stack, "llmebm")
        else:
            shoot(driver, out, "02-medpilot-signin")
            sign_in(driver, stack, "llmebm", phase)
        time.sleep(2.5)
        if phase == "before":
            box = driver.find_element(By.ID, "llm-chat-input-float")
            box.send_keys("allergic rhinitis maintenance therapy")
            driver.find_element(By.ID, "btn-send-chat-float").click()
            time.sleep(3)
        shoot(driver, out, "02-medpilot-answer")
        if phase == "after":
            try:
                driver.find_element(By.CSS_SELECTOR, "#chat-history-float [data-cite]").click()
                time.sleep(0.5)
                shoot(driver, out, "02-medpilot-citation")
                driver.find_element(By.ID, "rm-cite-close").click()
            except Exception as exc:  # noqa: BLE001
                print("medpilot citation skipped:", exc)
        box = driver.find_element(By.ID, "llm-chat-input-float")
        box.clear()
        box.send_keys("rare unknown syndrome treatment")
        driver.find_element(By.ID, "btn-send-chat-float").click()
        time.sleep(3)
        shoot(driver, out, "02-medpilot-insufficient")

        # 04 specialty tree and 03 topic page.
        driver.get(stack.url("llmebm", "/"))
        time.sleep(1.2)
        try:
            driver.find_element(By.CSS_SELECTOR, "#specialties-grid-container a, #specialties-grid-container button").click()
            time.sleep(1.0)
            shoot(driver, out, "04-home-tree")
        except Exception as exc:  # noqa: BLE001
            print("tree skipped:", exc)
        driver.get(stack.url("llmebm", "/topic/atrial-fibrillation"))
        time.sleep(2.0)
        shoot(driver, out, "03-topic-af")
        driver.get(stack.url("llmebm", "/admin"))
        time.sleep(1.5)
        dismiss_alerts(driver)
        shoot(driver, out, "07-review-admin")

        # 05/06 ebm-rag upload and admin, 08 LLM setup.
        driver.get(stack.url("ebm-rag", "/"))
        time.sleep(1.2)
        dismiss_alerts(driver)
        if phase == "after":
            shoot(driver, out, "05-upload-signin")
        sign_in(driver, stack, "ebm-rag", phase)
        driver.get(stack.url("ebm-rag", "/"))
        time.sleep(1.2)
        shoot(driver, out, "05-upload-idle")
        driver.get(stack.url("ebm-rag", "/admin"))
        time.sleep(1.5)
        dismiss_alerts(driver)
        shoot(driver, out, "06-admin-literature")
        try:
            driver.find_element(By.CSS_SELECTOR, "#nav-rag-tab").click()
            time.sleep(0.6)
            shoot(driver, out, "06-admin-querytester")
        except Exception as exc:  # noqa: BLE001
            print("query tester nav skipped:", exc)
        driver.get(stack.url("ebm-rag", "/lava"))
        time.sleep(1.2)
        dismiss_alerts(driver)
        shoot(driver, out, "08-llm-setup")
    finally:
        driver.quit()
        stack.stop()


if __name__ == "__main__":
    main(*sys.argv[1:])
