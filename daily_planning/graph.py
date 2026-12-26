from langgraph.graph import StateGraph, START, END
from daily_planning.nodes import make_plan
from daily_planning.state import PlannerState

def build_planner_graph():
    builder = StateGraph(PlannerState)
    builder.add_node("make_plan", make_plan)
    builder.add_edge(START, "make_plan")
    builder.add_edge("make_plan", END)
    return builder.compile()