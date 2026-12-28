# Execution flow

The active LangGraph workflow implements bounded planning and execution. The lifecycle is:

1. Accept a business goal in graph state.
2. Run the `plan` node through `PlanGenerator`.
3. Route planning errors to the terminal state.
4. Run the `execute` node through bounded sequential or parallel execution.
5. Route execution errors to the terminal state.
6. Return results, step count, completion state, and any error.

The ReAct graph is a separate workflow: `agent` validates one model decision; `tools` dispatches only registered and
schema-valid calls; a conditional edge returns to `agent` while iteration and tool-call budgets permit. A final answer,
model failure, or exhausted budget ends the graph.

