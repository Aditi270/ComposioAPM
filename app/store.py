"""SQLite persistence for generated guides. Library guides stay in seed.py."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "guides.db"


def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE IF NOT EXISTS guides (slug TEXT PRIMARY KEY, payload TEXT NOT NULL, created_at TEXT NOT NULL)")
    conn.execute("CREATE TABLE IF NOT EXISTS lookup (key TEXT PRIMARY KEY, slug TEXT NOT NULL)")
    return conn


def save_guide(guide: dict, keys: list[str]) -> None:
    """Upsert a guide and the normalized names/domains it can be found under."""
    conn = connect()
    try:
        conn.execute(
            "INSERT INTO guides (slug, payload, created_at) VALUES (?, ?, ?) "
            "ON CONFLICT(slug) DO UPDATE SET payload = excluded.payload, created_at = excluded.created_at",
            (guide["slug"], json.dumps(guide), datetime.now(timezone.utc).isoformat()),
        )
        conn.executemany("INSERT OR REPLACE INTO lookup (key, slug) VALUES (?, ?)", [(k, guide["slug"]) for k in keys])
        conn.commit()
    finally:
        conn.close()


def load_guide(slug: str):
    conn = connect()
    try:
        row = conn.execute("SELECT payload FROM guides WHERE slug = ?", (slug,)).fetchone()
    finally:
        conn.close()
    return json.loads(row["payload"]) if row else None


def find_slug(key: str):
    conn = connect()
    try:
        row = conn.execute("SELECT slug FROM lookup WHERE key = ?", (key,)).fetchone()
    finally:
        conn.close()
    return row["slug"] if row else None


def list_generated():
    conn = connect()
    try:
        rows = conn.execute("SELECT payload FROM guides ORDER BY created_at DESC").fetchall()
    finally:
        conn.close()
    return [json.loads(row["payload"]) for row in rows]
