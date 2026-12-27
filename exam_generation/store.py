"""ذخیره‌ی سؤال‌های انتخابی و سلیقه‌ی کاربر."""
import json

from auth.db import connect


def _run(sql: str, params: tuple = ()) -> list:
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS saved_questions (
            id INTEGER PRIMARY KEY, user_id INTEGER, text TEXT, data TEXT, file TEXT,
            UNIQUE(user_id, text))""")
        db.execute("""CREATE TABLE IF NOT EXISTS preferences (
            user_id INTEGER, text TEXT, UNIQUE(user_id, text))""")
        return db.execute(sql, params).fetchall()


def save_question(user_id: int, q: dict, file: str) -> None:
    _run("INSERT OR IGNORE INTO saved_questions (user_id, text, data, file) VALUES (?, ?, ?, ?)",
         (user_id, q["text"], json.dumps(q, ensure_ascii=False), file))


def is_saved(user_id: int, q: dict) -> bool:
    return bool(_run("SELECT 1 FROM saved_questions WHERE user_id = ? AND text = ?",
                     (user_id, q["text"])))


def get_questions(user_id: int) -> list:
    rows = _run("SELECT id, data, file FROM saved_questions WHERE user_id = ? ORDER BY id",
                (user_id,))
    return [(r["id"], json.loads(r["data"]), r["file"]) for r in rows]


def remove(user_id: int, row_id: int) -> None:
    _run("DELETE FROM saved_questions WHERE user_id = ? AND id = ?", (user_id, row_id))


def remove_by_text(user_id: int, text: str) -> None:
    _run("DELETE FROM saved_questions WHERE user_id = ? AND text = ?", (user_id, text))


def add_preference(user_id: int, text: str) -> None:
    _run("INSERT OR IGNORE INTO preferences VALUES (?, ?)", (user_id, text))


def get_preferences(user_id: int) -> list:
    rows = _run("SELECT text FROM preferences WHERE user_id = ? ORDER BY rowid DESC LIMIT 8",
                (user_id,))
    return [r["text"] for r in rows]


def clear_preferences(user_id: int) -> None:
    _run("DELETE FROM preferences WHERE user_id = ?", (user_id,))
