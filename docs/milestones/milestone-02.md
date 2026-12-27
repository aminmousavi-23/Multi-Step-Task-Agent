# Milestone 2: Task decomposition and planning engine

## Objective

Convert a business goal into a validated, bounded task plan with deterministic dependency rules.

## Implemented features

- Added `PlanningLimits` for goal and task count bounds.
- Added `DeterministicPlanGenerator` with synchronous and asynchronous entry points.
- Added line and semicolon decomposition with list-prefix cleanup.
- Added stable task IDs and sequential dependencies.
- Added cycle detection using `graphlib.TopologicalSorter`.
- Added `PlanningError` for invalid or unbounded planning requests.

## Important files

- `src/multi_step_task_agent/application/planning.py`
- `tests/test_planning.py`
- `docs/design/task-planning.md`

## Design decisions

The first planning engine is deterministic and provider-independent. It establishes explicit limits and graph validation before any model-generated decomposition is introduced.

## Tests and verification

`uv run pytest` covers decomposition, stable dependencies, limits, empty goals, cycle detection, and invalid limit configuration.

## Known limitations

The planner uses a sequential dependency chain and does not infer semantic parallelism, priorities, or task types. Those capabilities are addressed by later workflow and orchestration milestones.

## Recommended next milestone

Milestone 3: implement sequential and conditional workflow execution.

