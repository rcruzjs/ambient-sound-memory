import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.config import DATA_DIR, DB_PATH


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS capture_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_name TEXT NOT NULL,
                location_name TEXT NOT NULL,
                neighborhood TEXT,
                city TEXT DEFAULT 'Niterói',
                environment_type TEXT,
                mic_position TEXT,
                mic_device TEXT,
                weather TEXT,
                notes TEXT,
                started_at TEXT NOT NULL,
                ended_at TEXT,
                planned_duration_min INTEGER,
                status TEXT NOT NULL DEFAULT 'running'
            );

            CREATE TABLE IF NOT EXISTS sound_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL REFERENCES capture_sessions(id),
                timestamp_utc TEXT NOT NULL,
                date_local TEXT NOT NULL,
                hour_local INTEGER NOT NULL,
                minute_local INTEGER NOT NULL,
                raw_category TEXT NOT NULL,
                macro_category TEXT NOT NULL,
                score REAL NOT NULL,
                rms_db REAL
            );

            CREATE INDEX IF NOT EXISTS idx_events_session
                ON sound_events(session_id);
            CREATE INDEX IF NOT EXISTS idx_events_date_hour
                ON sound_events(date_local, hour_local, minute_local);
            CREATE INDEX IF NOT EXISTS idx_events_macro
                ON sound_events(macro_category);
            """
        )


def create_session(payload: dict[str, Any]) -> int:
    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO capture_sessions (
                session_name, location_name, neighborhood, city,
                environment_type, mic_position, mic_device, weather,
                notes, started_at, planned_duration_min, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'running')
            """,
            (
                payload["session_name"],
                payload["location_name"],
                payload.get("neighborhood"),
                payload.get("city", "Niterói"),
                payload.get("environment_type"),
                payload.get("mic_position"),
                payload.get("mic_device", "Browser Mobile Mic"),
                payload.get("weather"),
                payload.get("notes"),
                now_iso,
                payload.get("planned_duration_min"),
            ),
        )
        return int(cursor.lastrowid)


def finish_session(session_id: int, status: str = "completed") -> None:
    now_iso = datetime.now().astimezone().isoformat(timespec="seconds")
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE capture_sessions
            SET ended_at = ?, status = ?
            WHERE id = ? AND status = 'running'
            """,
            (now_iso, status, session_id),
        )


def insert_sound_events(session_id: int, detections: list[dict[str, Any]]) -> None:
    if not detections:
        return

    now_local = datetime.now().astimezone()
    now_utc = now_local.astimezone(timezone.utc).isoformat(timespec="seconds")
    date_local = now_local.strftime("%Y-%m-%d")
    hour_local = now_local.hour
    minute_local = now_local.minute

    rows = [
        (
            session_id,
            now_utc,
            date_local,
            hour_local,
            minute_local,
            d["raw_category"],
            d["macro_category"],
            d["score"],
            d["rms_db"],
        )
        for d in detections
    ]

    with get_connection() as conn:
        conn.executemany(
            """
            INSERT INTO sound_events (
                session_id, timestamp_utc, date_local, hour_local, minute_local,
                raw_category, macro_category, score, rms_db
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )


def list_sessions(limit: int = 20) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT s.*, COUNT(e.id) AS total_events
            FROM capture_sessions s
            LEFT JOIN sound_events e ON e.session_id = s.id
            GROUP BY s.id
            ORDER BY s.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
