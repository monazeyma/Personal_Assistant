import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


def _require_api_key() -> str:
    key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("کلید GROQ_API_KEY در فایل .env تنظیم نشده است.")
    return key


def _get_model() -> str:
    return (os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL


def get_llm():
    return ChatGroq(
        model=_get_model(),
        api_key=_require_api_key(),
        temperature=0.3,
    )


def get_structured_llm(schema):
    llm = ChatGroq(
        model=_get_model(),
        api_key=_require_api_key(),
        temperature=0,
        max_retries=2,
    )
    return llm.with_structured_output(schema, method="json_schema", strict=True)
