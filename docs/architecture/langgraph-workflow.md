# LangGraph workflow

The project uses LangGraph as the orchestration framework. `build_task_agent_graph()` creates a `StateGraph` with a
typed `TaskAgentGraphState`.

```mermaid
flowchart TD
    START --> plan
    plan -->|valid plan| dispatch
    plan -->|planning error| END
    dispatch -->|dependency-ready Send batch| execute_task
    execute_task -->|reduced results and step count| dispatch
    dispatch -->|finished, stopped, limit, or deadlock| END
```

The `plan` node calls the provider-agnostic `PlanGenerator`. The `dispatch` node selects dependency-ready tasks and
fans them out with LangGraph `Send`, capped by `ExecutionLimits.max_concurrency` and `max_steps`. Each `execute_task`
branch returns one result and one step. State reducers merge unique task results and add concurrent step updates. The
edge back to `dispatch` forms a fan-in barrier before the next dependency wave is scheduled. `parallel=False` limits
dispatch to one task at a time.

`CONTINUE_INDEPENDENT` allows unrelated tasks to continue after a failure and blocks dependents. `STOP` finishes the
current parallel wave and marks remaining tasks blocked. A reached step limit marks remaining tasks blocked and reports
an execution error. The graph is compiled and can be invoked asynchronously with `ainvoke()`.

The ReAct capability is a separate graph built by `build_react_graph()`. It alternates between a provider-neutral model
decision node and a controlled tool dispatch node, returning to the model only while its limits permit.
