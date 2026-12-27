# Parallel execution

Milestone 4 adds `ParallelWorkflow`, which executes currently ready tasks concurrently while respecting dependency barriers.

The workflow selects ready tasks in stable identifier order and starts up to `ExecutionLimits.max_concurrency` tasks at a time. Results from one batch are committed together before the next batch is selected, so dependent tasks never start in the same batch as their prerequisites.

The existing failure policies remain in effect. Failed prerequisites produce blocked results. `CONTINUE_INDEPENDENT` permits unrelated tasks to proceed, while `STOP` blocks unstarted work after a failed batch. `max_steps` counts every executed or blocked task and remains the hard run limit.
