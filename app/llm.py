import os

from dotenv import load_dotenv

load_dotenv()

KEYS = {"groq": "GROQ_API_KEY", "gemini": "GOOGLE_API_KEY"}


def _model(provider: str, schema):
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.8-flash"),
            thinking_level="low", timeout=90, max_retries=1)
        return llm.with_structured_output(schema, method="json_schema")

    from langchain_groq import ChatGroq

    llm = ChatGroq(
        model=os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        reasoning_effort="low", temperature=0.3, timeout=60, max_retries=1)
    return llm.with_structured_output(schema, method="json_schema", strict=True)


def get_structured_llm(schema):
    """مدل اصلی، و اگر خطا داد مدل دوم (اگر کلیدش موجود باشد)."""
    first = os.getenv("LLM_PROVIDER", "groq")
    second = "groq" if first == "gemini" else "gemini"
    llm = _model(first, schema)
    if os.getenv(KEYS[second]):
        llm = llm.with_fallbacks([_model(second, schema)])
    return llm
