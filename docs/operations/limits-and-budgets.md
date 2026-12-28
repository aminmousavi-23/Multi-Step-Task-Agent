# Limits and budgets

Implemented limits:

- Planning: `PlanningLimits.max_tasks` defaults to 20 and `max_goal_length` defaults to 10,000 characters.
- Sequential and parallel workflows: `ExecutionLimits.max_steps` defaults to 100; `max_concurrency` defaults to 4 and
  applies to `ParallelWorkflow`.
- ReAct: `ReActLimits.max_iterations` defaults to 8 (maximum 10 under the current graph recursion budget);
  `max_tool_calls` defaults to 8.
- Tool inputs: each tool has a Pydantic schema with explicit bounds.

There are no provider token budgets, retry policies, or remote-call timeouts because no live LLM provider is configured
yet. Those controls must be added with the first real adapter.

