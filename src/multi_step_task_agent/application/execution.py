"""Bounded sequential workflow execution with explicit state transitions."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from multi_step_task_agent.application.contracts import TaskExecutor
from multi_step_task_agent.domain.models import (
    ExecutionResult,
    ExecutionStatus,
    Plan,
    Task,
)


class WorkflowError(RuntimeError):
    """Raised when a workflow cannot make a valid state transition."""


class FailurePolicy(StrEnum):
    CONTINUE_INDEPENDENT = "continue_independent"
    STOP = "stop"


class ExecutionLimits(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    max_steps: int = Field(default=100, ge=1, le=10_000)
    max_concurrency: int = Field(default=4, ge=1, le=100)
    failure_policy: FailurePolicy = FailurePolicy.CONTINUE_INDEPENDENT


class ExecutionState(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    plan: Plan
    results: dict[str, ExecutionResult] = Field(default_factory=dict)
    steps: int = 0
    complete: bool = False


class SequentialWorkflow:
    """Execute dependency-ready tasks one at a time through a task executor."""

    def __init__(
        self,
        executor: TaskExecutor,
        limits: ExecutionLimits | None = None,
    ) -> None:
        self.executor = executor
        self.limits = limits or ExecutionLimits()

    async def run(self, plan: Plan) -> ExecutionState:
        state = ExecutionState(plan=plan)
        task_map = {task.id: task for task in plan.tasks}
        while len(state.results) < len(task_map):
            if state.steps >= self.limits.max_steps:
                raise WorkflowError(
                    f"workflow exceeded maximum steps of {self.limits.max_steps}",
                )
            ready = self._next_ready_tasks(task_map, state.results)
            if not ready:
                pending = set(task_map) - set(state.results)
                raise WorkflowError(
                    f"workflow is deadlocked; pending tasks: {sorted(pending)}",
                )
            task = ready[0]
            context = {dependency: state.results[dependency] for dependency in
                task.dependencies}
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
                result = await self._execute(task, context)
            state.results[task.id] = result
            state.steps += 1
            if (result.status == ExecutionStatus.FAILED and self.limits.failure_policy
                    == FailurePolicy.STOP):
                self._block_remaining(task_map, state.results)
                break
        state.complete = len(state.results) == len(task_map)
        return state

    @staticmethod
    def _next_ready_tasks(
        task_map: Mapping[str, Task],
        results: Mapping[str, ExecutionResult],
    ) -> list[Task]:
        return sorted(
            (task for task in task_map.values() if task.id not in results and all(
                dependency in results for dependency in task.dependencies
            )),
            key=lambda task: task.id,
        )

    async def _execute(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        try:
            result = await self.executor.execute_task(task, context)
        except Exception as exc:  # noqa: BLE001
            return ExecutionResult(
                task_id=task.id,
                status=ExecutionStatus.FAILED,
                error=f"executor error: {exc}",
            )
        if result.task_id != task.id:
            raise WorkflowError(
                f"executor returned result for '{result.task_id}' while running '"
                f"{task.id}'",
            )
        return result

    @staticmethod
    def _block_remaining(
        task_map: Mapping[str, Task],
        results: dict[str, ExecutionResult],
    ) -> None:
        for task_id in task_map:
            if task_id not in results:
                results[task_id] = ExecutionResult(
                    task_id=task_id,
                    status=ExecutionStatus.BLOCKED,
                    error="workflow stopped after a task failure",
                )


class ParallelWorkflow(SequentialWorkflow):
    """Execute ready tasks concurrently within the configured limit."""

    async def run(self, plan: Plan) -> ExecutionState:
        state = ExecutionState(plan=plan)
        task_map = {task.id: task for task in plan.tasks}
        while len(state.results) < len(task_map):
            if state.steps >= self.limits.max_steps:
                raise WorkflowError(f"workflow exceeded maximum steps of {self.limits.max_steps}")
            ready = self._next_ready_tasks(task_map, state.results)
            if not ready:
                pending = set(task_map) - set(state.results)
                raise WorkflowError(f"workflow is deadlocked; pending tasks: {sorted(pending)}")
            batch = ready[: self.limits.max_concurrency]

            async def run_one(task: Task) -> ExecutionResult:
                context = {
                    dependency: state.results[dependency]
                    for dependency in task.dependencies
                }
                if any(
                    result.status in {ExecutionStatus.FAILED, ExecutionStatus.BLOCKED}
                    for result in context.values()
                ):
                    return ExecutionResult(
                        task_id=task.id,
                        status=ExecutionStatus.BLOCKED,
                        error="a prerequisite task did not succeed",
                    )
                return await self._execute(task, context)

            batch_results = await asyncio.gather(*(run_one(task) for task in batch))
            for result in batch_results:
                state.results[result.task_id] = result
            state.steps += len(batch_results)
            if self.limits.failure_policy == FailurePolicy.STOP and any(
                result.status == ExecutionStatus.FAILED for result in batch_results
            ):
                self._block_remaining(task_map, state.results)
                break
        state.complete = len(state.results) == len(task_map)
        return state
