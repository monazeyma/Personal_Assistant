import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
KEYS = {"groq": "GROQ_API_KEY", "gemini": "GOOGLE_API_KEY"}


def _get_key(provider: str) -> str:
    env_name = KEYS.get(provider, KEYS["groq"])
    return (os.getenv(env_name) or "").strip()


def _require_key(provider: str) -> str:
    key = _get_key(provider)
    if not key:
        env_name = KEYS.get(provider, KEYS["groq"])
        raise RuntimeError(f"کلید {env_name} در فایل .env تنظیم نشده است.")
    return key


def get_llm():
    from langchain_groq import ChatGroq

    model = (os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    return ChatGroq(
        model=model,
        api_key=_require_key("groq"),
        temperature=0.3,
    )


def _model(provider: str, schema):
    if provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI

        model = (os.getenv("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
        llm = ChatGoogleGenerativeAI(
            model=model,
            google_api_key=_require_key("gemini"),
            thinking_level="low",
            timeout=90,
            max_retries=1,
        )
        return llm.with_structured_output(schema, method="json_schema")

    from langchain_groq import ChatGroq

    model = (os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip() or DEFAULT_GROQ_MODEL
    llm = ChatGroq(
        model=model,
        api_key=_require_key("groq"),
        reasoning_effort="low",
        temperature=0.3,
        timeout=60,
        max_retries=1,
    )
    return llm.with_structured_output(schema, method="json_schema", strict=True)


def get_structured_llm(schema):
    """مدل اصلی، و اگر خطا داد مدل دوم (اگر کلید و پکیجش موجود باشد)."""
    first = (os.getenv("LLM_PROVIDER") or "groq").strip().lower()
    if first not in KEYS:
        first = "groq"
    second = "groq" if first == "gemini" else "gemini"

    # اگر کلید مدل اول نیست ولی کلید دوم موجود است، از مدل دوم شروع کن
    if not _get_key(first) and _get_key(second):
        first, second = second, first

    llm = _model(first, schema)
    if _get_key(second):
        try:
            fallback = _model(second, schema)
            llm = llm.with_fallbacks([fallback])
        except ImportError:
            pass
    return llm
