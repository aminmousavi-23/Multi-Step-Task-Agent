"""Deterministic task decomposition and dependency validation."""

from __future__ import annotations

import re
from graphlib import CycleError, TopologicalSorter

from pydantic import BaseModel, ConfigDict, Field

from multi_step_task_agent.domain.models import Plan, Task


class PlanningError(ValueError):
    """Raised when a goal cannot be converted into a valid bounded plan."""


class PlanningLimits(BaseModel):
    """Hard limits that keep deterministic planning bounded."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    max_tasks: int = Field(default=20, ge=1, le=500)
    max_goal_length: int = Field(default=10_000, ge=1, le=100_000)
    max_task_title_length: int = Field(default=200, ge=1, le=1_000)


def validate_plan(plan: Plan, *, limits: PlanningLimits | None = None) -> Plan:
    """Validate task count and dependency acyclicity for an existing plan."""

    active_limits = limits or PlanningLimits()
    if len(plan.tasks) > active_limits.max_tasks:
        raise PlanningError(
            f"plan contains {len(plan.tasks)} tasks; maximum is {active_limits.max_tasks}"
        )
    graph = {task.id: set(task.dependencies) for task in plan.tasks}
    try:
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise PlanningError("plan dependencies contain a cycle") from exc
    return plan


class DeterministicPlanGenerator:
    """Create a bounded sequential plan from plain text without an LLM."""

    def __init__(self, limits: PlanningLimits | None = None) -> None:
        self.limits = limits or PlanningLimits()

    async def generate_plan(self, goal: str) -> Plan:
        return self.generate(goal)

    def generate(self, goal: str) -> Plan:
        normalized_goal = goal.strip()
        if not normalized_goal:
            raise PlanningError("goal must not be empty")
        if len(normalized_goal) > self.limits.max_goal_length:
            raise PlanningError(
                f"goal exceeds maximum length of {self.limits.max_goal_length} characters"
            )
        steps = _split_goal(normalized_goal)
        if len(steps) > self.limits.max_tasks:
            raise PlanningError(
                f"goal produces {len(steps)} tasks; maximum is {self.limits.max_tasks}"
            )
        tasks = tuple(
            Task(
                id=f"task-{index}",
                title=_title_for_step(step, self.limits.max_task_title_length),
                description=step,
                dependencies=(f"task-{index - 1}",) if index else (),
            )
            for index, step in enumerate(steps)
        )
        return validate_plan(Plan(goal=normalized_goal, tasks=tasks), limits=self.limits)


def _split_goal(goal: str) -> list[str]:
    lines = [line.strip() for line in goal.splitlines() if line.strip()]
    clauses = [clause.strip() for line in lines for clause in line.split(";") if clause.strip()]
    return [_remove_list_prefix(clause) for clause in clauses if _remove_list_prefix(clause)]


def _remove_list_prefix(value: str) -> str:
    return re.sub(r"^(?:[-*•]\s+|\d+[.)]\s+)", "", value).strip()


def _title_for_step(step: str, max_length: int) -> str:
    title = re.sub(r"\s+", " ", step).strip()
    if len(title) <= max_length:
        return title
    return f"{title[: max_length - 1].rstrip()}…"
