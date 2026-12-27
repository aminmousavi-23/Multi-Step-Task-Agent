# Task planning

Milestone 2 provides a deterministic planner that converts plain text into a bounded `Plan`.

## Decomposition rules

The planner reads non-empty lines and semicolon-separated clauses. It removes common list prefixes such as `1.`, `2)`, `-`, and `*`. A goal without separators becomes one task. Tasks receive stable identifiers (`task-0`, `task-1`, and so on), and each task depends on the immediately preceding task. This gives a predictable sequential baseline while later milestones add richer dependency and parallel execution behavior.

## Validation

`PlanningLimits` bounds the goal length, task count, and title length. `validate_plan()` applies the task-count limit and uses Python's standard `TopologicalSorter` to reject cyclic dependencies. The `Plan` model already rejects duplicate identifiers and references to unknown tasks.

Invalid input raises `PlanningError`, a `ValueError` subclass intended for application-level handling.

