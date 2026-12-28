# LangGraph workflow

The project now uses LangGraph as the active orchestration framework. `build_task_agent_graph()` creates a `StateGraph`
with a typed `TaskAgentGraphState`.

```mermaid
flowchart TD
    START --> plan
    plan -->|valid plan| execute
    plan -->|planning error| END
    execute --> END
```

The `plan` node calls the provider-agnostic `PlanGenerator`. A conditional edge checks whether a plan and empty error
channel exist. The `execute` node selects `SequentialWorkflow` or `ParallelWorkflow`, then writes execution results and
completion metadata into graph state.

The ReAct capability is a separate graph built by `build_react_graph()`. It alternates between a provider-neutral model
decision node and a controlled tool dispatch node, returning to the model only while its limits permit.

Execution bounds remain explicit in `ExecutionLimits`. The graph is compiled and can be invoked asynchronously with
`ainvoke()`.
