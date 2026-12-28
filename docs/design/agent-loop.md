# ReAct agent loop

The ReAct loop is a LangGraph `StateGraph` built by `build_react_graph()`. It alternates between an `agent` node and a
`tools` node:

```mermaid
flowchart LR
    START --> agent
    agent -->|registered tool requested| tools
    tools -->|within limits| agent
    agent -->|final answer or error| END
    tools -->|tool or iteration limit reached| END
```

`AgentModel` is a provider-neutral asynchronous contract. Each decision is validated as either a tool request with a
name and arguments or a final answer. `ToolRegistry` validates and dispatches the request; its observation is added to
state for the next decision.

`ReActLimits` bounds model decisions and tool calls. Reaching either limit terminates the graph with a `limit_reached`
status. Model failures terminate with a safe error category. Tests use fake models, so the default suite does not need
credentials or network access. The iteration maximum is capped at ten to remain below LangGraph's default recursion
limit for the two-node loop. Milestone 6 adds `ChatModelAgent`, which adapts the configured local Ollama or
OpenAI-compatible LangChain model to this contract. Its tool calls continue through the application `ToolRegistry`.
