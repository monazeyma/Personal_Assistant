"""محاسبه‌ی ساعت‌های آزاد. همه‌ی زمان‌ها به دقیقه هستند."""
import re


def to_minutes(hour: str, minute: str) -> int:
    return int(hour) * 60 + int(minute)  # int رقم فارسی را هم می‌فهمد


def parse_range(text: str):
    """'09:00 - 10:30' را به (540, 630) تبدیل می‌کند."""
    times = re.findall(r"(\d{1,2}):(\d{2})", text)
    if not times:
        return None
    start = to_minutes(*times[0])
    end = to_minutes(*times[1]) if len(times) > 1 else start + 60  # بدون پایان: یک ساعت
    if end <= start:  # از نیمه‌شب رد شده
        end = 24 * 60
    return start, end


def free_slots(busy: list, day_start: int, day_end: int) -> list:
    free, cursor = [], day_start
    for start, end in sorted(busy):
        if start > cursor and cursor < day_end:
            free.append((cursor, min(start, day_end)))
        cursor = max(cursor, end)
    if cursor < day_end:
        free.append((cursor, day_end))
    return free


def clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"
