"""Provider-agnostic application protocols."""

from __future__ import annotations

from collections.abc import Awaitable, Mapping, Sequence
from typing import Protocol, runtime_checkable

from multi_step_task_agent.domain.models import ExecutionResult, Plan, Task


@runtime_checkable
class PlanGenerator(Protocol):
    """Create a validated plan from a business goal."""

    async def generate_plan(self, goal: str) -> Plan:
        """Interpret ``goal`` and return a validated plan."""


@runtime_checkable
class TaskExecutor(Protocol):
    """Execute one task without owning workflow orchestration."""

    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        """Execute ``task`` using completed prerequisite results in ``context``."""


@runtime_checkable
class ResultEvaluator(Protocol):
    """Assess whether a task result is acceptable for the workflow."""

    async def evaluate_result(self, task: Task, result: ExecutionResult) -> bool:
        """Return whether ``result`` satisfies the task's completion criteria."""


class Worker(Protocol):
    """Optional specialized worker contract for later orchestration milestones."""

    name: str
    supported_task_types: Sequence[str]

    async def run(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        """Run a task assigned by an orchestrator."""
