from typing import TypedDict


class PlannerState(TypedDict):
    name: str
    day_tasks: list[str]
    general_tasks: str
    days: list[dict]

    study_minutes_by_day: list[int]
    validation_errors: list[str]
    retry_count: int
    is_valid: bool
    existing: list[str]    