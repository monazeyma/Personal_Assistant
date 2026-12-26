import hashlib
import hmac
import re
import secrets

EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}:{key.hex()}"


def check_password(password: str, stored: str) -> bool:
    salt, key = stored.split(":")
    new = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1)
    return hmac.compare_digest(new.hex(), key)


def password_error(password: str) -> str | None:
    rules = [len(password) >= 8, re.search("[a-z]", password),
             re.search("[A-Z]", password), re.search("[_@]", password)]
    if all(rules):
        return None
    return "رمز باید حداقل ۸ کاراکتر و شامل حرف کوچک، حرف بزرگ و @ یا _ باشد."


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"
