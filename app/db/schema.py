import sqlite3


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        PRAGMA journal_mode=WAL;

        CREATE TABLE IF NOT EXISTS configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            selector_mode TEXT NOT NULL CHECK(selector_mode IN ('css', 'xpath')),
            card_selector TEXT NOT NULL,
            link_selector TEXT NOT NULL,
            title_selector TEXT NOT NULL,
            description_selector TEXT NOT NULL,
            image_selector TEXT NOT NULL,
            publish_time_selector TEXT,
            sort_by_publish_time INTEGER NOT NULL DEFAULT 0,
            interval_minutes INTEGER NOT NULL DEFAULT 30,
            channel_title TEXT,
            channel_description TEXT,
            enabled INTEGER NOT NULL DEFAULT 1,
            last_run_status TEXT,
            last_run_at TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_id INTEGER NOT NULL,
            order_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            link TEXT NOT NULL,
            description TEXT NOT NULL,
            image_url TEXT NOT NULL,
            publish_time_raw TEXT,
            publish_time_rfc822 TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(config_id, link),
            FOREIGN KEY(config_id) REFERENCES configs(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_items_config_order ON items(config_id, order_id);

        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_id INTEGER,
            run_id TEXT,
            level TEXT NOT NULL,
            component TEXT NOT NULL,
            event TEXT NOT NULL,
            message TEXT NOT NULL,
            payload_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    conn.commit()
