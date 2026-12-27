# Execution flow

The active LangGraph workflow implements bounded planning and execution. The lifecycle is:

1. Accept a business goal in graph state.
2. Run the `plan` node through `PlanGenerator`.
3. Route planning errors to the terminal state.
4. Run the `execute` node through bounded sequential or parallel execution.
5. Route execution errors to the terminal state.
6. Return results, step count, completion state, and any error.

This sequence is documented as a target lifecycle only until the corresponding milestones implement it.

