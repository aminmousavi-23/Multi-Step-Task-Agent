# Application contracts

The application layer defines provider-agnostic protocols so domain behavior does not depend on a model vendor or a concrete worker implementation.

- `PlanGenerator` asynchronously creates a validated `Plan` from a goal.
- `TaskExecutor` executes one `Task` with read-only prerequisite results as context.
- `ResultEvaluator` decides whether an `ExecutionResult` meets the task's completion criteria.
- `Worker` is the extension point for specialized workers introduced by the orchestration milestones.

Protocols describe ownership boundaries. They do not perform orchestration, manage retries, or execute tools. Those responsibilities belong to later application and graph components.

