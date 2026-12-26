from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import jdatetime

WEEKDAYS = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]


def date_label(day):
    shamsi = jdatetime.date.fromgregorian(date=day).strftime("%Y/%m/%d")
    return f"{WEEKDAYS[day.weekday()]} {shamsi} ({day.isoformat()})"

def today_and_tomorrow():
    today = datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    return date_label(today), date_label(today + timedelta(days=1))

def next_days(count):
    today = datetime.now(ZoneInfo("Europe/Amsterdam")).date()
    return [date_label(today + timedelta(days=i)) for i in range(count)]