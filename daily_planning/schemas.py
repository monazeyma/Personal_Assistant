from pydantic import BaseModel, ConfigDict


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    time: str
    task: str


class Day(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[Item]


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    days: list[Day]