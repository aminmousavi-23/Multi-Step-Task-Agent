# State management

The project has two typed LangGraph state shapes. `TaskAgentGraphState` carries a goal, plan, task results, step count,
error, and completion flag. `ReActGraphState` carries the goal, tool observations, latest validated decision, answer,
model iteration count, tool-call count, status, and error.

The current workflows are linear loops without concurrent graph branches, so they do not need list reducers. Each node
returns a state patch. Execution results stay in validated Pydantic domain objects. Checkpoint persistence is not
configured yet.

