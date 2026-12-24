import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(os.environ.get("HABITQUEST_DB_PATH", "habitquest.db"))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# def init_db() -> None:
#     with db_session() as conn:
#         conn.executescript(
#             """
#             CREATE TABLE IF NOT EXISTS users (
#                 id INTEGER PRIMARY KEY AUTOINCREMENT,
#                 name TEXT NOT NULL,
#                 email TEXT NOT NULL UNIQUE COLLATE NOCASE,
#                 password_hash TEXT NOT NULL,
#                 password_salt TEXT NOT NULL,
#                 theme TEXT NOT NULL DEFAULT 'dark',
#                 notifications_enabled INTEGER NOT NULL DEFAULT 0,
#                 email_reminders_enabled INTEGER NOT NULL DEFAULT 0,
#                 default_reminder_time TEXT NOT NULL DEFAULT '20:00',
#                 created_at TEXT NOT NULL DEFAULT (datetime('now'))
#             );

#             CREATE TABLE IF NOT EXISTS routines (
#                 id INTEGER PRIMARY KEY AUTOINCREMENT,
#                 user_id INTEGER NOT NULL,
#                 title TEXT NOT NULL,
#                 category TEXT NOT NULL CHECK (category IN ('Health', 'Focus', 'Mindset', 'Personal')),
#                 target_days_per_week INTEGER NOT NULL DEFAULT 5 CHECK (target_days_per_week BETWEEN 1 AND 7),
#                 reminder_time TEXT DEFAULT '',
#                 notes TEXT DEFAULT '',
#                 archived INTEGER NOT NULL DEFAULT 0,
#                 created_at TEXT NOT NULL DEFAULT (datetime('now')),
#                 updated_at TEXT NOT NULL DEFAULT (datetime('now')),
#                 FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
#             );

#             CREATE TABLE IF NOT EXISTS checkins (
#                 id INTEGER PRIMARY KEY AUTOINCREMENT,
#                 user_id INTEGER NOT NULL,
#                 routine_id INTEGER NOT NULL,
#                 checkin_date TEXT NOT NULL,
#                 created_at TEXT NOT NULL DEFAULT (datetime('now')),
#                 UNIQUE (routine_id, checkin_date),
#                 FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
#                 FOREIGN KEY (routine_id) REFERENCES routines(id) ON DELETE CASCADE
#             );

#             CREATE INDEX IF NOT EXISTS idx_routines_user ON routines(user_id, archived);
#             CREATE INDEX IF NOT EXISTS idx_checkins_user_date ON checkins(user_id, checkin_date);
#             CREATE INDEX IF NOT EXISTS idx_checkins_routine_date ON checkins(routine_id, checkin_date);

#             CREATE TABLE IF NOT EXISTS password_resets (
#                 id INTEGER PRIMARY KEY AUTOINCREMENT,
#                 email TEXT NOT NULL COLLATE NOCASE,
#                 code TEXT NOT NULL,
#                 expires_at INTEGER NOT NULL,
#                 used INTEGER NOT NULL DEFAULT 0,
#                 created_at TEXT NOT NOT NULL DEFAULT (datetime('now'))
#             );
#             """
#         )
def init_db() -> None:
    with db_session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                theme TEXT NOT NULL DEFAULT 'dark',
                notifications_enabled INTEGER NOT NULL DEFAULT 0,
                email_reminders_enabled INTEGER NOT NULL DEFAULT 0,
                default_reminder_time TEXT NOT NULL DEFAULT '20:00',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS routines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL CHECK (category IN ('Health', 'Focus', 'Mindset', 'Personal')),
                target_days_per_week INTEGER NOT NULL DEFAULT 5 CHECK (target_days_per_week BETWEEN 1 AND 7),
                reminder_time TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                archived INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                routine_id INTEGER NOT NULL,
                checkin_date TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                UNIQUE (routine_id, checkin_date),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (routine_id) REFERENCES routines(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_routines_user ON routines(user_id, archived);
            CREATE INDEX IF NOT EXISTS idx_checkins_user_date ON checkins(user_id, checkin_date);
            CREATE INDEX IF NOT EXISTS idx_checkins_routine_date ON checkins(routine_id, checkin_date);
            """
        )


def ensure_email_column() -> None:
    """Safely add email_reminders_enabled for existing habitquest.db files."""
    with db_session() as conn:
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        if "email_reminders_enabled" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN email_reminders_enabled INTEGER NOT NULL DEFAULT 0")
