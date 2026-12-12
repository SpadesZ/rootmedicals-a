# 檔案路徑: rootmedicals-a/llmxx-server/server_app/api/main.py
# 產生時間: 2026-06-18 09:30 +08:00
# 版本: v0.8（2026-12-12 Round 3 Fix-4，審查 r3a H1/L9：session 綁建立它的 client；最新結果、session、events、回饋
#       都只給同一個 client，其他 client 一律 404；回饋事件記錄 client_id）
# 前版: v0.7（2026-12-11 Round 3 Fix-3：CSP 等安全標頭；醫師回饋 POST /api/sessions/{id}/feedback）
# 前版: v0.6（2026-12-11 Round 3 Fix-3：LLM 補強時保留醫師原文 dx/tx/hx/labs/age/sex 給所有安全閘門，審查 NEW-1）
# 前版: v0.5（2026-12-11 Round 2 Fix-2：LLM 補強 tx 時保留 deterministic 處置原文給 ICD/處置硬閘門）
# 前版: v0.4（2026-12-11 Round 2 M5-8：稽核涵蓋拒絕/衝突/重送；稽核寫入失敗 fail closed；M5-10：公開 health 最小化）
# 模組定位:
#   FastAPI 對外入口。醫師端 thin client、replay script、demo viewer 都從這裡進出 llmxx-server。
# 主要責任:
#   1. 接收 /api/intake，辨識 screenshot payload、encrypted payload 或舊 formal payload。
#   2. 建立 session/event log，串接 server OCR、clinical mapper、LAVA、RAG、final gate。
#   3. 提供 /api/health、/api/demo/latest、session detail/events 給控制台與展示頁使用。
# 呼叫來源:
#   RootMedicals-Control 啟動 uvicorn；thin capture client POST 到 /api/intake。
# 輸入契約:
#   screenshot schema 由 llmxx-client-thin-capture 送出；formal schema 僅保留給 replay 與舊測試。
# 輸出契約:
#   所有回應都必須是最小化 JSON，不回傳 raw screenshot、raw OCR wrapper 或 API key。
# 安全邊界:
#   本層負責拒絕 diagnostics wrapper、非法 schema、解密失敗與未預期 payload shape。
#   LAVA/RAG 失敗不應讓 server 崩潰；要轉為可展示、可追查的黃燈或橘燈狀態。
# 維護提醒:
#   調整 intake 流程時，要同步檢查 state_db event log、doctor alert polling、/demo/latest viewer。
#   M4-4（2026-12-11）：每條 intake 出口（demo fixture、degraded、live、背景補完）都寫一筆
#   infra/query_audit 稽核；新增出口時記得補 _audit_intake。
#   Round 2 M5-8（審查 F9）：intake 驗證拒絕（rejected）、client_session_conflict（conflict）、
#   重送取快取（replay）也各寫一筆；稽核寫不進去且 audit_fail_closed()（正式環境預設）時，
#   回 503 audit_unavailable，不交出臨床結果。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import json
import logging
import time
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from ..core.adjudicator import adjudicate, deterministic_adjudication
from ..core.clinical_mapper import map_payload_to_clinical
from ..core.demo_fixtures import build_demo_ebm_fixture
from ..infra.errors import get_error
from ..integrations.lava_client import invoke_lava_task
from ..integrations.rag_client import build_rag_check_request, call_rag_check, request_for_storage
from ..core.response_builder import build_degraded_response, build_success_response
from ..contracts.schemas import ClinicalParse, EncryptedEnvelope, FormalClientPayload, ScreenshotClientPayload
from ..core.clinical_safety import clinician_source_fields
from ..infra.security import SafeIntakeError, decrypt_envelope, payload_hash, patient_uid_ref, reject_forbidden_payload_shape, safe_json_loads
from ..ocr.server_ocr import missing_ocr_dependencies, screenshot_payload_to_formal
from ..infra.audit_chain import audit_fail_closed
from ..infra.body_limit import BodyLimitRule, BodySizeLimitMiddleware
from ..infra.query_audit import append_intake_audit, build_intake_audit_record, start_llm_call_collection
from ..infra.service_auth import ApiKeyAuthMiddleware, PublicRoute, current_client_id
from ..infra.security_headers import SecurityHeadersMiddleware
from ..infra.settings import STATIC_DIR, ensure_runtime_dirs, settings
from ..infra.state_db import db, utc_now


app = FastAPI(title="RootMedicals llmxx-server", version=settings.app_version)
ensure_runtime_dirs()

# 安全邊界 (M0-1)：病患資料入口 /api/intake 與 session/event/demo JSON 全部需要
# X-API-Key == LLMXX_SERVER_API_KEY；預設拒絕，未設定金鑰時回 503（fail closed）。
# 只有健康檢查、根路徑轉址、不含資料的 viewer HTML 外殼與靜態資源公開。
LLMXX_SERVER_API_KEY_ENV = "LLMXX_SERVER_API_KEY"
LLMXX_PUBLIC_ROUTES = (
    PublicRoute("/api/health"),
    PublicRoute("/"),
    PublicRoute("/demo/latest"),
    PublicRoute("/static/", prefix=True),
)
# M5-10（審查 F12）：intake body 在串流時就限制大小（截圖 8 MiB base64 後約 11 MiB，上限 16 MiB）。
# auth 在外層（後加入者在外），先驗證再收 body。
INTAKE_MAX_BODY_BYTES = 16 * 1024 * 1024
app.add_middleware(BodySizeLimitMiddleware, rules=(
    BodyLimitRule("POST", "/api/intake", INTAKE_MAX_BODY_BYTES),
    BodyLimitRule("POST", "/api/sessions/", 16 * 1024, prefix=True),  # Round 3：醫師回饋只有幾個欄位
))
app.add_middleware(
    ApiKeyAuthMiddleware,
    key_env=LLMXX_SERVER_API_KEY_ENV,
    public_routes=LLMXX_PUBLIC_ROUTES,
    service_name="llmxx-server",
)
# Round 3 Fix-3（F7）：最外層加 CSP 等安全標頭，401/413 回應也有。
app.add_middleware(SecurityHeadersMiddleware)
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _error_response(error_code: str, session_id: str | None = None, message: str | None = None) -> JSONResponse:
    spec = get_error(error_code)
    return JSONResponse(
        status_code=spec.http_status,
        content={
            "ok": False,
            "status": spec.status,
            "error_code": error_code,
            "retryable": spec.retryable,
            "message": message or spec.message,
            "session_id": session_id,
        },
    )


def _parse_payload(raw_payload: dict[str, Any]) -> FormalClientPayload:
    # 這裡是支援「新 thin client」與「舊 formal payload replay」的相容入口。
    # 不要把 screenshot schema 往後傳；必須先轉成 FormalClientPayload，後面才有穩定契約。
    schema_version = str(raw_payload.get("schema_version") or "")
    if schema_version == "llmxx-client-screenshot.v0.1":
        try:
            screenshot_payload = ScreenshotClientPayload.model_validate(raw_payload)
            return screenshot_payload_to_formal(screenshot_payload)
        except ValidationError as exc:
            raise SafeIntakeError("invalid_payload") from exc
        except Exception as exc:
            raise SafeIntakeError("invalid_payload", str(exc)[:180]) from exc
    if schema_version == "llmxx-client-local-ocr.encrypted.v0.1":
        try:
            EncryptedEnvelope.model_validate(raw_payload)
        except ValidationError as exc:
            raise SafeIntakeError("aes_envelope_malformed") from exc
        decrypted = decrypt_envelope(raw_payload)
        reject_forbidden_payload_shape(decrypted)
        raw_payload = decrypted
        schema_version = str(raw_payload.get("schema_version") or "")
    else:
        reject_forbidden_payload_shape(raw_payload)
    if schema_version != "llmxx-client-local-ocr.v0.1":
        raise SafeIntakeError("unsupported_schema_version")
    try:
        return FormalClientPayload.model_validate(raw_payload)
    except ValidationError as exc:
        error_text = str(exc)
        if "extra_forbidden" in error_text:
            raise SafeIntakeError("diagnostics_wrapper_rejected") from exc
        raise SafeIntakeError("invalid_payload") from exc


async def _maybe_enrich_clinical_parse(payload: FormalClientPayload, clinical: ClinicalParse) -> ClinicalParse:
    # LAVA 的 clinical_soap_parse 是加分項，不是唯一解析來源。
    # 若 LAVA 未綁定、逾時或回傳格式不對，保留 deterministic parse，避免整個閉環中斷。
    lava_payload = {
        "soap": payload.soap.model_dump(),
        "vital_signs": payload.vital_signs.model_dump(),
        "clinical_parse": clinical.model_dump(),
    }
    result = await invoke_lava_task("clinical_soap_parse", lava_payload)
    if not result.ok:
        return clinical
    candidate = result.result
    if str(candidate.get("status") or "").lower() != "ok":
        return clinical
    merged = clinical.model_dump()
    # Round 2 Fix-2：模型改寫的 tx 不能取代 ICD/處置硬閘門看的原文（response_builder 兩者都檢查）。
    merged["tx_source_text"] = clinical.tx_source_text or clinical.tx
    # Round 3 Fix-3（審查 NEW-1）：dx/hx/labs/age/sex 也一樣。改寫前的醫師原文整份留下來，
    # ebm-rag 的禁忌／ICD／計算器閘門與本機硬閘門都以原文為準（也看改寫版，取聯集，只會更保守）。
    merged["source_fields"] = clinical.source_fields or clinician_source_fields(clinical)
    for key in ["dx", "tx", "hx"]:
        value = str(candidate.get(key) or "").strip()
        if value:
            merged[key] = value[:700]
    for key in ["parse_confidence", "missing_fields", "uncertainty_flags", "labs", "age", "sex"]:
        if key in candidate:
            merged[key] = candidate[key]
    merged["llm_status"] = "ok"
    enriched = ClinicalParse.model_validate(merged)
    # Fix 5（審查 r3b C-1）：完整原文不在 model_dump() 裡（private attribute），補強後要帶過去。
    enriched._gate_text = dict(getattr(clinical, "_gate_text", {}) or {})
    return enriched


def _audit_intake(
    *,
    path: str,
    session_id: str,
    correlation_id: str,
    patient_ref: str | None,
    response: dict[str, Any],
    rag_payload: Any,
    started: float,
) -> bool:
    """M4-4：每次 intake 一筆稽核；只記 HMAC 病患參照與系統 code，不記病歷文字。

    M5-8：回傳是否寫入成功。呼叫端在 audit_fail_closed() 時把失敗轉成 503 audit_unavailable。
    """
    try:
        return bool(append_intake_audit(build_intake_audit_record(
            path=path,
            session_id=session_id,
            correlation_id=correlation_id,
            patient_ref=patient_ref,
            response=response,
            rag_payload=rag_payload,
            latency_ms=(time.monotonic() - started) * 1000.0,
        )))
    except Exception as exc:  # noqa: BLE001 - handled by the caller's fail-closed policy
        logging.getLogger("rootmedicals.audit").error("llmxx intake audit failed (%s)", type(exc).__name__)
        return False


def _audited(written: bool, result, session_id: str | None = None):
    """Return the result, or 503 audit_unavailable when the audit write failed and policy is fail closed."""
    if not written and audit_fail_closed():
        return _error_response("audit_unavailable", session_id=session_id)
    return result


def _row_value(row, key: str):
    try:
        return row[key]
    except (KeyError, IndexError, TypeError):
        return None


def _audit_error_exit(path: str, error_code: str, started: float, session_id: str | None = None,
                      response: dict[str, Any] | None = None) -> JSONResponse:
    """Audit a rejection / conflict exit (no clinical content) and return the error response."""
    written = _audit_intake(path=path, session_id=session_id or "", correlation_id="", patient_ref=None,
                            response=response or {"status": get_error(error_code).status, "error_code": error_code},
                            rag_payload=None, started=started)
    return _audited(written, _error_response(error_code), session_id=session_id)


async def _complete_rag_background(
    *,
    session_id: str,
    client_session_id: str,
    correlation_id: str,
    clinical: ClinicalParse,
    patient_ref: str | None = None,
) -> None:
    started = time.monotonic()
    start_llm_call_collection()  # M5-8：背景補完自己的 LLM 呼叫另計一筆
    # 前景 RAG timeout 時先回醫師端黃燈，背景仍嘗試補完 session。
    # 這樣醫師端不會卡住，但 demo viewer 仍有機會稍後看到完整 event/result。
    db.add_event(session_id, "rag", "info", "background_started", "Background RAG completion started after foreground timeout.", None, None)
    rag_result, _ = await call_rag_check(clinical, timeout_seconds=settings.rag_background_timeout_seconds)
    if not rag_result.ok:
        db.add_event(
            session_id,
            "rag",
            "warning",
            "background_degraded",
            "Background RAG completion did not produce an evaluable result.",
            rag_result.error_code,
            {"retryable": get_error(rag_result.error_code or "rag_unavailable").retryable},
        )
        return

    db.add_event(session_id, "rag", "info", "background_completed", "Background RAG /check returned ebm_hits.", None, {"query_id": rag_result.payload.get("query_id")})
    adjudication = await adjudicate(clinical, rag_result.payload)
    response = build_success_response(
        session_id=session_id,
        client_session_id=client_session_id,
        correlation_id=correlation_id,
        clinical=clinical,
        ebm_hits=rag_result.payload,
        adjudication=adjudication,
    )
    db.update_session(
        session_id,
        status=response["status"],
        completed_at=utc_now(),
        error_code=response.get("error_code"),
        degraded_reason=None,
        rag_response_json=json.dumps(rag_result.payload, ensure_ascii=False, sort_keys=True),
        rag_query_id=response["ebm"].get("rag_query_id"),
        light_color=response["final_gate"].get("light_color"),
        final_score=float(adjudication.get("evidence_support_score") or 0),
        response_json=json.dumps(response, ensure_ascii=False, sort_keys=True),
    )
    db.add_event(session_id, "final_gate", "info", "background_completed", "Background final deterministic gate evaluated.", None, {"evidence_backed": response["final_gate"].get("evidence_backed")})
    if not _audit_intake(path="background", session_id=session_id, correlation_id=correlation_id,
                         patient_ref=patient_ref, response=response, rag_payload=rag_result.payload, started=started):
        db.add_event(session_id, "audit", "error", "audit_write_failed",
                     "Background result could not be audited.", "audit_unavailable", None)


@app.exception_handler(Exception)
async def safe_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"ok": False, "status": "failed", "error_code": "internal_error", "retryable": True, "message": "Internal server error."},
    )


@app.get("/api/health")
async def health():
    # M5-10（審查 F12）：公開端點只回 ok/status；版本、OCR 相依、demo/synthetic 旗標等細節在需金鑰的
    # /api/health/details。
    missing_ocr = missing_ocr_dependencies()
    return {"ok": not missing_ocr, "status": "ok" if not missing_ocr else "not_ready"}


@app.get("/api/health/details")
async def health_details():
    missing_ocr = missing_ocr_dependencies()
    return {
        "ok": not missing_ocr,
        "status": "ok" if not missing_ocr else "not_ready",
        "service": settings.service_name,
        "version": settings.app_version,
        "checks": {
            "db": "ok",
            "ocr": "ready" if not missing_ocr else f"missing: {', '.join(missing_ocr)}",
            "rag": "configured" if settings.rag_check_url else "missing",
            "lava": "configured" if settings.lava_task_base_url else "missing",
            "demo_fixture": "enabled" if settings.demo_fixture_mode else "disabled",
            "rag_synthetic_fallback": "enabled" if settings.rag_demo_synthetic_fallback else "disabled",
            "rag_query_strategy_mode": settings.rag_query_strategy_mode,
        },
    }


@app.get("/", include_in_schema=False)
async def root_viewer_redirect():
    # 程式筆記：8017 的根路徑是給人直接打開看的入口，不承擔 API 合約；
    # 因此只轉到醫工 demo viewer，避免瀏覽器顯示 FastAPI 404 造成誤判。
    return RedirectResponse(url="/demo/latest", status_code=307)


@app.post("/api/intake")
async def intake(request: Request, background_tasks: BackgroundTasks):
    started = time.monotonic()
    start_llm_call_collection()
    try:
        raw_payload = safe_json_loads(await request.body())
        if (
            str(raw_payload.get("demo_mode") or "").strip().lower() in {"demo_fixture", "deterministic_demo"}
            and not settings.demo_fixture_mode
        ):
            # ponytail: Reject an explicit Demo request instead of silently sending it through live RAG as a misleading yellow light.
            return _audit_error_exit("rejected", "demo_fixture_disabled", started)
        payload = _parse_payload(raw_payload)
    except SafeIntakeError as exc:
        written = _audit_intake(path="rejected", session_id="", correlation_id="", patient_ref=None,
                                response={"status": "failed", "error_code": exc.error_code}, rag_payload=None,
                                started=started)
        return _audited(written, _error_response(exc.error_code, message=exc.message))

    normalized = payload.model_dump()
    hash_value = payload_hash(normalized)
    client_session_id = payload.session_id.strip()
    caller = current_client_id()
    existing_rows = db.find_by_client_session(client_session_id, caller)
    for row in existing_rows:
        if row["payload_hash"] != hash_value:
            return _audit_error_exit("conflict", "client_session_conflict", started, session_id=_row_value(row, "id"))
        if row["response_json"]:
            try:
                cached = json.loads(row["response_json"])
            except Exception:
                cached = None
            if isinstance(cached, dict) and cached:
                error_code = cached.get("error_code")
                status_code = get_error(error_code).http_status if error_code else 200
                # M5-8：重送取快取也是一次交出臨床結果，要有稽核。
                written = _audit_intake(path="replay", session_id=_row_value(row, "id") or "",
                                        correlation_id=_row_value(row, "correlation_id") or "",
                                        patient_ref=_row_value(row, "patient_uid_ref"), response=cached, rag_payload=None,
                                        started=started)
                return _audited(written, JSONResponse(status_code=status_code, content=cached),
                                session_id=_row_value(row, "id"))

    patient_ref = patient_uid_ref(payload.patient_uid)
    session = db.create_session(
        client_session_id=client_session_id,
        payload_hash_value=hash_value,
        schema_version=payload.schema_version,
        source=payload.source,
        input_origin=payload.input_origin,
        zero_disk_image_io=payload.zero_disk_image_io,
        patient_uid_ref_value=patient_ref,
        owner_client_id=caller,
    )
    session_id = session["id"]
    correlation_id = session["correlation_id"]

    clinical = map_payload_to_clinical(payload)
    clinical = await _maybe_enrich_clinical_parse(payload, clinical)
    db.add_event(session_id, "clinical_parse", "info", "parsed", "Clinical SOAP mapped to Dx/Tx/Hx.", None, {"missing_field_count": len(clinical.missing_fields)})
    db.update_session(
        session_id,
        status="parsed",
        dx=clinical.dx,
        tx=clinical.tx,
        hx=clinical.hx,
        parse_confidence=clinical.parse_confidence,
    )

    demo_ebm_hits = build_demo_ebm_fixture(payload, clinical, enabled=settings.demo_fixture_mode)
    if demo_ebm_hits:
        db.add_event(
            session_id,
            "rag",
            "info",
            "demo_fixture",
            "已命中 Demo Fixture；本次跳過 live RAG 呼叫，改用可重現展示證據。",
            None,
            {"fixture_id": demo_ebm_hits.get("demo_fixture_id")},
        )
        adjudication = deterministic_adjudication(clinical, demo_ebm_hits)
        adjudication["status"] = "demo_fixture"
        response = build_success_response(
            session_id=session_id,
            client_session_id=client_session_id,
            correlation_id=correlation_id,
            clinical=clinical,
            ebm_hits=demo_ebm_hits,
            adjudication=adjudication,
        )
        db.update_session(
            session_id,
            status=response["status"],
            completed_at=utc_now(),
            rag_response_json=json.dumps(demo_ebm_hits, ensure_ascii=False, sort_keys=True),
            rag_query_id=response["ebm"].get("rag_query_id"),
            light_color=response["final_gate"].get("light_color"),
            final_score=float(adjudication.get("evidence_support_score") or 0),
            response_json=json.dumps(response, ensure_ascii=False, sort_keys=True),
        )
        db.add_event(
            session_id,
            "final_gate",
            "info",
            "completed",
            "Deterministic demo final gate evaluated.",
            None,
            {"evidence_backed": response["final_gate"].get("evidence_backed")},
        )
        written = _audit_intake(path="demo_fixture", session_id=session_id, correlation_id=correlation_id,
                                patient_ref=patient_ref, response=response, rag_payload=demo_ebm_hits, started=started)
        return _audited(written, response, session_id=session_id)

    rag_request = build_rag_check_request(clinical)
    db.update_session(session_id, status="rag_pending",
                      rag_request_json=json.dumps(request_for_storage(rag_request), ensure_ascii=False, sort_keys=True))
    db.add_event(session_id, "rag", "info", "pending", "RAG /check request prepared.", None, {"top_k": rag_request.get("top_k")})
    rag_result, rag_request = await call_rag_check(clinical)
    db.update_session(session_id, status="rag_pending",
                      rag_request_json=json.dumps(request_for_storage(rag_request), ensure_ascii=False, sort_keys=True))
    if not rag_result.ok:
        response = build_degraded_response(
            session_id=session_id,
            client_session_id=client_session_id,
            correlation_id=correlation_id,
            clinical=clinical,
            error_code=rag_result.error_code or "rag_unavailable",
            rag_payload=rag_result.payload,
        )
        db.update_session(
            session_id,
            status=response["status"],
            completed_at=utc_now(),
            error_code=response.get("error_code"),
            degraded_reason=response["final_gate"]["reason"],
            rag_response_json=json.dumps(rag_result.payload, ensure_ascii=False, sort_keys=True),
            light_color=response["final_gate"]["light_color"],
            response_json=json.dumps(response, ensure_ascii=False, sort_keys=True),
        )
        db.add_event(session_id, "rag", "warning", "degraded", response["final_gate"]["reason"], response.get("error_code"), {"retryable": response.get("retryable", False)})
        if rag_result.error_code == "rag_timeout":
            background_tasks.add_task(
                _complete_rag_background,
                session_id=session_id,
                client_session_id=client_session_id,
                correlation_id=correlation_id,
                clinical=clinical,
                patient_ref=patient_ref,
            )
            db.add_event(session_id, "rag", "info", "background_scheduled", "Background RAG completion scheduled.", None, {"timeout_seconds": settings.rag_background_timeout_seconds})
        written = _audit_intake(path="degraded", session_id=session_id, correlation_id=correlation_id,
                                patient_ref=patient_ref, response=response, rag_payload=rag_result.payload,
                                started=started)
        return _audited(written, JSONResponse(status_code=get_error(rag_result.error_code or "rag_unavailable").http_status,
                                              content=response), session_id=session_id)

    db.add_event(session_id, "rag", "info", "completed", "RAG /check returned ebm_hits.", None, {"query_id": rag_result.payload.get("query_id")})
    adjudication = await adjudicate(clinical, rag_result.payload)
    response = build_success_response(
        session_id=session_id,
        client_session_id=client_session_id,
        correlation_id=correlation_id,
        clinical=clinical,
        ebm_hits=rag_result.payload,
        adjudication=adjudication,
    )
    db.update_session(
        session_id,
        status=response["status"],
        completed_at=utc_now(),
        rag_response_json=json.dumps(rag_result.payload, ensure_ascii=False, sort_keys=True),
        rag_query_id=response["ebm"].get("rag_query_id"),
        light_color=response["final_gate"].get("light_color"),
        final_score=float(adjudication.get("evidence_support_score") or 0),
        response_json=json.dumps(response, ensure_ascii=False, sort_keys=True),
    )
    db.add_event(session_id, "final_gate", "info", "completed", "Final deterministic gate evaluated.", None, {"evidence_backed": response["final_gate"].get("evidence_backed")})
    written = _audit_intake(path="live", session_id=session_id, correlation_id=correlation_id,
                            patient_ref=patient_ref, response=response, rag_payload=rag_result.payload, started=started)
    return _audited(written, response, session_id=session_id)


# Round 3 Fix-4（審查 r3a H1）：下面所有讀取都只回傳呼叫者自己的 client 建立的 session。
# 別的 client 的 session 一律回 404（不回 403，免得透露 id 存在）。
@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    row = db.get_owned_session(session_id, current_client_id())
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    response = {}
    if row.get("response_json"):
        try:
            response = json.loads(row["response_json"])
        except Exception:
            response = {}
    return {"ok": True, "session": row, "response": response}


@app.get("/api/client-sessions/{client_session_id}")
async def get_client_session(client_session_id: str):
    row = db.latest_by_client_session(client_session_id, current_client_id())
    if not row:
        raise HTTPException(status_code=404, detail="Client session not found")
    response = {}
    if row.get("response_json"):
        try:
            response = json.loads(row["response_json"])
        except Exception:
            response = {}
    return {"ok": True, "session": row, "response": response}


@app.get("/api/sessions/{session_id}/events")
async def get_events(session_id: str):
    row = db.get_owned_session(session_id, current_client_id())
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"ok": True, "session_id": session_id, "events": db.list_events(session_id)}


# Round 3 Fix-3（審查 benchmark P0 #8，CDS Hooks feedback）：醫師對燈號的「採用／不採用＋原因」。
# 只存原因代碼、燈號與最多 500 字的說明，不回傳臨床內容；不採用一定要有原因代碼，選「其他」一定要寫說明。
FEEDBACK_OUTCOMES = frozenset({"accepted", "overridden"})
OVERRIDE_REASONS = frozenset({"patient_differs", "already_handled", "evidence_not_applicable", "system_error", "other"})
FEEDBACK_TEXT_MAX = 500


@app.post("/api/sessions/{session_id}/feedback")
async def post_feedback(session_id: str, request: Request):
    row = db.get_owned_session(session_id, current_client_id())
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    try:
        body = safe_json_loads(await request.body())
    except SafeIntakeError:
        body = None
    if not isinstance(body, dict):
        return JSONResponse(status_code=422, content={"ok": False, "errors": {"outcome": "請選擇採用或不採用。"}})
    outcome = str(body.get("outcome") or "").strip()
    reason = str(body.get("override_reason") or "").strip()
    text = str(body.get("comment") or "").strip()
    errors = {}
    if outcome not in FEEDBACK_OUTCOMES:
        errors["outcome"] = "請選擇採用或不採用。"
    if outcome == "overridden" and reason not in OVERRIDE_REASONS:
        errors["override_reason"] = "不採用時請選一個原因。"
    if outcome == "overridden" and reason == "other" and not text:
        errors["comment"] = "選「其他」時請寫一句說明。"
    if len(text) > FEEDBACK_TEXT_MAX:
        errors["comment"] = f"說明最多 {FEEDBACK_TEXT_MAX} 字。"
    if errors:
        return JSONResponse(status_code=422, content={"ok": False, "errors": errors})
    # L9：記錄是哪個 client（具名金鑰）給的回饋，稽核時可以追到工作站。
    metadata = {"outcome": outcome, "light_color": row.get("light_color") or "", "comment": text,
                "client_id": current_client_id() or ""}
    if outcome == "overridden":
        metadata["override_reason"] = reason
    db.add_event(session_id, "clinician_feedback", "info", outcome, "Clinician feedback recorded.", None, metadata)
    return {"ok": True, "session_id": session_id, "outcome": outcome}


@app.get("/api/demo/latest")
async def latest_demo_json():
    row = db.latest_session(current_client_id())
    if not row:
        return {"ok": False, "status": "empty", "message": "No sessions yet."}
    response = {}
    if row.get("response_json"):
        try:
            response = json.loads(row["response_json"])
        except Exception:
            response = {}
    return {"ok": True, "session": row, "response": response, "events": db.list_events(row["id"])}


@app.get("/demo/latest", response_class=HTMLResponse)
async def latest_demo_viewer():
    # 程式筆記：Python package 位於 server_app/，但 static/ 保留在
    # llmxx-server 專案根目錄；統一使用 settings.STATIC_DIR，避免 package
    # 化後 viewer 找錯位置。
    html_path = STATIC_DIR / "demo_latest.html"
    if not html_path.exists():
        return HTMLResponse("<!doctype html><title>RootMedicals Demo</title><p>Demo viewer missing.</p>", status_code=500)
    return HTMLResponse(html_path.read_text(encoding="utf-8"))

