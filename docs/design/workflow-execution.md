# Workflow execution

Milestone 3 adds `SequentialWorkflow`, an application-level executor that keeps orchestration separate from task implementations.

`ExecutionState` stores the plan, one `ExecutionResult` per completed task, the number of workflow steps, and a completion flag. A task is eligible when every declared dependency has a result. Failed or blocked prerequisites produce a blocked result without calling the executor.

`FailurePolicy.CONTINUE_INDEPENDENT` allows tasks without failed prerequisites to continue. `FailurePolicy.STOP` blocks all unstarted tasks after the first failure. `ExecutionLimits.max_steps` prevents unbounded execution.

`SequentialWorkflow` and `ParallelWorkflow` remain application-level implementations for direct use. The infrastructure
LangGraph graph now schedules ready tasks with `Send`, merges concurrent results through reducers, and applies the same
dependency and failure semantics. See [LangGraph workflow](../architecture/langgraph-workflow.md).
