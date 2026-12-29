import asyncio

from multi_step_task_agent.application.execution import ExecutionLimits, ParallelWorkflow
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Plan, Task


class DelayedExecutor:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.active = 0
        self.max_active = 0

    async def execute_task(
        self,
        task: Task,
        context: dict[str, ExecutionResult],
    ) -> ExecutionResult:
        self.calls.append(task.id)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0.01)
        self.active -= 1
        return ExecutionResult(task_id=task.id, status=ExecutionStatus.SUCCEEDED, output=task.id)


def test_parallel_workflow_runs_independent_tasks_concurrently() -> None:
    executor = DelayedExecutor()
    plan = Plan(
        goal="parallel",
        tasks=tuple(Task(id=i, title=i, description=i) for i in ("a", "b", "c")),
    )
    state = asyncio.run(ParallelWorkflow(executor, ExecutionLimits(max_concurrency=2)).run(plan))
    assert executor.max_active == 2
    assert executor.calls == ["a", "b", "c"]
    assert state.complete is True


def test_parallel_workflow_respects_dependency_barriers() -> None:
    executor = DelayedExecutor()
    plan = Plan(goal="parallel dependencies", tasks=(
        Task(id="a", title="a", description="a"),
        Task(id="b", title="b", description="b"),
        Task(id="c", title="c", description="c", dependencies=("a", "b")),
    ))
    state = asyncio.run(ParallelWorkflow(executor).run(plan))
    assert executor.calls[:2] == ["a", "b"]
    assert executor.calls[2] == "c"
    assert state.results["c"].status == ExecutionStatus.SUCCEEDED
