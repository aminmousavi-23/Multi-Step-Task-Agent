"""LangGraph DAG with bounded task fan-out and result fan-in."""

from __future__ import annotations

import operator
from collections.abc import Mapping
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from multi_step_task_agent.application.contracts import PlanGenerator, TaskExecutor
from multi_step_task_agent.application.execution import ExecutionLimits, FailurePolicy
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Plan, Task


def _merge_results(
    current: dict[str, ExecutionResult] | None,
    update: dict[str, ExecutionResult],
) -> dict[str, ExecutionResult]:
    """Merge independent worker results into shared graph state."""

    merged = dict(current or {})
    overlap = merged.keys() & update.keys()
    if overlap:
        raise ValueError(f"duplicate task result updates: {sorted(overlap)}")
    merged.update(update)
    return merged


class TaskAgentGraphState(TypedDict, total=False):
    goal: str
    plan: Plan
    results: Annotated[dict[str, ExecutionResult], _merge_results]
    steps: Annotated[int, operator.add]
    error: str
    complete: bool


class TaskExecutionInput(TypedDict):
    task: Task
    context: Mapping[str, ExecutionResult]


def build_task_agent_graph(
    planner: PlanGenerator,
    executor: TaskExecutor,
    *,
    limits: ExecutionLimits | None = None,
    parallel: bool = True,
):
    """Build a graph that schedules dependency-ready tasks through bounded ``Send`` fan-out."""

    active_limits = limits or ExecutionLimits()

    async def plan_node(state: TaskAgentGraphState) -> dict[str, Any]:
        try:
            plan = await planner.generate_plan(state["goal"])
        except Exception as exc:  # noqa: BLE001
            return {"error": f"planning error: {exc}", "complete": True}
        return {"plan": plan, "error": "", "results": {}, "steps": 0}

    def route_after_planning(
        state: TaskAgentGraphState,
    ) -> Literal["dispatch", "end"]:
        return "dispatch" if state.get("plan") and not state.get("error") else "end"

    def dispatch_tasks(state: TaskAgentGraphState) -> str | list[Send]:
        plan = state["plan"]
        results = state.get("results", {})
        task_map = {task.id: task for task in plan.tasks}
        pending = [task for task in plan.tasks if task.id not in results]

        if (
            active_limits.failure_policy == FailurePolicy.STOP
            and any(result.status == ExecutionStatus.FAILED for result in results.values())
        ):
            return "stop"
        if not pending:
            return "finish"
        if state.get("steps", 0) >= active_limits.max_steps:
            return "limit"

        ready = sorted(
            (
                task
                for task in pending
                if all(dependency in results for dependency in task.dependencies)
            ),
            key=lambda task: task.id,
        )
        if not ready:
            return "deadlock"

        capacity = active_limits.max_concurrency if parallel else 1
        remaining_steps = active_limits.max_steps - state.get("steps", 0)
        batch = ready[: min(capacity, remaining_steps)]
        sends = []
        for task in batch:
            context = {dependency: results[dependency] for dependency in task.dependencies}
            sends.append(Send("execute_task", {"task": task_map[task.id], "context": context}))
        return sends

    async def execute_task_node(payload: TaskExecutionInput) -> dict[str, Any]:
        task = payload["task"]
        context = payload["context"]
        if any(
            result.status in {ExecutionStatus.FAILED, ExecutionStatus.BLOCKED}
            for result in context.values()
        ):
            result = ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.BLOCKED,
                error="a prerequisite task did not succeed",
            )
        else:
            try:
                result = await executor.execute_task(task, context)
            except Exception as exc:  # noqa: BLE001
                result = ExecutionResult(
                    task_id=task.id,
                    status=ExecutionStatus.FAILED,
                    error=f"executor error: {type(exc).__name__}",
                )
            if result.task_id != task.id:
                result = ExecutionResult(
                    task_id=task.id,
                    status=ExecutionStatus.FAILED,
                    error="executor returned a result for a different task",
                )
        return {"results": {task.id: result}, "steps": 1}

    def pending_as_blocked(state: TaskAgentGraphState, reason: str) -> dict[str, Any]:
        plan = state["plan"]
        results = state.get("results", {})
        blocked = {
            task.id: ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.BLOCKED,
                error=reason,
            )
            for task in plan.tasks
            if task.id not in results
        }
        return {"results": blocked, "complete": True}

    def finish_node(state: TaskAgentGraphState) -> dict[str, Any]:
        return {"complete": len(state.get("results", {})) == len(state["plan"].tasks)}

    def stop_node(state: TaskAgentGraphState) -> dict[str, Any]:
        return pending_as_blocked(state, "workflow stopped after a task failure")

    def limit_node(state: TaskAgentGraphState) -> dict[str, Any]:
        patch = pending_as_blocked(state, "workflow exceeded its maximum step limit")
        patch["error"] = f"execution error: maximum steps of {active_limits.max_steps} reached"
        return patch

    def deadlock_node(state: TaskAgentGraphState) -> dict[str, Any]:
        return {
            "error": "execution error: workflow is deadlocked; no pending task is dependency-ready",
            "complete": True,
        }

    builder = StateGraph(TaskAgentGraphState)
    builder.add_node("plan", plan_node)
    builder.add_node("dispatch", lambda _state: {})
    builder.add_node("execute_task", execute_task_node)
    builder.add_node("finish", finish_node)
    builder.add_node("stop", stop_node)
    builder.add_node("limit", limit_node)
    builder.add_node("deadlock", deadlock_node)
    builder.add_edge(START, "plan")
    builder.add_conditional_edges(
        "plan",
        route_after_planning,
        {"dispatch": "dispatch", "end": END},
    )
    builder.add_conditional_edges("dispatch", dispatch_tasks)
    builder.add_edge("execute_task", "dispatch")
    for terminal in ("finish", "stop", "limit", "deadlock"):
        builder.add_edge(terminal, END)
    return builder.compile()
