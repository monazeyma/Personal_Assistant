import os
import sqlite3

from dotenv import load_dotenv

from auth.db import connect
from auth.security import check_password, hash_password

load_dotenv()


class AuthError(Exception):
    """خطایی که پیامش به کاربر نشان داده می‌شود."""


def signup(username: str, email: str, password: str) -> dict:
    username, email = username.strip(), email.strip().lower()
    if not username or "@" not in email:
        raise AuthError("اسم و ایمیل معتبر وارد کنید.")
    if len(password) < 4:
        raise AuthError("رمز باید حداقل ۴ کاراکتر باشد.")
    try:
        with connect() as db:
            cursor = db.execute(
                "INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                (username, email, hash_password(password)),
            )
    except sqlite3.IntegrityError:
        raise AuthError("این اسم یا ایمیل قبلاً ثبت شده است.")
    return {"id": cursor.lastrowid, "username": username, "is_admin": False}


def login(email: str, password: str) -> dict:
    email = email.strip().lower()

    key = os.getenv("ADMIN_KEY")  # ورود سریع مدیر
    if key and email == key and password == key:
        return {"id": 0, "username": "مدیر", "is_admin": True}

    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not user or not check_password(password, user["password"]):
        raise AuthError("ایمیل یا رمز اشتباه است.")
    return {"id": user["id"], "username": user["username"], "is_admin": False}


def change_password(user_id: int, old: str, new: str) -> None:
    with connect() as db:
        row = db.execute("SELECT password FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not check_password(old, row["password"]):
            raise AuthError("رمز فعلی اشتباه است.")
        if len(new) < 4:
            raise AuthError("رمز جدید باید حداقل ۴ کاراکتر باشد.")
        db.execute("UPDATE users SET password = ? WHERE id = ?",
                   (hash_password(new), user_id))
