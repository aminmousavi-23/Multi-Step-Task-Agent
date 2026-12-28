import asyncio

from multi_step_task_agent.application.workers import BoundedWorkerExecutor
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task


class FallbackExecutor:
    async def execute_task(self, task, context):
        return ExecutionResult(task_id=task.id, status=ExecutionStatus.SUCCEEDED, output="fallback")


class ResearchWorker:
    name = "research"
    supported_task_types = ("research",)

    def __init__(self):
        self.calls = 0

    async def run(self, task, context):
        self.calls += 1
        return ExecutionResult(
            task_id=task.id, status=ExecutionStatus.SUCCEEDED, output="researched"
        )


def test_bounded_worker_executor_routes_typed_task_and_uses_fallback() -> None:
    worker = ResearchWorker()
    executor = BoundedWorkerExecutor([worker], FallbackExecutor(), max_delegations=1)

    delegated = asyncio.run(
        executor.execute_task(
            Task(
                id="1",
                title="Research",
                description="Find facts",
                metadata={"task_type": "research"},
            ),
            {},
        )
    )
    fallback = asyncio.run(
        executor.execute_task(Task(id="2", title="Write", description="Draft text"), {})
    )

    assert delegated.output == "researched"
    assert fallback.output == "fallback"
    assert worker.calls == 1
    assert executor.delegation_count == 1


def test_bounded_worker_executor_stops_at_delegation_limit() -> None:
    worker = ResearchWorker()
    executor = BoundedWorkerExecutor([worker], FallbackExecutor(), max_delegations=0)

    result = asyncio.run(
        executor.execute_task(
            Task(
                id="1",
                title="Research",
                description="Find facts",
                metadata={"task_type": "research"},
            ),
            {},
        )
    )

    assert result.status == ExecutionStatus.FAILED
    assert result.error == "worker delegation limit reached"
    assert worker.calls == 0
