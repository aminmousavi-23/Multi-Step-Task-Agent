<div align="center">

# Multi-Step Task Agent

**Give it a goal. Get a structured, executable plan.**

![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-7c3aed)
![Pydantic](https://img.shields.io/badge/Pydantic-2.x-E92063?logo=pydantic&logoColor=white)
![uv](https://img.shields.io/badge/uv-0.4%2B-DE5FE9?logo=uv&logoColor=white)
![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

</div>

A production-minded internal business assistant that turns a high-level goal into a structured, executable plan. The
project is being built incrementally with LangGraph as the orchestration runtime, Pydantic for boundary validation, and
deterministic components that remain testable without a live model or external service.

## Status

Milestones 0 through 8 are implemented. LangGraph is the active orchestration framework, and dynamic LangChain adapters now
implement provider-neutral planning, ReAct, evaluation, and refinement contracts for local Ollama or
OpenAI-compatible chat endpoints.

## Goals and non-goals

The project aims to decompose business goals into validated tasks, respect dependencies, execute independent work
concurrently, and keep tool use bounded and explicit. The initial scope excludes web search, MCP, databases, external
business APIs, and arbitrary code execution from model output.

## Technology

- Python 3.14+
- LangGraph 1.x
- Pydantic 2.x
- LangChain OpenAI and Ollama adapters
- Pydantic Settings for environment configuration
- `uv` for dependency management
- pytest for tests
- Python standard logging

Resolved package versions are recorded in `uv.lock`.

## Architecture

Domain models and business rules are isolated from application contracts. Infrastructure adapters implement application
protocols without leaking framework or provider SDK types into core state. Clean Architecture dependency direction is
`infrastructure -> application -> domain`.

```text
src/multi_step_task_agent/
├── domain/                  # entities and business rules
├── application/             # ports, use cases, tools, worker dispatch
└── infrastructure/
    ├── langgraph/           # graph state, nodes, and routing
    └── llm/                 # provider SDK adapters
```

The goal workflow runs `plan -> execute` and routes errors to a terminal state. The ReAct graph loops
`agent -> tools -> agent` until a final answer, an error, or an explicit limit.

## Planning and execution behavior

`DeterministicPlanGenerator` splits non-empty lines and semicolon-separated clauses, removes common list prefixes,
creates stable task IDs, and links the generated tasks sequentially. Planning limits cap goal size and task count;
dependency cycles are rejected.

`SequentialWorkflow` and `ParallelWorkflow` respect dependencies and apply `CONTINUE_INDEPENDENT` or `STOP` failure
policies. Parallel execution is capped by `ExecutionLimits.max_concurrency`; workflow steps are bounded by `max_steps`.

## ReAct tools

The default `ToolRegistry` exposes only four local deterministic tools:

- `calculator`: allowlisted arithmetic syntax; no Python `eval`, names, or function calls.
- `text_analyzer`: character, word, and sentence-like counts.
- `checklist_generator`: formats supplied action items.
- `risk_assessment`: applies transparent keyword triage rules and is not a business judgment.

Every tool validates its arguments with Pydantic. Unknown tools, invalid arguments, and tool exceptions become
observations. `ReActLimits` bounds model decisions and tool calls. The default tests use fake models and need no
credentials or network access.

## LLM configuration

`LLM_PROVIDER=local` selects Ollama at `OLLAMA_HOST`; `LLM_PROVIDER=openai_compatible` selects `ChatOpenAI` at
`OPENAI_BASE_URL` and requires `OPENAI_API_KEY`. Copy `.env.example` to `.env` to change the defaults. The local `.env`
is ignored by Git. Deterministic tests inject fake chat models and need no credentials or running Ollama server.

## Setup and tests

Prerequisites: Python 3.14+ and `uv`.

```powershell
uv sync --dev
uv run pytest
```

There is no CLI or web service yet. The compiled LangGraph objects can be invoked from Python with `ainvoke()` after
supplying implementations of the relevant application protocols.

## Configuration and logging

`LLM_MODEL` selects the provider model and `LLM_TIMEOUT_SECONDS` bounds requests. OpenAI-compatible endpoints must use
HTTPS except when hosted on localhost. `TASK_AGENT_LOG_LEVEL` optionally controls standard logging and defaults to
`INFO`.

## Limits and safety

- Planning bounds goal length and task count.
- Workflow execution bounds steps and parallel concurrency.
- ReAct bounds iterations and tool calls.
- Tool access is limited to explicitly registered tools.
- No tool executes arbitrary model-generated code or performs external side effects.
- Task refinements are bounded, and provider timeouts are configured. Token budgets, a human approval UI, and graph
  checkpoint persistence are not implemented yet.

## Roadmap

- [x] Milestones 0–4: foundation, domain contracts, deterministic planning, sequential execution, and bounded parallel
  execution.
- [x] Milestone 5: deterministic tools, bounded ReAct contract, and LangGraph loop.
- [x] Milestone 6: dynamic local/OpenAI-compatible model configuration, typed workers, and bounded delegation.
- [x] Milestone 7: structured evaluation, bounded refinement, and uncertainty handling.
- [x] Milestone 8: graph-level fan-out/fan-in, reducers, runtime limits, and persistence decisions.
- [ ] Milestone 9: final validation and documentation review.

## Documentation

- [Documentation index](docs/index.md)
- [Architecture overview](docs/architecture/overview.md)
- [LangGraph workflow](docs/architecture/langgraph-workflow.md)
- [Domain model](docs/design/domain-model.md)
- [Task planning](docs/design/task-planning.md)
- [Workflow execution](docs/design/workflow-execution.md)
- [Parallel execution](docs/design/parallel-execution.md)
- [ReAct loop](docs/design/agent-loop.md)
- [Tool system](docs/design/tool-system.md)
- [LLM integration plan](docs/design/llm-integration.md)
- [Development setup](docs/development/setup.md)
- [Testing](docs/development/testing.md)
- [Milestone 5](docs/milestones/milestone-05.md)
- [Milestone 6](docs/milestones/milestone-06.md)
- [Milestone 7](docs/milestones/milestone-07.md)
- [Milestone 8](docs/milestones/milestone-08.md)

## Known limitations

Task decomposition remains deterministic. Risk classification is a transparent keyword heuristic. OpenAI calls require
an explicitly configured API key; there is no CLI, graph persistence, external business integration, or human approval
interface yet. Wikipedia configuration is not active because the project has no Wikipedia adapter.
