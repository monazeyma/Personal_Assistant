from contextlib import contextmanager
import os
from pathlib import Path
import sqlite3

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "users.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE COLLATE NOCASE,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until REAL NOT NULL DEFAULT 0
)
"""


def get_db_path() -> str:
    return (os.getenv("DB_PATH") or str(DEFAULT_DB_PATH)).strip() or str(DEFAULT_DB_PATH)


@contextmanager
def connect():
    """Opens the database, saves changes, and always closes it."""
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            conn.execute(SCHEMA)
            yield conn
    finally:
        conn.close()
