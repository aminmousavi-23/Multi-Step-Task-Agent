# Workflow execution

Milestone 3 adds `SequentialWorkflow`, an application-level executor that keeps orchestration separate from task implementations.

`ExecutionState` stores the plan, one `ExecutionResult` per completed task, the number of workflow steps, and a completion flag. A task is eligible when every declared dependency has a result. Failed or blocked prerequisites produce a blocked result without calling the executor.

`FailurePolicy.CONTINUE_INDEPENDENT` allows tasks without failed prerequisites to continue. `FailurePolicy.STOP` blocks all unstarted tasks after the first failure. `ExecutionLimits.max_steps` prevents unbounded execution.

The implementation is independent of LangGraph. LangGraph nodes and conditional edges will be introduced in Milestone 8 using the same state and routing semantics.
