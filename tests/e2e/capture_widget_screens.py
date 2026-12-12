# 模組定位: 桌面浮窗（thin-capture DoctorAlertWidget）的 U3 截圖腳本（SAI 稽核 r1 H-3）。
# 主要責任: 用 Qt offscreen 平台開真的浮窗，依 UX_TASKS T9 的步驟各存一張 PNG：
#   綠燈、黃燈、橘燈（置頂）、橘燈展開詳情（鍵盤按「詳情與來源」）、不採用沒選原因、灰燈無法判讀、處理中、
#   流程錯誤、最大字級展開（仍在螢幕內）。
# 輸入契約: 合成病例；不連網、不呼叫模型。需要 PySide6 與中文字型（Noto CJK）。
# 用法: QT_QPA_PLATFORM=offscreen python tests/e2e/capture_widget_screens.py <輸出資料夾>
# 這裡拍不到的（要 Windows 實機）：浮窗貼在 HIS 視窗旁、工作列、DPI 縮放、真的螢幕擷取。
# ----------------------------------------------------------------------------------------------------
from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "llmxx-client/apps/thin-capture-client/src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from llmxx_client_thin_capture import doctor_alert_widget as widget  # noqa: E402

NETWORK = {"endpoint_url": "http://127.0.0.1:18480/api/intake", "api_key_env_var": "LLMXX_SERVER_API_KEY"}
SOURCE = {"chunk_id": "paper-af:chunk:1", "paper_id": "paper-af", "title": "Synthetic AF guideline 2026",
          "journal": "Synthetic Journal", "publication_year": "2026", "ocebm_level": "Level_1"}


def response(light, reasons=(), hx="-"):
    return {
        "status": "success", "session_id": "srv-shot",
        "clinical_parse": {"dx": "Atrial fibrillation", "icd_code": "I48.91", "tx": "Apixaban 5 mg bid", "hx": hx},
        "ebm": {"short_comment": "Apixaban is recommended for stroke prevention in AF.",
                "rag_comments": [{"topic": "Anticoagulation", "comment": "Apixaban for stroke prevention.",
                                  "sources": [SOURCE]}]},
        "final_gate": {"light_color": light, "evidence_backed": light == "green", "reason_codes": list(reasons),
                       "hard_fail_reasons": []},
    }


def main(out_dir: str) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])

    def fresh():
        return widget.DoctorAlertWidget({"network": NETWORK, "doctor_alert": {"language": "zh"}})

    def save(alert, name):
        app.processEvents()
        alert.widget.grab().save(str(out / f"{name}.png"))

    shots = [
        ("w-green", response("green"), None),
        ("w-yellow", response("yellow", ("evidence_not_cited_high_grade",)), None),
        ("w-orange", response("orange", ("patient_context_hard_contraindication",), "目前活動性腸胃道出血"), None),
        ("w-orange-details-keyboard", response("orange", ("patient_context_hard_contraindication",), "目前活動性腸胃道出血"),
         "details"),
        ("w-orange-override-no-reason", response("orange", ("patient_context_hard_contraindication",)), "override"),
        ("w-gray-cannot-assess", response("gray"), None),
    ]
    for name, resp, action in shots:
        alert = fresh()
        alert.show_event({"type": "response", "response": resp})
        if action == "details":
            alert.details_button.setFocus()
            alert.details_button.click()
        elif action == "override":
            alert.override_button.click()
            alert.send_override_button.click()
        save(alert, name)
        alert.widget.close()

    alert = fresh()
    alert.show_event({"type": "progress", "message": "正在整理病歷並比對 EBM。"})
    save(alert, "w-pending")
    alert.show_event({"type": "error", "message": "擷取失敗：找不到 HIS 視窗。"})
    save(alert, "w-error")
    alert.widget.close()

    alert = fresh()
    alert.show_event({"type": "response", "response": response("green")})
    alert.details_button.click()
    alert.zoom = alert._zoom_max
    alert._apply_zoom()
    save(alert, "w-green-max-zoom-expanded")
    screen = alert.widget.screen().availableGeometry()
    print(f"max zoom expanded size {alert.widget.width()}x{alert.widget.height()} within screen "
          f"{screen.width()}x{screen.height()}")
    alert.widget.close()
    print(f"saved {len(list(out.glob('w-*.png')))} screenshots to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "widget-screens")
