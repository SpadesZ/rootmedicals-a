-- 模組定位: llmebm 主題與科別的對應表（Round 3 Fix-4，審查 r3a M3）。
-- 主要責任: 記錄「已建立 heading 索引的主題」屬於哪個科別，讓首頁科別樹與搜尋讀同一份主題索引。
-- 呼叫來源: SidebarDatabase checksum-locked migration runner，在 001-003 後只執行一次。
-- 輸入契約: topic_uid 必須是 sidebar_topic_seed_nodes 或 sidebar_nodes 已有的穩定 UID；科別名稱與 Admin taxonomy 第一層同名。
-- 輸出契約: 一列一個（主題, 科別）；科別樹只列出索引裡真的有 published heading 的主題。
-- 安全邊界: 只存主題 slug、顯示名稱與科別名稱，不含任何外部內容。
-- 維護提醒: 新主題要新增 migration 加一列，不可改寫已套用檔案。
-- ----------------------------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS topic_specialties (
    topic_uid TEXT NOT NULL,
    topic_slug TEXT NOT NULL,
    display_name TEXT NOT NULL,
    specialty_name TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY(topic_uid, specialty_name)
);

INSERT OR IGNORE INTO topic_specialties (topic_uid, topic_slug, display_name, specialty_name)
VALUES ('topic-e55a50c1a5a4445c', 'atrial-fibrillation', 'Atrial Fibrillation', 'Cardiology');
