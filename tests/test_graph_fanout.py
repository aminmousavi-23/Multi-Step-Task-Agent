"""Tests for LangGraph task fan-out, fan-in, and runtime bounds."""

import asyncio
from collections.abc import Mapping

from multi_step_task_agent.application.execution import ExecutionLimits, FailurePolicy
from multi_step_task_agent.domain.models import (
    ExecutionResult,
    ExecutionStatus,
    Plan,
    Task,
)
from multi_step_task_agent.infrastructure.langgraph.workflow import build_task_agent_graph


class StaticPlanner:
    def __init__(self, plan: Plan) -> None:
        self.plan = plan

    async def generate_plan(self, goal: str) -> Plan:
        return self.plan


class DelayedExecutor:
    def __init__(self, failing: set[str] | None = None) -> None:
        self.failing = failing or set()
        self.active = 0
        self.max_active = 0
        self.contexts: dict[str, Mapping[str, ExecutionResult]] = {}

    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        self.contexts[task.id] = dict(context)
        await asyncio.sleep(0.01)
        self.active -= 1
        if task.id in self.failing:
            return ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.FAILED,
                error="planned failure",
            )
        return ExecutionResult(
            task_id=task.id,
            status=ExecutionStatus.SUCCEEDED,
            output=f"done:{task.id}",
        )


def test_graph_fans_out_independent_tasks_within_concurrency_limit() -> None:
    plan = Plan(
        goal="Independent tasks",
        tasks=tuple(
            Task(id=task_id, title=task_id, description=task_id)
            for task_id in ("a", "b", "c")
        ),
    )
    executor = DelayedExecutor()
    graph = build_task_agent_graph(
        StaticPlanner(plan),
        executor,
        limits=ExecutionLimits(max_concurrency=2),
    )

    result = asyncio.run(graph.ainvoke({"goal": plan.goal}))

    assert result["complete"] is True
    assert result["steps"] == 3
    assert set(result["results"]) == {"a", "b", "c"}
    assert executor.max_active == 2


def test_graph_fans_in_prerequisite_results_before_dependent_task() -> None:
    plan = Plan(
        goal="Join prerequisite work",
        tasks=(
            Task(id="a", title="A", description="A"),
            Task(id="b", title="B", description="B"),
            Task(id="c", title="C", description="C", dependencies=("a", "b")),
        ),
    )
    executor = DelayedExecutor()
    graph = build_task_agent_graph(
        StaticPlanner(plan),
        executor,
        limits=ExecutionLimits(max_concurrency=2),
    )

    result = asyncio.run(graph.ainvoke({"goal": plan.goal}))

    assert result["complete"] is True
    assert result["steps"] == 3
    assert set(executor.contexts["c"]) == {"a", "b"}
    assert result["results"]["c"].output == "done:c"


def test_graph_step_limit_blocks_remaining_tasks() -> None:
    plan = Plan(
        goal="Step limit",
        tasks=(
            Task(id="a", title="A", description="A"),
            Task(id="b", title="B", description="B"),
        ),
    )
    executor = DelayedExecutor()
    graph = build_task_agent_graph(
        StaticPlanner(plan),
        executor,
        limits=ExecutionLimits(max_steps=1, max_concurrency=2),
    )

    result = asyncio.run(graph.ainvoke({"goal": plan.goal}))

    assert result["complete"] is True
    assert result["steps"] == 1
    assert result["error"] == "execution error: maximum steps of 1 reached"
    assert result["results"]["a"].status == ExecutionStatus.SUCCEEDED
    assert result["results"]["b"].status == ExecutionStatus.BLOCKED
    assert executor.max_active == 1


def test_stop_failure_policy_blocks_tasks_after_current_parallel_wave() -> None:
    plan = Plan(
        goal="Stop after failure",
        tasks=tuple(
            Task(id=task_id, title=task_id, description=task_id)
            for task_id in ("a", "b", "c")
        ),
    )
    executor = DelayedExecutor(failing={"a"})
    graph = build_task_agent_graph(
        StaticPlanner(plan),
        executor,
        limits=ExecutionLimits(
            max_concurrency=2,
            failure_policy=FailurePolicy.STOP,
        ),
    )

    result = asyncio.run(graph.ainvoke({"goal": plan.goal}))

    assert result["complete"] is True
    assert result["steps"] == 2
    assert result["results"]["a"].status == ExecutionStatus.FAILED
    assert result["results"]["b"].status == ExecutionStatus.SUCCEEDED
    assert result["results"]["c"].status == ExecutionStatus.BLOCKED
    assert "c" not in executor.contexts
