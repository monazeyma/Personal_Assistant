"""ذخیره و خواندن تسک‌ها در دیتابیس."""
from auth.db import connect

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


def _run(sql: str, params: tuple = ()) -> list:
    with connect() as db:
        db.execute(SCHEMA)
        return db.execute(sql, params).fetchall()


def save_plan(user_id: int, days: list[dict]) -> None:
    for day in days:
        iso = day["date"][-11:-1]
        for item in day["items"]:
            same = _run(
                "SELECT 1 FROM tasks WHERE user_id = ? AND day = ? AND time = ? AND task = ?",
                (user_id, iso, item["time"], item["task"]),
            )
            if not same:
                _run(
                    "INSERT INTO tasks (user_id, day, label, time, task) VALUES (?, ?, ?, ?, ?)",
                    (user_id, iso, day["date"], item["time"], item["task"]),
                )

def get_tasks(user_id: int) -> list:
    return _run("SELECT * FROM tasks WHERE user_id = ? ORDER BY day, time", (user_id,))


def set_done(user_id: int, task_id: int, done: bool) -> None:
    _run("UPDATE tasks SET done = ? WHERE id = ? AND user_id = ?", (int(done), task_id, user_id))


def delete_task(user_id: int, task_id: int) -> None:
    _run("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))


def delete_done(user_id: int) -> None:
    _run("DELETE FROM tasks WHERE user_id = ? AND done = 1", (user_id,))
