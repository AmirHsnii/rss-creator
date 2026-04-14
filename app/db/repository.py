import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any

from app.db.schema import init_schema


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Repository:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        with self._conn() as conn:
            init_schema(conn)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
        finally:
            conn.close()

    def list_configs(self) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute("SELECT * FROM configs ORDER BY id DESC").fetchall()
            return [dict(row) for row in rows]

    def get_config(self, config_id: int) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM configs WHERE id=?", (config_id,)).fetchone()
            return dict(row) if row else None

    def create_config(self, data: dict[str, Any]) -> int:
        fields = [
            "name", "url", "selector_mode", "card_selector", "link_selector",
            "title_selector", "description_selector", "image_selector",
            "publish_time_selector", "sort_by_publish_time", "interval_minutes",
            "channel_title", "channel_description", "enabled",
        ]
        values = [data.get(f) for f in fields]
        with self._conn() as conn:
            cur = conn.execute(
                f"INSERT INTO configs ({','.join(fields)}) VALUES ({','.join(['?'] * len(fields))})",
                values,
            )
            conn.commit()
            return int(cur.lastrowid)

    def update_config(self, config_id: int, data: dict[str, Any]) -> None:
        fields = [
            "name", "url", "selector_mode", "card_selector", "link_selector",
            "title_selector", "description_selector", "image_selector",
            "publish_time_selector", "sort_by_publish_time", "interval_minutes",
            "channel_title", "channel_description", "enabled",
        ]
        assignments = ", ".join([f"{f}=?" for f in fields] + ["updated_at=?"])
        values = [data.get(f) for f in fields] + [utc_now_iso(), config_id]
        with self._conn() as conn:
            conn.execute(f"UPDATE configs SET {assignments} WHERE id=?", values)
            conn.commit()

    def delete_config(self, config_id: int) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM logs WHERE config_id=?", (config_id,))
            conn.execute("DELETE FROM configs WHERE id=?", (config_id,))
            conn.commit()

    def mark_run_status(self, config_id: int, status: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE configs SET last_run_status=?, last_run_at=?, updated_at=? WHERE id=?",
                (status, utc_now_iso(), utc_now_iso(), config_id),
            )
            conn.commit()

    def log_event(
        self,
        level: str,
        component: str,
        event: str,
        message: str,
        config_id: int | None = None,
        run_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO logs(config_id, run_id, level, component, event, message, payload_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    config_id,
                    run_id,
                    level.upper(),
                    component,
                    event,
                    message,
                    json.dumps(payload, ensure_ascii=True) if payload else None,
                ),
            )
            conn.commit()

    def list_logs(self, config_id: int | None = None, limit: int = 200) -> list[dict[str, Any]]:
        sql = "SELECT * FROM logs"
        params: tuple[Any, ...] = ()
        if config_id is not None:
            sql += " WHERE config_id=?"
            params = (config_id,)
        sql += " ORDER BY id DESC LIMIT ?"
        params += (limit,)
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(row) for row in rows]

    def list_items(self, config_id: int, limit: int = 25) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM items WHERE config_id=? ORDER BY order_id ASC LIMIT ?",
                (config_id, limit),
            ).fetchall()
            return [dict(row) for row in rows]

    def upsert_new_items(self, config_id: int, items: list[dict[str, Any]]) -> dict[str, int]:
        inserted = 0
        updated = 0
        with self._conn() as conn:
            for item in items:
                existing = conn.execute(
                    "SELECT id FROM items WHERE config_id=? AND link=?",
                    (config_id, item["link"]),
                ).fetchone()
                if existing:
                    conn.execute(
                        """
                        UPDATE items
                        SET title=?, description=?, image_url=?, publish_time_raw=?, publish_time_rfc822=?, updated_at=?
                        WHERE id=?
                        """,
                        (
                            item["title"],
                            item["description"],
                            item["image"],
                            item.get("publish_time_raw"),
                            item.get("publish_time_rfc822"),
                            utc_now_iso(),
                            existing["id"],
                        ),
                    )
                    updated += 1
                    continue

                conn.execute(
                    "UPDATE items SET order_id = order_id + 1 WHERE config_id=?",
                    (config_id,),
                )
                conn.execute(
                    """
                    INSERT INTO items(config_id, order_id, title, link, description, image_url, publish_time_raw, publish_time_rfc822, updated_at)
                    VALUES (?, 1, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        config_id,
                        item["title"],
                        item["link"],
                        item["description"],
                        item["image"],
                        item.get("publish_time_raw"),
                        item.get("publish_time_rfc822"),
                        utc_now_iso(),
                    ),
                )
                inserted += 1

            conn.execute(
                "DELETE FROM items WHERE config_id=? AND order_id > 25",
                (config_id,),
            )
            conn.commit()
        return {"inserted": inserted, "updated": updated}
