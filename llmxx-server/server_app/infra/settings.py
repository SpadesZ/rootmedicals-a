# 檔案路徑: rootmedicals-a/llmxx-server/server_app/infra/settings.py
# 產生時間: 2026-06-18 11:28 +08:00
# 版本: v0.3（2026-12-11, Round 2 M5-4：demo fixture / synthetic fallback 只在 ROOTMEDICALS_ENV=dev 生效）
# 模組定位:
#   llmxx-server 的集中設定檔。這裡把資料庫路徑、RAG/LAVA endpoint、timeout、安全開關與
#   Demo Fixture mode 收斂在同一個 dataclass。
# 主要責任:
#   1. 解析 rootmedicals-a 內部路徑。
#   2. 從環境變數讀取 runtime 開關。
#   3. 提供 ensure_runtime_dirs 給 server 啟動流程建立必要資料夾。
# 維護提醒:
#   - 這裡只定義設定，不執行 HTTP、OCR 或臨床判斷。
#   - timeout 建議保守調整；RAG timeout 會造成 yellow/review，不應用高 timeout 卡死醫師端。
#   - Demo Fixture 是明確展示模式，不應與 production live RAG 混用。
# 驗證方式:
#   - 啟動 /api/health 可看到 server online。
#   - 切換 RootMedicals-Control 的 Live RAG / Demo Fixture 後，env 設定應反映在 /demo/latest 結果。
# ----------------------------------------------------------------------------------------------------

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


PACKAGE_DIR = Path(__file__).resolve().parents[1]
SERVER_DIR = PACKAGE_DIR.parent
ROOTMEDICALS_A_DIR = SERVER_DIR.parent
DATA_DIR = SERVER_DIR / "data"
STATIC_DIR = SERVER_DIR / "static"
DEFAULT_DB_PATH = DATA_DIR / "llmxx_server.db"
DEFAULT_REDACTED_ARCHIVE_DIR = ROOTMEDICALS_A_DIR / "shared_data" / "llmxx_redacted_payload_archive"


def _bool_from_env(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    # 支援常見部署寫法，避免 Windows/PowerShell 與 Docker env 寫法不一致。
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _float_from_env(name: str, default: float) -> float:
    value = os.environ.get(name)
    if value is None:
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        # 環境變數填錯時採用預設值，避免 server 啟動失敗；實際 timeout 問題會在 health/log 中呈現。
        return default


AES_KEY_ENV_DEFAULT = "LLMXX_SERVER_AES256_KEY_B64"
PATIENT_HMAC_KEY_ENV_DEFAULT = "LLMXX_PATIENT_HMAC_KEY"
_ENV_VAR_NAME_PATTERN = re.compile(r"^[A-Z_][A-Z0-9_]{0,127}$")


def _env_var_name(indirection_env: str, default: str) -> str:
    """Return an env var NAME. Only a well-formed name is accepted, so a secret can never be mistaken for one."""
    candidate = str(os.environ.get(indirection_env, "") or "").strip()
    if candidate and _ENV_VAR_NAME_PATTERN.fullmatch(candidate):
        return candidate
    return default


ENVIRONMENT_ENV = "ROOTMEDICALS_ENV"
# 與 ebm-rag demo_verifier.DEMO_ENVIRONMENTS 相同：demo 路徑只在明確標示為 dev 的環境開放。
DEMO_ENVIRONMENTS = frozenset({"dev"})


def demo_paths_allowed(environ=None) -> bool:
    """Demo fixture / synthetic fallback / demo-verifier display only in ROOTMEDICALS_ENV=dev (read at call time)."""
    env = os.environ if environ is None else environ
    return str(env.get(ENVIRONMENT_ENV, "") or "").strip().lower() in DEMO_ENVIRONMENTS


@dataclass(frozen=True)
class Settings:
    # RAG 與 LAVA endpoint 預設都指向本機 ebm-rag stack；正式部署時用 env 覆蓋。
    service_name: str = "llmxx-server"
    app_version: str = "0.1.0"
    db_path: Path = DEFAULT_DB_PATH
    rag_check_url: str = os.environ.get("LLMXX_RAG_CHECK_URL", "http://127.0.0.1:33301/api/v1/rag/check")
    lava_task_base_url: str = os.environ.get("LLMXX_LAVA_TASK_BASE_URL", "http://127.0.0.1:33301/api/lava/tasks")
    request_timeout_seconds: float = _float_from_env("LLMXX_SERVER_TIMEOUT_SECONDS", 90.0)
    rag_timeout_seconds: float = _float_from_env("LLMXX_RAG_TIMEOUT_SECONDS", 75.0)
    rag_background_timeout_seconds: float = _float_from_env("LLMXX_RAG_BACKGROUND_TIMEOUT_SECONDS", 150.0)
    lava_timeout_seconds: float = _float_from_env("LLMXX_LAVA_TIMEOUT_SECONDS", 2.0)
    max_top_k: int = 50
    default_top_k: int = 10
    payload_archive_enabled: bool = _bool_from_env("LLMXX_PAYLOAD_ARCHIVE_ENABLED", False)
    redacted_archive_dir: Path = DEFAULT_REDACTED_ARCHIVE_DIR
    # 這兩個欄位存的是「環境變數名稱」，不是金鑰值（M0-3）。舊版誤寫成
    # os.environ.get("LLMXX_SERVER_AES256_KEY_B64", ...)，金鑰一設定就把「值」當名稱再查一次，
    # 結果永遠查不到 → AES 解密回 aes_key_unavailable、patient HMAC 一律 [REDACTED]。
    # 金鑰值仍放在 LLMXX_SERVER_AES256_KEY_B64 / LLMXX_PATIENT_HMAC_KEY（相容既有部署）；
    # 若要改用別的變數名，設定 *_ENV_VAR 指向它。實際讀取請用 aes_key_b64() / patient_hmac_key()。
    aes_key_env_var: str = _env_var_name("LLMXX_SERVER_AES256_KEY_ENV_VAR", AES_KEY_ENV_DEFAULT)
    patient_hmac_key_env_var: str = _env_var_name("LLMXX_PATIENT_HMAC_KEY_ENV_VAR", PATIENT_HMAC_KEY_ENV_DEFAULT)
    # llmxx-server 呼叫 ebm-rag（/api/v1/rag/check、/api/lava/tasks/*/invoke）時帶的 X-API-Key 來源。
    ebm_rag_api_key_env: str = "EBM_RAG_API_KEY"
    allow_localhost_http: bool = _bool_from_env("LLMXX_ALLOW_LOCALHOST_HTTP", True)
    # Demo Fixture 只用新的環境變數控制，避免舊命名混進交付文件與維運腳本。
    # Round 2 M5-4 / M5-1（審查 F11）：這兩個是「要求」；實際是否生效看下面的 property，
    # 只有 ROOTMEDICALS_ENV=dev 才會開。正式環境即使設了 true 也是關閉（fail closed）。
    demo_fixture_mode_requested: bool = _bool_from_env("LLMXX_DEMO_FIXTURE_MODE", False)
    rag_demo_synthetic_fallback_requested: bool = _bool_from_env("LLMXX_RAG_DEMO_SYNTHETIC_FALLBACK", False)
    rag_query_strategy_mode: str = os.environ.get("LLMXX_RAG_QUERY_STRATEGY_MODE", "llm_assisted")

    @property
    def demo_fixture_mode(self) -> bool:
        return self.demo_fixture_mode_requested and demo_paths_allowed()

    @property
    def rag_demo_synthetic_fallback(self) -> bool:
        return self.rag_demo_synthetic_fallback_requested and demo_paths_allowed()


settings = Settings()


def aes_key_b64(environ=None) -> str:
    """The AES-256 key VALUE (base64), read at call time from the configured env var name."""
    env = os.environ if environ is None else environ
    return str(env.get(settings.aes_key_env_var, "") or "").strip()


def patient_hmac_key(environ=None) -> str:
    """The patient UID HMAC key VALUE, read at call time from the configured env var name."""
    env = os.environ if environ is None else environ
    return str(env.get(settings.patient_hmac_key_env_var, "") or "").strip()


def ensure_runtime_dirs() -> None:
    # 啟動時只建立必要資料夾，不預先建立 archive，除非 payload archive 明確啟用。
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if settings.payload_archive_enabled:
        settings.redacted_archive_dir.mkdir(parents=True, exist_ok=True)

