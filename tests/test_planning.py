import pytest
from pydantic import ValidationError

from multi_step_task_agent.application.planning import (
    DeterministicPlanGenerator,
    PlanningError,
    PlanningLimits,
    validate_plan,
)
from multi_step_task_agent.domain.models import Plan, Task


def task(task_id: str, dependencies: tuple[str, ...] = ()) -> Task:
    return Task(id=task_id, title=task_id, description=task_id, dependencies=dependencies)


def test_generator_decomposes_numbered_steps_and_links_dependencies() -> None:
    plan = DeterministicPlanGenerator().generate(
        "Prepare launch:\n1. Define scope; 2) Draft messaging\n- Review risks"
    )
    assert [item.id for item in plan.tasks] == ["task-0", "task-1", "task-2", "task-3"]
    assert plan.tasks[0].dependencies == ()
    assert plan.tasks[1].dependencies == ("task-0",)
    assert plan.tasks[2].dependencies == ("task-1",)
    assert plan.tasks[3].dependencies == ("task-2",)
    assert plan.tasks[0].title == "Prepare launch:"


def test_generator_uses_one_task_for_an_unsplit_goal() -> None:
    plan = DeterministicPlanGenerator().generate("Prepare a launch plan")
    assert len(plan.tasks) == 1
    assert plan.tasks[0].description == "Prepare a launch plan"


def test_generator_enforces_task_and_goal_limits() -> None:
    generator = DeterministicPlanGenerator(PlanningLimits(max_tasks=2))
    with pytest.raises(PlanningError, match="maximum is 2"):
        generator.generate("one; two; three")
    with pytest.raises(PlanningError, match="must not be empty"):
        generator.generate("   ")


def test_validate_plan_rejects_cycles() -> None:
    cyclic = Plan(goal="cycle", tasks=(task("a", ("b",)), task("b", ("a",))))
    with pytest.raises(PlanningError, match="contain a cycle"):
        validate_plan(cyclic)


def test_planning_limits_reject_invalid_configuration() -> None:
    with pytest.raises(ValidationError):
        PlanningLimits(max_tasks=0)
