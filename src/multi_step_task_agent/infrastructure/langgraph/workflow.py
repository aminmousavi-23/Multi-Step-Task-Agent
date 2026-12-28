"""LangGraph workflow integrating planning and bounded task execution."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from multi_step_task_agent.application.contracts import PlanGenerator, TaskExecutor
from multi_step_task_agent.application.execution import (
    ExecutionLimits,
    ParallelWorkflow,
    SequentialWorkflow,
)
from multi_step_task_agent.domain.models import ExecutionResult, Plan


class TaskAgentGraphState(TypedDict, total=False):
    goal: str
    plan: Plan
    results: dict[str, ExecutionResult]
    steps: int
    error: str
    complete: bool


def build_task_agent_graph(
    planner: PlanGenerator,
    executor: TaskExecutor,
    *,
    limits: ExecutionLimits | None = None,
    parallel: bool = True,
):
    """Build and compile the planning and execution StateGraph."""

    active_limits = limits or ExecutionLimits()

    async def plan_node(state: TaskAgentGraphState) -> dict[str, Any]:
        try:
            plan = await planner.generate_plan(state["goal"])
        except Exception as exc:  # noqa: BLE001
            return {"error": f"planning error: {exc}", "complete": True}
        return {"plan": plan, "error": ""}

    async def execute_node(state: TaskAgentGraphState) -> dict[str, Any]:
        workflow = (
            ParallelWorkflow(executor, active_limits)
            if parallel
            else SequentialWorkflow(executor, active_limits)
        )
        try:
            execution_state = await workflow.run(state["plan"])
        except Exception as exc:  # noqa: BLE001
            return {"error": f"execution error: {exc}", "complete": True}
        return {
            "results": execution_state.results,
            "steps": execution_state.steps,
            "complete": execution_state.complete,
            "error": "",
        }

    def route_after_planning(state: TaskAgentGraphState) -> Literal["execute", "end"]:
        return "execute" if state.get("plan") and not state.get("error") else "end"

    builder = StateGraph(TaskAgentGraphState)
    builder.add_node("plan", plan_node)
    builder.add_node("execute", execute_node)
    builder.add_edge(START, "plan")
    builder.add_conditional_edges("plan", route_after_planning, {"execute": "execute", "end": END})
    builder.add_edge("execute", END)
    return builder.compile()
