# Limits and budgets

Implemented limits:

- Planning: `PlanningLimits.max_tasks` defaults to 20 and `max_goal_length` defaults to 10,000 characters.
- Sequential and parallel workflows: `ExecutionLimits.max_steps` defaults to 100; `max_concurrency` defaults to 4 and
  applies to graph task fan-out and `ParallelWorkflow`. `FailurePolicy.STOP` waits for the active graph wave, then
  blocks pending tasks.
- ReAct: `ReActLimits.max_iterations` defaults to 8 (maximum 10 under the current graph recursion budget);
  `max_tool_calls` defaults to 8.
- Evaluation: `EvaluationLimits.max_refinements` defaults to 1 and is capped at 5; `minimum_confidence` defaults to 0.75.
- Tool inputs: each tool has a Pydantic schema with explicit bounds.

Provider calls use `LLM_TIMEOUT_SECONDS` (default 120). The OpenAI-compatible adapter disables SDK retries, while
application-level task refinements are bounded independently by `EvaluationLimits`. Provider token budgets are not
currently configured.

