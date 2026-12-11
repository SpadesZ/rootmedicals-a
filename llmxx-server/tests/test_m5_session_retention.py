# 檔案路徑: rootmedicals/llmxx-server/tests/test_m5_session_retention.py
# 產生時間: 2026-12-11 +08:00
# 版本: v0.1
# 模組定位: M5-9（審查 F10）回歸測試：llmxx session DB 的 dx/tx/hx 有保存期限並自動清除。
# 主要責任:
#   1. 超過保存期限的 clinical_sessions 與 clinical_events 在下一次 intake（create_session）時被刪除。
#   2. 刪除後資料庫檔案（含 -wal）不再含有該 session 的病歷文字。
#   3. 保存期限可設定且有上下限。
# 維護提醒: 只用合成文字。
# ----------------------------------------------------------------------------------------------------

import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from server_app.infra.state_db import StateDB  # noqa: E402

OLD_DX = "Synthetic-Old-Patient-Omega septic shock (synthetic)"
NEW_DX = "Synthetic-New-Patient-Kappa community acquired pneumonia"


def _new_session(db: StateDB, client_id: str, dx: str) -> str:
    row = db.create_session(
        client_session_id=client_id,
        payload_hash_value="h-" + client_id,
        schema_version="v1",
        source="test",
        input_origin="test",
        zero_disk_image_io=True,
        patient_uid_ref_value=None,
    )
    db.update_session(row["id"], dx=dx, tx="synthetic tx", hx="synthetic hx " + dx, response_json='{"dx": "%s"}' % dx)
    return row["id"]


class SessionRetentionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"LLMXX_SESSION_RETENTION_HOURS": ""})
        self.env.start()
        self.db = StateDB(Path(self.tmp.name) / "llmxx.db")

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def _age_session(self, session_id: str, iso: str) -> None:
        conn = sqlite3.connect(str(self.db.db_path))
        conn.execute("UPDATE clinical_sessions SET created_at=? WHERE id=?", (iso, session_id))
        conn.commit()
        conn.close()

    def _file_bytes(self) -> bytes:
        data = b""
        for name in os.listdir(self.tmp.name):
            data += (Path(self.tmp.name) / name).read_bytes()
        return data

    def test_expired_sessions_and_events_are_deleted_on_next_intake(self):
        old_id = _new_session(self.db, "old-client", OLD_DX)
        self._age_session(old_id, "2026-01-01T00:00:00+00:00")
        new_id = _new_session(self.db, "new-client", NEW_DX)
        self.assertIsNone(self.db.get_session(old_id), "a session older than the 72 h default retention must be deleted")
        self.assertEqual(self.db.list_events(old_id), [])
        self.assertIsNotNone(self.db.get_session(new_id))
        self.assertNotIn(OLD_DX.encode("utf-8"), self._file_bytes(), "purged chart text must not remain in the DB files")
        self.assertIn(NEW_DX.encode("utf-8"), self._file_bytes())

    def test_recent_sessions_are_kept(self):
        recent = _new_session(self.db, "recent", NEW_DX)
        _new_session(self.db, "another", NEW_DX)
        self.assertIsNotNone(self.db.get_session(recent))

    def test_expired_sessions_are_deleted_at_startup(self):
        old_id = _new_session(self.db, "old-client", OLD_DX)
        self._age_session(old_id, "2026-01-01T00:00:00+00:00")
        reopened = StateDB(self.db.db_path)
        self.assertIsNone(reopened.get_session(old_id))

    def test_retention_hours_configurable_and_bounded(self):
        from server_app.infra.state_db import retention_hours

        self.assertEqual(retention_hours({}), 72)
        self.assertEqual(retention_hours({"LLMXX_SESSION_RETENTION_HOURS": "6"}), 6)
        self.assertEqual(retention_hours({"LLMXX_SESSION_RETENTION_HOURS": "0"}), 1)
        self.assertEqual(retention_hours({"LLMXX_SESSION_RETENTION_HOURS": "999999"}), 2160)
        self.assertEqual(retention_hours({"LLMXX_SESSION_RETENTION_HOURS": "x"}), 72)


if __name__ == "__main__":
    unittest.main()
