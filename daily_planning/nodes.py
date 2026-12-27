from app.dates import next_day_infos
from app.llm import get_structured_llm
from daily_planning.prompts import SYSTEM_PROMPT
from daily_planning.schemas import Plan
from daily_planning.state import PlannerState
from free_time.logic import clock, has_reversed_range, normalize_time_range, parse_range

MAX_RETRIES = 3


def make_plan(state: PlannerState):
    day_tasks = state.get("day_tasks", [])
    day_infos = state.get("day_infos") or next_day_infos(len(day_tasks))
    existing = state.get("existing") or [""] * len(day_infos)
    general_tasks = (state.get("general_tasks") or "").strip()

    lines = [f"تعداد روزها: {len(day_infos)}"]
    if general_tasks:
        lines.append("کارهای کلی (باید به‌شکل متعادل بین روزها تقسیم شوند):")
        lines.append(general_tasks)

    for idx, info in enumerate(day_infos):
        tasks = day_tasks[idx] if idx < len(day_tasks) else ""
        old = existing[idx] if idx < len(existing) else ""
        lines.append(f"{info['label']}: کارهای جدید: {tasks.strip() or 'ندارد'}")
        lines.append(f"  از قبل ثبت شده: {old.strip() or 'ندارد'}")

    errors = state.get("validation_errors") or []
    if errors:
        lines.append("")
        lines.append("خطاهای برنامه قبلی که حتماً باید اصلاح شوند:")
        for err in errors:
            lines.append(f"- {err}")

    llm = get_structured_llm(Plan)
    result = llm.invoke([("system", SYSTEM_PROMPT), ("human", "\n".join(lines))])

    days = []
    for idx, day in enumerate(result.days):
        if idx < len(day_infos):
            iso = day_infos[idx]["iso"]
            label = day_infos[idx]["label"]
        else:
            iso = ""
            label = f"روز اضافی {idx + 1}"
        items = [
            {"time": normalize_time_range(item.time), "task": item.task.strip()}
            for item in day.items
        ]
        days.append({"iso": iso, "date": label, "items": items})

    return {
        "day_infos": day_infos,
        "days": days,
        "retry_count": state.get("retry_count", 0) + 1,
    }


def validate_plan(state: PlannerState):
    day_infos = state.get("day_infos") or []
    days = state.get("days") or []
    existing_ranges = state.get("existing_ranges") or []
    errors: list[str] = []

    if len(days) != len(day_infos):
        errors.append(f"تعداد روزهای خروجی ({len(days)}) باید دقیقاً برابر {len(day_infos)} باشد.")

    has_input = bool((state.get("general_tasks") or "").strip()) or any(
        (t or "").strip() for t in state.get("day_tasks", [])
    )
    total_items = sum(len(day.get("items", [])) for day in days)
    if has_input and total_items == 0:
        errors.append("برنامه نباید کاملاً خالی باشد؛ حداقل یک فعالیت باید زمان‌بندی شود.")

    for idx, day in enumerate(days):
        label = day.get("date") or f"روز {idx + 1}"
        parsed_items = []
        for item in day.get("items", []):
            task = (item.get("task") or "").strip()
            time_str = (item.get("time") or "").strip()
            if not task:
                errors.append(f"در «{label}» یک فعالیت بدون عنوان وجود دارد.")
                continue
            if has_reversed_range(time_str):
                errors.append(
                    f"در «{label}» ساعت فعالیت «{task}» ({time_str}) نامعتبر است؛ پایان باید بعد از شروع باشد."
                )
                continue
            parsed = parse_range(time_str)
            if parsed is None or parsed[0] >= parsed[1]:
                errors.append(
                    f"در «{label}» فرمت ساعت فعالیت «{task}» ({time_str}) نامعتبر است؛ از HH:MM - HH:MM استفاده کن."
                )
                continue
            parsed_items.append((parsed[0], parsed[1], task, time_str))

        parsed_items.sort(key=lambda x: (x[0], x[1]))
        prev_end = -1
        prev_task = ""
        for start, end, task, time_str in parsed_items:
            if prev_end > start:
                errors.append(
                    f"در «{label}» بین «{prev_task}» و «{task}» ({time_str}) تداخل زمانی وجود دارد."
                )
            if end > prev_end:
                prev_end = end
                prev_task = task

        day_existing = existing_ranges[idx] if idx < len(existing_ranges) else []
        for start, end, task, time_str in parsed_items:
            for ex_start, ex_end in day_existing:
                if start < ex_end and ex_start < end:
                    errors.append(
                        f"در «{label}» فعالیت «{task}» ({time_str}) با کار از قبل ثبت‌شده "
                        f"({clock(ex_start)} - {clock(ex_end)}) تداخل دارد."
                    )

    return {"validation_errors": errors, "is_valid": len(errors) == 0}


def should_retry(state: PlannerState) -> str:
    if state.get("is_valid") or state.get("retry_count", 0) >= MAX_RETRIES:
        return "end"
    return "retry"
