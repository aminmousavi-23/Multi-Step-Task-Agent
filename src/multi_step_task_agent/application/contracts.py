"""Provider-agnostic application protocols."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field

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


class ResultEvaluation(BaseModel):
    """Structured quality decision with explicit confidence and uncertainty."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    accepted: bool
    confidence: float = Field(ge=0, le=1)
    feedback: str | None = Field(default=None, max_length=2_000)
    uncertainty_notes: tuple[str, ...] = Field(default=(), max_length=20)


@runtime_checkable
class ResultEvaluator(Protocol):
    """Assess quality, confidence, and unresolved uncertainty for a task result."""

    async def evaluate_result(self, task: Task, result: ExecutionResult) -> ResultEvaluation:
        """Return a validated decision about the result."""


class TaskRefiner(Protocol):
    """Improve a task after its previous result failed evaluation."""

    async def refine_task(
        self,
        task: Task,
        result: ExecutionResult,
        evaluation: ResultEvaluation,
    ) -> Task:
        """Return a revised task while retaining its identity and dependencies."""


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
