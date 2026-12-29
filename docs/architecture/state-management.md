# State management

The project has two typed LangGraph state shapes. `TaskAgentGraphState` carries a goal, plan, task results, step count,
error, and completion flag. `ReActGraphState` carries the goal, tool observations, latest validated decision, answer,
model iteration count, tool-call count, status, and error.

The task workflow runs dependency-ready tasks as parallel LangGraph branches. The `results` channel uses a reducer that
merges each branch's task-ID-to-result update and rejects duplicate task IDs. The `steps` channel uses an additive
reducer so concurrent task completions count toward the runtime limit. Execution results stay in validated Pydantic
domain objects. The ReAct graph remains a sequential loop and does not use these reducers.

Graphs are request-scoped and run without a checkpointer. This keeps deployments stateless while there is no resume,
human review, or cross-request memory requirement. A future persistence feature should select a backend and retention
policy from an explicit deployment need; prompts and results should not be persisted by default.
