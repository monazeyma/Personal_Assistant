from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.dates import next_days
from free_time.logic import free_slots, parse_range
from my_plan.store import get_tasks


class FreeTimeState(TypedDict):
    user_id: int
    days_count: int
    day_start: int
    day_end: int
    busy: list
    result: list


def load_busy(state: FreeTimeState):
    """نود ۱: کارهای ثبت‌شده‌ی هر روز را می‌خواند."""
    tasks = get_tasks(state["user_id"])
    busy = []
    for label in next_days(state["days_count"]):
        iso = label[-11:-1]
        ranges = [parse_range(t["time"]) for t in tasks if t["day"] == iso]
        unknown = [t["task"] for t in tasks if t["day"] == iso and not parse_range(t["time"])]
        busy.append({"label": label, "ranges": [r for r in ranges if r], "unknown": unknown})
    return {"busy": busy}


def find_free(state: FreeTimeState):
    """نود ۲: فاصله‌ی بین کارها را حساب می‌کند."""
    result = [
        {"label": day["label"], "unknown": day["unknown"],
         "free": free_slots(day["ranges"], state["day_start"], state["day_end"])}
        for day in state["busy"]
    ]
    return {"result": result}


def build_free_time_graph():
    builder = StateGraph(FreeTimeState)
    builder.add_node("load_busy", load_busy)
    builder.add_node("find_free", find_free)
    builder.add_edge(START, "load_busy")
    builder.add_edge("load_busy", "find_free")
    builder.add_edge("find_free", END)
    return builder.compile()
