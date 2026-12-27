"""محاسبه‌ی ساعت‌های آزاد. همه‌ی زمان‌ها به دقیقه هستند."""
import re

_TIME_PATTERN = re.compile(r"(\d{1,2}):(\d{2})")


def to_minutes(hour: str, minute: str) -> int:
    return int(hour) * 60 + int(minute)  # int رقم فارسی را هم می‌فهمد


def _valid_start(hour: int, minute: int) -> bool:
    return 0 <= hour <= 23 and 0 <= minute <= 59


def _valid_end(hour: int, minute: int) -> bool:
    return (0 <= hour <= 23 and 0 <= minute <= 59) or (hour == 24 and minute == 0)


def parse_range(text: str) -> tuple[int, int] | None:
    """'09:00 - 10:30' را به (540, 630) تبدیل می‌کند."""
    times = _TIME_PATTERN.findall(text or "")
    if not times:
        return None
    sh, sm = int(times[0][0]), int(times[0][1])
    if not _valid_start(sh, sm):
        return None
    start = sh * 60 + sm

    if len(times) > 1:
        eh, em = int(times[1][0]), int(times[1][1])
        if not _valid_end(eh, em):
            return None
        end = eh * 60 + em
    else:
        end = start + 60  # بدون پایان: یک ساعت

    if end <= start:  # از نیمه‌شب رد شده
        end = 24 * 60
    return start, end


def has_reversed_range(text: str) -> bool:
    """بررسی می‌کند آیا بازه‌ی دو‌ساعته پایانِ قبل از شروع (غیر از نیمه‌شب) دارد یا نه."""
    times = _TIME_PATTERN.findall(text or "")
    if len(times) < 2:
        return False
    sh, sm = int(times[0][0]), int(times[0][1])
    eh, em = int(times[1][0]), int(times[1][1])
    if not (_valid_start(sh, sm) and _valid_end(eh, em)):
        return False
    start = sh * 60 + sm
    end = eh * 60 + em
    return end <= start and not (eh == 0 and em == 0)


def normalize_time_range(text: str) -> str:
    """در صورت معتبر بودن، ساعت را به فرمت استاندارد ASCII HH:MM - HH:MM برمی‌گرداند."""
    cleaned = (text or "").strip()
    if has_reversed_range(cleaned):
        return cleaned
    parsed = parse_range(cleaned)
    if parsed is None:
        return cleaned
    return f"{clock(parsed[0])} - {clock(parsed[1])}"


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
