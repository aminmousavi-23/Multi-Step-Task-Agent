from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from multi_step_task_agent.domain.models import (
    ExecutionResult,
    ExecutionStatus,
    Plan,
    Task,
)


def make_task(task_id: str, dependencies: tuple[str, ...] = ()) -> Task:
    return Task(
        id=task_id,
        title=f"Task {task_id}",
        description=f"Description for {task_id}",
        dependencies=dependencies,
    )


def test_task_strips_text_and_rejects_duplicate_dependencies() -> None:
    task = Task(id=" t1 ", title=" Do work ", description=" Details ")
    assert task.id == "t1"
    assert task.title == "Do work"

    with pytest.raises(ValidationError, match="dependencies must be unique"):
        make_task("t1", ("t0", "t0"))


def test_plan_rejects_duplicate_ids_and_unknown_dependencies() -> None:
    with pytest.raises(ValidationError, match="identifiers must be unique"):
        Plan(goal="Goal", tasks=(make_task("t1"), make_task("t1")))

    with pytest.raises(ValidationError, match="unknown dependencies"):
        Plan(goal="Goal", tasks=(make_task("t1", ("missing",)),))


def test_execution_result_requires_error_for_failed_status() -> None:
    with pytest.raises(ValidationError, match="must contain an error"):
        ExecutionResult(task_id="t1", status=ExecutionStatus.FAILED)

    started = datetime.now(timezone.utc)
    with pytest.raises(ValidationError, match="earlier than started_at"):
        ExecutionResult(
            task_id="t1",
            status=ExecutionStatus.SUCCEEDED,
            started_at=started,
            finished_at=started - timedelta(seconds=1),
        )


def test_valid_plan_serializes_with_enum_values() -> None:
    plan = Plan(goal="Prepare launch", tasks=(make_task("research"),))
    payload = plan.model_dump(mode="json")
    assert payload["tasks"][0]["status"] == "pending"
