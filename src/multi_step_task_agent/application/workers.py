"""Bounded dispatch from planned tasks to explicitly registered workers."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence

from multi_step_task_agent.application.contracts import TaskExecutor, Worker
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task


class BoundedWorkerExecutor:
    """Route typed tasks to registered workers and cap total worker delegations."""

    def __init__(
        self,
        workers: Sequence[Worker],
        fallback: TaskExecutor,
        *,
        max_delegations: int = 10,
    ) -> None:
        if max_delegations < 0:
            raise ValueError("max_delegations must be non-negative")
        by_type: dict[str, Worker] = {}
        names: set[str] = set()
        for worker in workers:
            if worker.name in names:
                raise ValueError(f"duplicate worker name: {worker.name}")
            names.add(worker.name)
            for task_type in worker.supported_task_types:
                normalized = task_type.strip().casefold()
                if not normalized:
                    raise ValueError("worker task types must be non-empty")
                if normalized in by_type:
                    raise ValueError(f"task type has multiple workers: {task_type}")
                by_type[normalized] = worker
        self._workers_by_type = by_type
        self._fallback = fallback
        self._max_delegations = max_delegations
        self._delegations = 0
        self._lock = asyncio.Lock()

    @property
    def delegation_count(self) -> int:
        """Number of worker assignments reserved so far."""

        return self._delegations

    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        task_type = task.metadata.get("task_type", "").strip().casefold()
        worker = self._workers_by_type.get(task_type)
        if worker is None:
            return await self._fallback.execute_task(task, context)

        async with self._lock:
            if self._delegations >= self._max_delegations:
                return ExecutionResult(
                    task_id=task.id,
                    status=ExecutionStatus.FAILED,
                    error="worker delegation limit reached",
                )
            self._delegations += 1

        try:
            result = await worker.run(task, context)
        except Exception as exc:  # noqa: BLE001 - convert worker failure to a task outcome
            return ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.FAILED,
                error=f"worker execution failed: {type(exc).__name__}",
            )
        if result.task_id != task.id:
            return ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.FAILED,
                error="worker returned a result for a different task",
            )
        return result
