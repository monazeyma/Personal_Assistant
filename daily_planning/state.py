from typing import TypedDict


class PlannerState(TypedDict, total=False):
    name: str
    day_infos: list[dict[str, str]]
    day_tasks: list[str]
    general_tasks: str
    existing: list[str]
    existing_ranges: list[list[tuple[int, int]]]
    days: list[dict]
    validation_errors: list[str]
    retry_count: int
    is_valid: bool
