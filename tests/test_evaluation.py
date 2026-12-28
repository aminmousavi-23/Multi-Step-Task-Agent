"""Application tests for bounded evaluation and refinement."""

import asyncio
from collections.abc import Mapping

import pytest

from multi_step_task_agent.application.contracts import ResultEvaluation
from multi_step_task_agent.application.evaluation import (
    EvaluatedTaskExecutor,
    EvaluationLimits,
)
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task


class RecordingExecutor:
    def __init__(self, status: ExecutionStatus = ExecutionStatus.SUCCEEDED) -> None:
        self.status = status
        self.tasks: list[Task] = []

    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        self.tasks.append(task)
        if self.status == ExecutionStatus.FAILED:
            return ExecutionResult(task_id=task.id, status=self.status, error="worker failed")
        return ExecutionResult(
            task_id=task.id,
            status=self.status,
            output=f"output for {task.title}",
        )


class ScriptedEvaluator:
    def __init__(self, *evaluations: ResultEvaluation) -> None:
        self.evaluations = list(evaluations)
        self.calls: list[tuple[Task, ExecutionResult]] = []

    async def evaluate_result(self, task: Task, result: ExecutionResult) -> ResultEvaluation:
        self.calls.append((task, result))
        return self.evaluations.pop(0)


class RecordingRefiner:
    def __init__(self, title: str = "Refined task") -> None:
        self.title = title
        self.calls: list[tuple[Task, ExecutionResult, ResultEvaluation]] = []

    async def refine_task(
        self,
        task: Task,
        result: ExecutionResult,
        evaluation: ResultEvaluation,
    ) -> Task:
        self.calls.append((task, result, evaluation))
        return task.model_copy(update={"title": self.title})


def task() -> Task:
    return Task(
        id="task-1",
        title="Initial task",
        description="Complete the requested work",
        dependencies=("prerequisite",),
        metadata={"task_type": "writing"},
    )


def evaluation(
    *,
    accepted: bool,
    confidence: float,
    feedback: str | None = None,
    uncertainty_notes: tuple[str, ...] = (),
) -> ResultEvaluation:
    return ResultEvaluation(
        accepted=accepted,
        confidence=confidence,
        feedback=feedback,
        uncertainty_notes=uncertainty_notes,
    )


def test_accepted_high_confidence_result_returns_without_refinement() -> None:
    executor = RecordingExecutor()
    evaluator = ScriptedEvaluator(evaluation(accepted=True, confidence=0.9))
    refiner = RecordingRefiner()
    wrapper = EvaluatedTaskExecutor(executor, evaluator, refiner)

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.SUCCEEDED
    assert result.output == "output for Initial task"
    assert len(executor.tasks) == 1
    assert len(evaluator.calls) == 1
    assert refiner.calls == []


def test_low_confidence_result_is_refined_then_retried() -> None:
    executor = RecordingExecutor()
    evaluator = ScriptedEvaluator(
        evaluation(accepted=True, confidence=0.4, feedback="Add more detail"),
        evaluation(accepted=True, confidence=0.95),
    )
    refiner = RecordingRefiner()
    wrapper = EvaluatedTaskExecutor(executor, evaluator, refiner)

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.SUCCEEDED
    assert [item.title for item in executor.tasks] == ["Initial task", "Refined task"]
    assert len(refiner.calls) == 1
    assert executor.tasks[1].id == task().id
    assert executor.tasks[1].dependencies == task().dependencies
    assert executor.tasks[1].metadata == task().metadata


def test_unresolved_uncertainty_after_budget_returns_failed_result_with_output() -> None:
    executor = RecordingExecutor()
    evaluator = ScriptedEvaluator(
        evaluation(
            accepted=True,
            confidence=0.9,
            feedback="Source could not be confirmed",
            uncertainty_notes=("The date remains unverified",),
        ),
        evaluation(
            accepted=True,
            confidence=0.9,
            uncertainty_notes=("The date remains unverified",),
        ),
    )
    refiner = RecordingRefiner()
    wrapper = EvaluatedTaskExecutor(
        executor,
        evaluator,
        refiner,
        EvaluationLimits(max_refinements=1),
    )

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.FAILED
    assert result.output == "output for Refined task"
    assert "The date remains unverified" in result.error
    assert len(executor.tasks) == 2
    assert len(refiner.calls) == 1


def test_failed_execution_bypasses_evaluation_and_refinement() -> None:
    executor = RecordingExecutor(status=ExecutionStatus.FAILED)
    evaluator = ScriptedEvaluator(evaluation(accepted=True, confidence=1))
    refiner = RecordingRefiner()
    wrapper = EvaluatedTaskExecutor(executor, evaluator, refiner)

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.FAILED
    assert result.error == "worker failed"
    assert evaluator.calls == []
    assert refiner.calls == []


def test_refiner_cannot_change_task_identity_or_dependencies() -> None:
    class InvalidRefiner(RecordingRefiner):
        async def refine_task(self, current_task, result, report):
            return current_task.model_copy(update={"id": "different-task"})

    executor = RecordingExecutor()
    evaluator = ScriptedEvaluator(evaluation(accepted=False, confidence=0.2))
    wrapper = EvaluatedTaskExecutor(executor, evaluator, InvalidRefiner())

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.FAILED
    assert result.output == "output for Initial task"
    assert result.error == "task refiner changed fields outside title and description"
    assert len(executor.tasks) == 1


def test_refiner_is_required_when_refinements_are_enabled() -> None:
    with pytest.raises(ValueError, match="task refiner is required"):
        EvaluatedTaskExecutor(
            RecordingExecutor(),
            ScriptedEvaluator(evaluation(accepted=True, confidence=1)),
        )


def test_zero_refinement_budget_allows_executor_without_refiner() -> None:
    wrapper = EvaluatedTaskExecutor(
        RecordingExecutor(),
        ScriptedEvaluator(evaluation(accepted=True, confidence=0.8)),
        limits=EvaluationLimits(max_refinements=0),
    )

    result = asyncio.run(wrapper.execute_task(task(), {}))

    assert result.status == ExecutionStatus.SUCCEEDED
