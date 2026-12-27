import hashlib
import hmac
import re
import secrets

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SPECIAL_CHAR_PATTERN = re.compile(r"[_@!#$%^&*.\-]")


def is_valid_email(email: str) -> bool:
    return bool(EMAIL_PATTERN.fullmatch((email or "").strip()))


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{key.hex()}"


def check_password(password: str, stored: str) -> bool:
    if not isinstance(stored, str) or ":" not in stored:
        return False
    salt_hex, key_hex = stored.split(":", 1)
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    if not salt or not key_hex:
        return False
    new = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
    return hmac.compare_digest(new.hex(), key_hex)


def password_error(password: str) -> str | None:
    rules = [
        len(password) >= 8,
        re.search(r"[a-z]", password),
        re.search(r"[A-Z]", password),
        SPECIAL_CHAR_PATTERN.search(password),
    ]
    if all(rules):
        return None
    return "رمز باید حداقل ۸ کاراکتر و شامل حرف کوچک، حرف بزرگ و یک نماد (مثل @ یا _) باشد."


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"
