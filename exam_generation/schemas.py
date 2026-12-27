from typing import Literal

from pydantic import BaseModel, ConfigDict


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["تستی", "تشریحی"]
    difficulty: Literal["آسان", "متوسط", "سخت"]
    text: str
    options: list[str]      # تستی: چهار گزینه / تشریحی: خالی
    correct_index: int      # تستی: 0 تا 3 / تشریحی: -1
    answer: str             # توضیح جواب یا پاسخ نمونه
    points: float           # بارم
    source_page: int        # اگر منبع فایل نیست: 0
    source_quote: str       # جمله‌ی عیناً از متن، وگرنه خالی


class Exam(BaseModel):
    model_config = ConfigDict(extra="forbid")
    questions: list[Question]


class Revision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reply: str                  # جواب کوتاه به کاربر
    changed: bool               # آیا سؤال‌ها تغییر کردند؟
    questions: list[Question]   # اگر changed: کل لیست جدید، وگرنه خالی
    preference: str             # سلیقه‌ی ماندگار کاربر، وگرنه خالی
