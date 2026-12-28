"""Bounded evaluation and refinement around task execution."""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, ConfigDict, Field

from multi_step_task_agent.application.contracts import (
    ResultEvaluation,
    ResultEvaluator,
    TaskExecutor,
    TaskRefiner,
)
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task


class EvaluationLimits(BaseModel):
    """Bounds applied to quality checks and task refinements."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    max_refinements: int = Field(default=1, ge=0, le=5)
    minimum_confidence: float = Field(default=0.75, ge=0, le=1)


class EvaluatedTaskExecutor:
    """Execute, evaluate, and optionally refine a task within a fixed attempt budget."""

    def __init__(
        self,
        executor: TaskExecutor,
        evaluator: ResultEvaluator,
        refiner: TaskRefiner | None = None,
        limits: EvaluationLimits | None = None,
    ) -> None:
        self.executor = executor
        self.evaluator = evaluator
        self.refiner = refiner
        self.limits = limits or EvaluationLimits()
        if self.limits.max_refinements and refiner is None:
            raise ValueError("a task refiner is required when max_refinements is greater than zero")

    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        current_task = task
        last_result: ExecutionResult | None = None
        last_evaluation: ResultEvaluation | None = None

        for attempt in range(self.limits.max_refinements + 1):
            try:
                result = await self.executor.execute_task(current_task, context)
            except Exception as exc:  # noqa: BLE001
                return _failure(task.id, f"task execution failed ({type(exc).__name__})")
            if result.task_id != task.id:
                return _failure(task.id, "task executor returned a result for a different task")
            if result.status != ExecutionStatus.SUCCEEDED:
                return result

            try:
                evaluation = ResultEvaluation.model_validate(
                    await self.evaluator.evaluate_result(current_task, result),
                )
            except Exception as exc:  # noqa: BLE001
                return _failure(
                    task.id,
                    f"result evaluation failed ({type(exc).__name__})",
                    result.output,
                )

            if _is_acceptable(evaluation, self.limits.minimum_confidence):
                return result

            last_result, last_evaluation = result, evaluation
            if attempt == self.limits.max_refinements:
                break

            assert self.refiner is not None
            try:
                refined = await self.refiner.refine_task(current_task, result, evaluation)
                refined = Task.model_validate(refined)
            except Exception as exc:  # noqa: BLE001
                return _failure(
                    task.id,
                    f"task refinement failed ({type(exc).__name__})",
                    result.output,
                )
            if (
                refined.id != task.id
                or refined.dependencies != task.dependencies
                or refined.status != task.status
                or refined.metadata != task.metadata
            ):
                return _failure(
                    task.id,
                    "task refiner changed fields outside title and description",
                    result.output,
                )
            current_task = refined

        assert last_result is not None and last_evaluation is not None
        details = []
        if last_evaluation.feedback:
            details.append(last_evaluation.feedback)
        details.extend(last_evaluation.uncertainty_notes)
        reason = "; ".join(details) or "evaluation did not meet the acceptance threshold"
        return _failure(
            task.id,
            "evaluation remained unresolved after "
            f"{self.limits.max_refinements} refinements: {reason}",
            last_result.output,
        )


def _is_acceptable(evaluation: ResultEvaluation, minimum_confidence: float) -> bool:
    return (
        evaluation.accepted
        and evaluation.confidence >= minimum_confidence
        and not evaluation.uncertainty_notes
    )


def _failure(task_id: str, error: str, output: str | None = None) -> ExecutionResult:
    return ExecutionResult(
        task_id=task_id,
        status=ExecutionStatus.FAILED,
        output=output,
        error=error[:5_000],
    )
