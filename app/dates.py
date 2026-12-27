from datetime import date, datetime, timedelta
import os
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
import jdatetime

load_dotenv()

DEFAULT_TIMEZONE = "Asia/Tehran"
COMMON_TIMEZONES = ["Asia/Tehran", "Europe/London", "Europe/Amsterdam", "UTC"]
WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]
_ISO_DATE_PATTERN = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")


def get_timezone(tz_name: str | None = None) -> ZoneInfo:
    candidate = (tz_name or os.getenv("TIMEZONE") or DEFAULT_TIMEZONE).strip()
    if not candidate:
        candidate = DEFAULT_TIMEZONE
    try:
        return ZoneInfo(candidate)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        return ZoneInfo(DEFAULT_TIMEZONE)


def today_date(tz_name: str | None = None) -> date:
    return datetime.now(get_timezone(tz_name)).date()


def date_label(day: date) -> str:
    shamsi = jdatetime.date.fromgregorian(date=day).strftime("%Y/%m/%d")
    return f"{WEEKDAYS[day.weekday()]} \u2066{shamsi}\u2069 (\u2066{day.isoformat()}\u2069)"


def next_day_infos(count: int, tz_name: str | None = None) -> list[dict[str, str]]:
    today = today_date(tz_name)
    return [
        {"iso": (today + timedelta(days=i)).isoformat(), "label": date_label(today + timedelta(days=i))}
        for i in range(count)
    ]


def today_and_tomorrow(tz_name: str | None = None) -> tuple[str, str]:
    today = today_date(tz_name)
    return date_label(today), date_label(today + timedelta(days=1))


def next_days(count: int, tz_name: str | None = None) -> list[str]:
    return [info["label"] for info in next_day_infos(count, tz_name)]


def extract_iso_date(text: str) -> str | None:
    match = _ISO_DATE_PATTERN.search(text or "")
    return match.group(1) if match else None
