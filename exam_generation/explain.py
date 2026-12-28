"""توضیح کامل و مرحله‌به‌مرحله‌ی یک سؤال."""
import json

from pydantic import BaseModel, ConfigDict

from app.llm import get_structured_llm


class Explanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str


PROMPT = """تو یک استاد باحوصله هستی. این سؤال را برای دانشجو کامل توضیح بده.
ترتیب:
۱) مفهوم پایه‌ای که باید بداند، به زبان ساده
۲) حل مرحله‌به‌مرحله، با دلیلِ هر مرحله
۳) اگر تستی است: چرا هر گزینه‌ی دیگر غلط است
۴) یک مثال تازه
۵) اشتباه رایج و جمع‌بندی
متن ساده و بدون علامت‌های Markdown بنویس؛ کد را بین ``` بگذار.
اگر «منبع» داده شده، بر اساس آن توضیح بده و هر چیزی را که در منبع نیست
با «(از دانش عمومی)» مشخص کن. منبع یا نقل‌قول نساز.
اگر جواب داده‌شده غلط است، صریح بگو."""


def explain(question: dict, pages: list) -> str:
    source = "\n".join(text for n, text in pages
                       if not question["source_page"] or n == question["source_page"])[:6000]
    user = f"سؤال: {json.dumps(question, ensure_ascii=False)}\nمنبع:\n{source or 'ندارد'}"
    return get_structured_llm(Explanation).invoke([("system", PROMPT), ("human", user)]).text
