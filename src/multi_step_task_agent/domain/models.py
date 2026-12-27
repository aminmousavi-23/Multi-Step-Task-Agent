"""Validated domain models for the task planning lifecycle."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ExecutionStatus(StrEnum):
    """Lifecycle states shared by planned tasks and execution results."""

    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"
    BLOCKED = "blocked"


class _DomainModel(BaseModel):
    """Common validation policy for domain objects."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class Task(_DomainModel):
    """A unit of work in a business plan."""

    id: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5_000)
    dependencies: tuple[str, ...] = ()
    status: ExecutionStatus = ExecutionStatus.PENDING
    metadata: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_dependencies(self) -> "Task":
        if len(self.dependencies) != len(set(self.dependencies)):
            raise ValueError("task dependencies must be unique")
        if self.id in self.dependencies:
            raise ValueError("a task cannot depend on itself")
        if any(not dependency.strip() for dependency in self.dependencies):
            raise ValueError("task dependency identifiers must be non-empty")
        return self


class Dependency(_DomainModel):
    """A directed dependency from one task to another."""

    prerequisite_task_id: str = Field(min_length=1, max_length=100)
    dependent_task_id: str = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def validate_not_self_referential(self) -> "Dependency":
        if self.prerequisite_task_id == self.dependent_task_id:
            raise ValueError("a dependency cannot connect a task to itself")
        return self


class Plan(_DomainModel):
    """A validated collection of tasks for one business goal."""

    goal: str = Field(min_length=1, max_length=10_000)
    tasks: tuple[Task, ...] = Field(min_length=1)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @model_validator(mode="after")
    def validate_task_references(self) -> "Plan":
        task_ids = [task.id for task in self.tasks]
        if len(task_ids) != len(set(task_ids)):
            raise ValueError("plan task identifiers must be unique")

        known_ids = set(task_ids)
        for task in self.tasks:
            missing = set(task.dependencies) - known_ids
            if missing:
                missing_ids = ", ".join(sorted(missing))
                raise ValueError(
                    f"task '{task.id}' references unknown dependencies: {missing_ids}"
                )
        return self


class ExecutionResult(_DomainModel):
    """Outcome produced after attempting to execute one task."""

    task_id: str = Field(min_length=1, max_length=100)
    status: ExecutionStatus
    output: str | None = Field(default=None, max_length=20_000)
    error: str | None = Field(default=None, max_length=5_000)
    started_at: datetime | None = None
    finished_at: datetime | None = None

    @model_validator(mode="after")
    def validate_outcome(self) -> "ExecutionResult":
        if self.status == ExecutionStatus.SUCCEEDED and self.error:
            raise ValueError("a succeeded result cannot contain an error")
        if self.status == ExecutionStatus.FAILED and not self.error:
            raise ValueError("a failed result must contain an error")
        if self.started_at and self.finished_at and self.finished_at < self.started_at:
            raise ValueError("finished_at cannot be earlier than started_at")
        return self
