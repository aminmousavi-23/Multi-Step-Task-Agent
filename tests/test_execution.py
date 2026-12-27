import asyncio

import pytest

from multi_step_task_agent.application.execution import (
    ExecutionLimits,
    FailurePolicy,
    SequentialWorkflow,
    WorkflowError,
)
from multi_step_task_agent.domain.models import (
    ExecutionResult,
    ExecutionStatus,
    Plan,
    Task,
)


class FakeExecutor:
    def __init__(self, failures: set[str] | None = None) -> None:
        self.failures = failures or set()
        self.calls: list[str] = []

    async def execute_task(
        self,
        task: Task,
        context: dict[str, ExecutionResult],
    ) -> ExecutionResult:
        self.calls.append(task.id)
        if task.id in self.failures:
            return ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.FAILED,
                error="failed",
            )
        return ExecutionResult(
            task_id=task.id,
            status=ExecutionStatus.SUCCEEDED,
            output=task.id,
        )


def workflow_plan() -> Plan:
    return Plan(
        goal="workflow", tasks=(
            Task(id="a", title="A", description="A"),
            Task(id="b", title="B", description="B", dependencies=("a",)),
            Task(id="c", title="C", description="C"),
            Task(id="d", title="D", description="D", dependencies=("b", "c")),
        ),
    )


def test_workflow_respects_dependencies() -> None:
    executor = FakeExecutor()
    state = asyncio.run(SequentialWorkflow(executor).run(workflow_plan()))
    assert executor.calls == ["a", "b", "c", "d"]
    assert all(
        result.status == ExecutionStatus.SUCCEEDED for result in state.results.values()
    )
    assert state.complete is True


def test_failed_prerequisite_blocks_dependents_but_allows_independent_work() -> None:
    executor = FakeExecutor({"a"})
    state = asyncio.run(SequentialWorkflow(executor).run(workflow_plan()))
    assert executor.calls == ["a", "c"]
    assert state.results["b"].status == ExecutionStatus.BLOCKED
    assert state.results["d"].status == ExecutionStatus.BLOCKED
    assert state.results["c"].status == ExecutionStatus.SUCCEEDED


def test_stop_policy_blocks_unstarted_tasks_after_failure() -> None:
    executor = FakeExecutor({"a"})
    state = asyncio.run(
        SequentialWorkflow(
            executor,
            ExecutionLimits(failure_policy=FailurePolicy.STOP),
        ).run(workflow_plan()),
    )
    assert executor.calls == ["a"]
    assert all(
        result.status in {ExecutionStatus.FAILED, ExecutionStatus.BLOCKED} for result in
        state.results.values()
    )


def test_workflow_enforces_step_limit() -> None:
    with pytest.raises(WorkflowError, match="maximum steps"):
        asyncio.run(
            SequentialWorkflow(FakeExecutor(), ExecutionLimits(max_steps=1)).run(
                workflow_plan(),
            ),
        )
