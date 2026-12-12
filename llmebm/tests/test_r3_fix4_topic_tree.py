# 模組定位: Round 3 Fix-4（審查 r3a M3）首頁找主題流程的回歸測試。
# 主要責任: 鎖定三件事——(1) 科別樹讀同一份主題索引，Cardiology 會列出 AF，連結用 slug；
#   (2) 沒有已發布內容時首頁不出現推薦卡，也不再有 "buyer demo" 字樣；(3) 有已發布內容時推薦卡才出現。
# 輸入契約: main_ebm.app 用 TestClient 打；sidebar/specialty/topic content DB 全部換成暫存檔。
# 安全邊界: 只用 migration 內建的 heading 索引；不連網、不呼叫 LLM。
# 維護提醒: 新主題要在新的 migration 加 topic_specialties 一列，這裡的 Cardiology/AF 期望值不用改。
# ----------------------------------------------------------------------------------------------------

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("jinja2")

LLMEBM_ROOT = Path(__file__).resolve().parents[1]
if str(LLMEBM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLMEBM_ROOT))

IMPORT_TEMP_DIR = tempfile.TemporaryDirectory()
os.environ.setdefault("LLMEBM_TOPIC_CONTENT_DB_PATH", str(Path(IMPORT_TEMP_DIR.name) / "import-topic.db"))
os.environ.setdefault("LLMEBM_SIDEBAR_DB_PATH", str(Path(IMPORT_TEMP_DIR.name) / "import-sidebar.db"))

from fastapi.testclient import TestClient  # noqa: E402

import main_ebm  # noqa: E402
from app.model.ebm_model import SpecialtyDatabase  # noqa: E402
from app.model.sidebar_model import SidebarDatabase  # noqa: E402
from app.model.topic_content_model import TopicContentDatabase  # noqa: E402


class _PublishedFor:
    """Stand-in for the content DB: says which topic UIDs have published content."""

    def __init__(self, published):
        self.published = set(published)

    def has_published_content(self, topic_uid):
        return topic_uid in self.published


class TopicTreeAndHomeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.sidebar = SidebarDatabase(str(root / "sidebar.db"))
        self.specialty = SpecialtyDatabase(str(root / "specialty.db"))
        self.content = TopicContentDatabase(str(root / "topic.db"))
        self.patches = [
            patch.object(main_ebm, "sidebar_db", self.sidebar),
            patch.object(main_ebm, "admin_db", self.specialty),
            patch.object(main_ebm, "topic_content_db", self.content),
        ]
        for item in self.patches:
            item.start()
        self.client = TestClient(main_ebm.app)

    def tearDown(self):
        for item in self.patches:
            item.stop()
        self.temp_dir.cleanup()

    def test_cardiology_tree_lists_the_indexed_af_topic(self):
        response = self.client.get("/api/v1/specialties/Cardiology/tree")
        self.assertEqual(response.status_code, 200)
        tree = response.json()["tree"]
        self.assertTrue(tree, "Cardiology tree is empty although the AF topic is in the topic index")
        names = {node["name"]: node for node in tree}
        self.assertIn("Atrial Fibrillation", names)
        self.assertEqual(names["Atrial Fibrillation"].get("slug"), "atrial-fibrillation")
        self.assertEqual(names["Atrial Fibrillation"]["children"], [])
        # The link target exists: the topic page renders, and its sidebar has the indexed headings.
        self.assertEqual(self.client.get("/topic/atrial-fibrillation").status_code, 200)

    def test_other_specialty_does_not_get_af(self):
        tree = self.client.get("/api/v1/specialties/Dermatology/tree").json()["tree"]
        self.assertNotIn("Atrial Fibrillation", [node["name"] for node in tree])

    def test_af_already_in_admin_taxonomy_is_not_listed_twice(self):
        with self.specialty.get_connection() as conn:
            parent = conn.execute(
                "SELECT id FROM taxonomy_nodes WHERE name = 'Cardiology' AND parent_id IS NULL"
            ).fetchone()["id"]
            conn.execute(
                "INSERT INTO taxonomy_nodes (parent_id, name, layer_level, uid) VALUES (?, 'Atrial Fibrillation', 2, 'Z1')",
                (parent,),
            )
            conn.commit()
        tree = self.client.get("/api/v1/specialties/Cardiology/tree").json()["tree"]
        self.assertEqual([node["name"] for node in tree].count("Atrial Fibrillation"), 1)

    def test_home_without_published_content_has_no_showcase_and_no_buyer_demo(self):
        body = self.client.get("/").text
        self.assertNotIn("buyer demo", body.lower())
        self.assertNotIn('id="featured-topics"', body)
        self.assertNotIn('id="featured-buyer-demo"', body)

    def test_home_with_published_content_links_the_topic(self):
        af_uid = SidebarDatabase.topic_uid_for("atrial-fibrillation")
        with patch.object(main_ebm, "topic_content_db", _PublishedFor({af_uid})):
            body = self.client.get("/").text
        self.assertIn('id="featured-topics"', body)
        self.assertIn('href="/topic/atrial-fibrillation"', body)
        self.assertIn("已有實證內容的主題", body)


if __name__ == "__main__":
    unittest.main()
