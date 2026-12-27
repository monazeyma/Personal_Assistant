"""ذخیره و خواندن تسک‌ها در دیتابیس."""
from app.dates import extract_iso_date
from auth.db import connect
from free_time.logic import normalize_time_range, parse_range

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    day TEXT NOT NULL,
    label TEXT NOT NULL,
    time TEXT NOT NULL,
    task TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0
)
"""

INDEX_SCHEMA = """
CREATE INDEX IF NOT EXISTS idx_tasks_user_day ON tasks (user_id, day)
"""


def _init(db) -> None:
    db.execute(SCHEMA)
    db.execute(INDEX_SCHEMA)


def _run(sql: str, params: tuple = ()) -> list:
    with connect() as db:
        _init(db)
        return db.execute(sql, params).fetchall()


def _task_sort_key(row):
    parsed = parse_range(row["time"])
    start_minutes = parsed[0] if parsed else 24 * 60 + 1
    return (row["day"], start_minutes, row["time"], row["id"])


def save_plan(user_id: int, days: list[dict]) -> None:
    with connect() as db:
        _init(db)
        for day in days:
            label = day.get("date", "")
            iso = day.get("iso") or extract_iso_date(label)
            if not iso:
                continue
            for item in day.get("items", []):
                task_text = (item.get("task") or "").strip()
                if not task_text:
                    continue
                time_str = normalize_time_range(item.get("time", ""))
                same = db.execute(
                    "SELECT 1 FROM tasks WHERE user_id = ? AND day = ? AND time = ? AND task = ?",
                    (user_id, iso, time_str, task_text),
                ).fetchone()
                if not same:
                    db.execute(
                        "INSERT INTO tasks (user_id, day, label, time, task) VALUES (?, ?, ?, ?, ?)",
                        (user_id, iso, label, time_str, task_text),
                    )


def get_tasks(user_id: int, start_day: str | None = None, end_day: str | None = None) -> list:
    clauses = ["user_id = ?"]
    params: list = [user_id]
    if start_day:
        clauses.append("day >= ?")
        params.append(start_day)
    if end_day:
        clauses.append("day <= ?")
        params.append(end_day)
    sql = f"SELECT * FROM tasks WHERE {' AND '.join(clauses)} ORDER BY day, id"
    rows = _run(sql, tuple(params))
    return sorted(rows, key=_task_sort_key)


def set_done(user_id: int, task_id: int, done: bool) -> None:
    _run("UPDATE tasks SET done = ? WHERE id = ? AND user_id = ?", (int(done), task_id, user_id))


def delete_task(user_id: int, task_id: int) -> None:
    _run("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))


def delete_done(user_id: int) -> None:
    _run("DELETE FROM tasks WHERE user_id = ? AND done = 1", (user_id,))
