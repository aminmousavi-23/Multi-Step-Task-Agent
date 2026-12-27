# Domain model

Milestone 1 introduces the first validated business objects:

- `Task`: a unit of work with an identifier, description, dependencies, status, and string metadata.
- `Dependency`: a directed prerequisite-to-dependent relationship.
- `Plan`: one business goal and a non-empty collection of tasks.
- `ExecutionResult`: the outcome of attempting one task, including optional output, error, and timestamps.
- `ExecutionStatus`: the controlled lifecycle vocabulary shared by tasks and results.

All models reject unknown fields, strip surrounding whitespace from strings, and validate assignments. A plan rejects duplicate task identifiers and dependencies that refer to tasks outside the plan. Cycle detection is intentionally deferred to the planning engine in Milestone 2, where the complete dependency graph is available.

## Result invariants

- A failed result must include an error.
- A succeeded result cannot include an error.
- A finish timestamp cannot precede its start timestamp.

These rules keep invalid state from crossing application boundaries.

