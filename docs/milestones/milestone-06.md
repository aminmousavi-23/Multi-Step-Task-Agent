# Milestone 6: Dynamic LLM providers and bounded workers

## Objective

Add selectable local and OpenAI-compatible providers behind the application model port, environment-backed settings,
bounded specialized worker routing, and a Clean Architecture folder structure.

## Implemented features

- Moved LangGraph workflows to `infrastructure/langgraph`.
- Added `Settings` in infrastructure with `.env` loading, masked API-key values, provider, endpoint, and request timeout.
- Added a LangChain chat model factory that selects `ChatOllama` or `ChatOpenAI` from `LLM_PROVIDER`.
- Configured OpenAI-compatible mode to use chat completions, as in the supplied provider sample.
- Adapted provider tool calls into `AgentDecision`; tool validation and execution stay in the application registry.
- Added typed worker dispatch using task metadata and a total delegation cap; untyped tasks use a fallback executor.
- Added `.env.example`; `.env` remains ignored.
- Added ADRs for Clean Architecture boundaries and dynamic chat providers.

## Important files

- `src/multi_step_task_agent/infrastructure/langgraph/`
- `src/multi_step_task_agent/infrastructure/llm/factory.py`
- `src/multi_step_task_agent/infrastructure/llm/agent_model.py`
- `src/multi_step_task_agent/infrastructure/config.py`
- `src/multi_step_task_agent/application/workers.py`
- `tests/test_llm_providers.py`
- `tests/test_workers.py`

## Boundaries

`domain` has no framework or provider imports. `application` depends on domain and owns model, worker, and executor
ports. `infrastructure` implements those ports using LangGraph and LangChain provider adapters. Tool calls returned by
the provider are still validated and executed only through `ToolRegistry`.

## Configuration

`LLM_PROVIDER=local` is the configured default and uses the local Ollama server. OpenAI-compatible mode requires
`OPENAI_API_KEY`; remote endpoints must use HTTPS. The default test suite injects fake models and makes no provider
requests. No key is included in the repository.

## Limitations

Wikipedia settings from the supplied sample are not active because this project has no Wikipedia adapter. Graph
persistence, dynamic plan refinement, and user-facing CLI flows remain future work. Worker assignment is explicit
through `Task.metadata["task_type"]`; this milestone does not ask a model to invent worker assignments.
