from app.dates import next_days
from app.llm import get_structured_llm
from daily_planning.prompts import SYSTEM_PROMPT
from daily_planning.schemas import Plan
from daily_planning.state import PlannerState


def make_plan(state: PlannerState):
    labels = next_days(len(state["day_tasks"]))

    lines = [f"تعداد روزها: {len(labels)}"]
    for label, tasks, old in zip(labels, state["day_tasks"], state["existing"]):
        lines.append(f"{label}: کارهای جدید: {tasks or 'ندارد'}")
        lines.append(f"  از قبل ثبت شده: {old or 'ندارد'}")

    llm = get_structured_llm(Plan)
    result = llm.invoke([("system", SYSTEM_PROMPT), ("human", "\n".join(lines))])

    if len(result.days) != len(labels):
        raise ValueError("تعداد روزها درست نبود، دوباره امتحان کن.")

    days = []
    for label, day in zip(labels, result.days):
        days.append({"date": label, "items": [i.model_dump() for i in day.items]})
    return {"days": days}