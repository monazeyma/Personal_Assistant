from langgraph.graph import END, START, StateGraph

from daily_planning.nodes import make_plan, should_retry, validate_plan
from daily_planning.state import PlannerState


def build_planner_graph():
    builder = StateGraph(PlannerState)
    builder.add_node("make_plan", make_plan)
    builder.add_node("validate_plan", validate_plan)
    builder.add_edge(START, "make_plan")
    builder.add_edge("make_plan", "validate_plan")
    builder.add_conditional_edges(
        "validate_plan",
        should_retry,
        {"retry": "make_plan", "end": END},
    )
    return builder.compile()
