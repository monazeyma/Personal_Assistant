import json
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.llm import get_structured_llm
from exam_generation.research import find_sources
from exam_generation.prompts import REVISE_PROMPT, SYSTEM_PROMPT
from exam_generation.schemas import Exam, Revision


class ExamState(TypedDict):
    topic: str
    reference: str      # اسم کتاب یا مقاله
    pages: list         # متن فایل
    kind: str
    difficulty: str
    count: int
    questions: list
    use_sources: bool
    sources: list
    preferences: list   # سلیقه‌های ذخیره‌شده‌ی کاربر
    chat: list          # گفت‌وگو: (نقش، متن)
    reply: str
    preference: str
    changed: bool


def _context(state: ExamState) -> list:
    lines = []
    if state["preferences"]:
        lines.append("سلیقه‌ی کاربر: " + "؛ ".join(state["preferences"]))
    if state["pages"]:
        lines.append("متن منبع:")
        lines += [f"[صفحه {n}]\n{text}" for n, text in state["pages"]]
    return lines


def research(state: ExamState):
    """نود صفر: اگر فایلی نیست، منبع واقعی پیدا می‌کند."""
    if state["pages"] or not state.get("use_sources"):
        return {}
    sources = find_sources(state["topic"], state["reference"])
    if not sources:
        raise ValueError("منبعی پیدا نشد. اینترنت را بررسی کن، فایل بده یا تیک منابع را بردار.")
    pages = [(n, f"{x['title']}\n{x['text']}") for n, x in enumerate(sources, 1)]
    return {"pages": pages, "sources": sources}


def generate(state: ExamState):
    """نود ۱: طراحی سؤال‌ها."""
    lines = [
        f"موضوع: {state['topic'] or 'از روی منبع'}",
        f"کتاب یا مقاله: {state['reference'] or 'نامشخص'}",
        f"تعداد: {state['count']}",
        f"نوع: {state['kind']} (ترکیبی یعنی هم تستی و هم تشریحی)",
        f"سختی: {state['difficulty']} (ترکیبی یعنی از هر سه سطح)",
    ]
    lines += _context(state)
    exam = get_structured_llm(Exam).invoke(
        [("system", SYSTEM_PROMPT), ("human", "\n".join(lines))])
    return {"questions": [q.model_dump() for q in exam.questions]}


def _clean(text: str) -> str:
    text = text.replace("ي", "ی").replace("ك", "ک")
    return re.sub(r"[\W_]+", "", text).lower()


def check(state: ExamState):
    """نود ۲: سؤال‌های خراب حذف و منبع‌ها با متن فایل تطبیق داده می‌شوند."""
    pages = {n: _clean(text) for n, text in state["pages"]}
    good = []
    for q in state["questions"]:
        if q["kind"] == "تستی":
            if len(set(q["options"])) != 4 or not 0 <= q["correct_index"] <= 3:
                continue
        if state["kind"] != "ترکیبی" and q["kind"] != state["kind"]:
            continue
        if state["difficulty"] != "ترکیبی":
            q["difficulty"] = state["difficulty"]
        quote = _clean(q["source_quote"])
        q["verified"] = bool(quote) and quote in pages.get(q["source_page"], "")
        sources = state.get("sources") or []
        if 1 <= q["source_page"] <= len(sources):
            source = sources[q["source_page"] - 1]
            q.update(source_title=source["title"], source_url=source["url"])
        good.append(q)
    return {"questions": good[: state["count"]]}


def revise(state: ExamState):
    """نود گفت‌وگو: نظر کاربر را می‌فهمد و در صورت نیاز سؤال‌ها را اصلاح می‌کند."""
    old = [{k: v for k, v in q.items() if k not in ("verified", "explanation", "source_url", "source_title")} for q in state["questions"]]
    context = [f"موضوع: {state['topic']}", f"کتاب: {state['reference']}", *_context(state),
               "سؤال‌های فعلی:", json.dumps(old, ensure_ascii=False)]
    result = get_structured_llm(Revision).invoke(
        [("system", REVISE_PROMPT), ("human", "\n".join(context)), *state["chat"][-8:]])
    update = {"reply": result.reply, "preference": result.preference.strip(),
              "changed": result.changed and bool(result.questions)}
    if update["changed"]:
        update["questions"] = [q.model_dump() for q in result.questions]
        update.update(kind="ترکیبی", difficulty="ترکیبی", count=15)
    return update


def build_exam_graph():
    """اگر پیام گفت‌وگو داریم اصلاح، وگرنه طراحی؛ بعد بررسی."""
    builder = StateGraph(ExamState)
    builder.add_node("research", research)
    builder.add_node("generate", generate)
    builder.add_node("revise", revise)
    builder.add_node("check", check)
    builder.add_conditional_edges(
        START, lambda s: "revise" if s.get("chat") else "research", ["research", "revise"])
    builder.add_edge("research", "generate")
    builder.add_edge("generate", "check")
    builder.add_conditional_edges(
        "revise", lambda s: "check" if s["changed"] else END, ["check", END])
    builder.add_edge("check", END)
    return builder.compile()
