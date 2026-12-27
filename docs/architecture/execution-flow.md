# Execution flow

Milestone 3 implements a bounded sequential workflow. The lifecycle is:

1. Accept a validated `Plan`.
2. Find tasks whose dependencies have completed.
3. Execute one ready task through `TaskExecutor`.
4. Route failed prerequisites to `blocked` results.
5. Continue independent tasks or stop according to `FailurePolicy`.
6. Stop when all tasks finish or an execution limit/deadlock is reached.

This sequence is documented as a target lifecycle only until the corresponding milestones implement it.

