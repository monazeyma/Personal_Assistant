import hmac
import math
import os
import sqlite3
import time

from dotenv import load_dotenv

from auth.db import connect
from auth.security import check_password, hash_password, is_valid_email, password_error

load_dotenv()

MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 15 * 60


class AuthError(Exception):
    """خطایی که پیامش به کاربر نشان داده می‌شود."""


def _safe_equal(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def signup(username: str, email: str, password: str) -> dict:
    username = (username or "").strip()
    email = (email or "").strip().lower()
    if not (2 <= len(username) <= 40):
        raise AuthError("نام کاربری باید بین ۲ تا ۴۰ کاراکتر باشد.")
    if not is_valid_email(email):
        raise AuthError("لطفاً یک ایمیل معتبر وارد کنید.")
    error = password_error(password)
    if error:
        raise AuthError(error)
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
    raw_email = (email or "").strip()

    key = (os.getenv("ADMIN_KEY") or "").strip()  # ورود سریع مدیر
    if key and _safe_equal(raw_email, key) and _safe_equal(password, key):
        return {"id": 0, "username": "مدیر", "is_admin": True}

    email = raw_email.lower()
    now = time.time()
    error_message: str | None = None
    with connect() as db:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and user["locked_until"] > now:
            remaining_min = max(1, math.ceil((user["locked_until"] - now) / 60))
            error_message = f"حساب موقتاً قفل شده است. لطفاً {remaining_min} دقیقه دیگر تلاش کنید."
        elif not user or not check_password(password, user["password"]):
            if user:
                attempts = user["failed_attempts"] + 1
                if attempts >= MAX_FAILED_ATTEMPTS:
                    db.execute(
                        "UPDATE users SET failed_attempts = 0, locked_until = ? WHERE id = ?",
                        (now + LOCK_SECONDS, user["id"]),
                    )
                else:
                    db.execute(
                        "UPDATE users SET failed_attempts = ? WHERE id = ?",
                        (attempts, user["id"]),
                    )
            error_message = "ایمیل یا رمز اشتباه است."
        elif user["failed_attempts"] > 0 or user["locked_until"] > 0:
            db.execute(
                "UPDATE users SET failed_attempts = 0, locked_until = 0 WHERE id = ?",
                (user["id"],),
            )

    if error_message is not None:
        raise AuthError(error_message)
    return {"id": user["id"], "username": user["username"], "is_admin": False}


def change_password(user_id: int, old: str, new: str) -> None:
    with connect() as db:
        row = db.execute("SELECT password FROM users WHERE id = ?", (user_id,)).fetchone()
        if not row or not check_password(old, row["password"]):
            raise AuthError("رمز فعلی اشتباه است.")
        error = password_error(new)
        if error:
            raise AuthError(error)
        db.execute("UPDATE users SET password = ? WHERE id = ?",
                   (hash_password(new), user_id))
