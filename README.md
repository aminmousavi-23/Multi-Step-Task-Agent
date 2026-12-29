<div align="center">

# Multi-Step Task Agent

**Give it a goal. Get a structured, executable plan.**

![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-7c3aed)
![Pydantic](https://img.shields.io/badge/Pydantic-2.x-E92063?logo=pydantic&logoColor=white)
![uv](https://img.shields.io/badge/uv-0.4%2B-DE5FE9?logo=uv&logoColor=white)
![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

</div>

A production-minded internal business assistant that turns a high-level goal into a structured plan and executes its
tasks through bounded LangGraph workflows. Planning and tools have deterministic implementations, while optional
LangChain adapters connect the ReAct, evaluation, and refinement features to local Ollama or OpenAI-compatible models.

## Status

Milestones 0 through 9 are implemented. Task planning remains deterministic; LangChain adapters provide optional ReAct,
evaluation, and refinement features.

## Objectives and features

- Convert a text goal into validated tasks with explicit dependencies.
- Execute dependency-ready tasks with bounded LangGraph fan-out and fan-in.
- Choose deterministic task execution supplied through the `TaskExecutor` application contract.
- Run a separate model-driven ReAct agent with explicitly registered deterministic tools.
- Evaluate successful results and optionally refine tasks within a fixed retry budget.
- Surface failed work, unresolved uncertainty, and limit stops in structured graph state.
- Keep the domain and application layers independent of LangGraph and provider SDKs.
- Run the default test suite without API credentials, Ollama, or network access.

The included deterministic planner links generated tasks in order. To fan out truly independent work, provide a
`PlanGenerator` that returns tasks without dependencies between them.

## Technology

- Python 3.14+
- LangGraph 1.x
- Pydantic 2.x and Pydantic Settings
- LangChain Ollama and OpenAI-compatible chat adapters
- `uv` for dependency management
- pytest and Ruff

Resolved dependency versions are recorded in `uv.lock`.

## Architecture

```mermaid
flowchart LR
    User[Application caller] --> TaskGraph[LangGraph task workflow]
    TaskGraph --> Planning[Deterministic planner]
    TaskGraph --> Executor[Application TaskExecutor]
    ReActGraph[LangGraph ReAct workflow] --> Agent[ChatModelAgent]
    Agent --> Provider[Ollama or OpenAI-compatible model]
    Agent --> Registry[Validated ToolRegistry]
    Registry --> Tools[Deterministic local tools]
    TaskGraph --> Domain[Validated domain models]
    Executor --> Domain
```

Clean Architecture dependency direction is `infrastructure -> application -> domain`. LangGraph and provider SDK
adapters live under `infrastructure`; application contracts do not depend on those frameworks.

## Project structure

```text
src/multi_step_task_agent/
  domain/                 Validated task, plan, and result models
  application/            Ports, planning, execution, tools, evaluation, and workers
  infrastructure/
    langgraph/            Task fan-out graph and bounded ReAct graph
    llm/                  LangChain provider and structured-output adapters
tests/                    Deterministic offline test suite
docs/                     Architecture, development, operations, and milestone guides
```

## Requirements and installation

Use Python 3.14+ and install `uv`. From the repository root, install the locked project and development tools:

```powershell
uv sync --dev
```

There is no command-line interface or web service yet. Run the compiled graphs from Python as shown below.

## Configuration

The deterministic task graph needs no model configuration. The ReAct graph reads `.env` through `Settings()`. Copy the
example file before using a provider:

```powershell
Copy-Item .env.example .env
```

Local Ollama is the default:

```dotenv
LLM_PROVIDER=local
LLM_MODEL=llama3.2:3b
OLLAMA_HOST=http://127.0.0.1:11434
LLM_TIMEOUT_SECONDS=120
```

For an OpenAI-compatible Chat Completions endpoint, set:

```dotenv
LLM_PROVIDER=openai_compatible
LLM_MODEL=your-tool-capable-model
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your-private-key
```

Use the model name and endpoint supported by your provider. The endpoint must use HTTPS except for localhost. Keep
credentials in the ignored local `.env`; never put real secrets in `.env.example` or source files.

## Run the application

### Execute a task graph

The task graph uses deterministic planning and your implementation of the `TaskExecutor` contract. Save this example
as `task_demo.py` in the repository root and run `uv run python task_demo.py`:

```python
import asyncio
from collections.abc import Mapping

from multi_step_task_agent.application.planning import DeterministicPlanGenerator
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task
from multi_step_task_agent.infrastructure.langgraph import build_task_agent_graph


class ExampleExecutor:
    async def execute_task(
        self,
        task: Task,
        context: Mapping[str, ExecutionResult],
    ) -> ExecutionResult:
        # Replace this with the business operation your application needs.
        return ExecutionResult(
            task_id=task.id,
            status=ExecutionStatus.SUCCEEDED,
            output=f"Completed: {task.description}",
        )


async def main() -> None:
    graph = build_task_agent_graph(DeterministicPlanGenerator(), ExampleExecutor())
    state = await graph.ainvoke({"goal": "Draft a project scope; List open risks"})

    print(state["plan"].model_dump_json(indent=2))
    for task_id, result in state["results"].items():
        print(task_id, result.status, result.output or result.error)


asyncio.run(main())
```

The returned state contains `plan`, `results`, `steps`, `complete`, and `error`. The executor decides what each task
actually does. The deterministic planner links these example tasks in order, so the second task waits for the first.

### Run the ReAct tool agent

The ReAct graph uses a configured chat model to select from the registered local tools. For the default local provider,
make sure Ollama is running and pull the configured model:

```powershell
ollama pull llama3.2:3b
```

Save the following as `react_demo.py` in the repository root and run `uv run python react_demo.py`:

```python
import asyncio

from multi_step_task_agent.application.tools import default_tool_registry
from multi_step_task_agent.infrastructure.config import Settings
from multi_step_task_agent.infrastructure.langgraph import build_react_graph
from multi_step_task_agent.infrastructure.llm.agent_model import ChatModelAgent


async def main() -> None:
    graph = build_react_graph(ChatModelAgent(Settings()), default_tool_registry())
    state = await graph.ainvoke({"goal": "Use the calculator tool to add 17 and 25."})
    print(state["answer"])
    print(state.get("observations", []))


asyncio.run(main())
```

`Settings()` loads `.env`. The selected model must support tool calling. The task graph does not call an LLM for planning
or execution unless the `TaskExecutor` you provide does so.

## Task and ReAct lifecycle

The task graph plans once, dispatches dependency-ready tasks with LangGraph `Send`, and merges task results with state
reducers before scheduling the next dependency wave. `ExecutionLimits.max_concurrency` and `max_steps` bound a run.
`CONTINUE_INDEPENDENT` lets unrelated work continue after a failure; `STOP` completes the current parallel wave and
blocks pending tasks.

The separate ReAct graph loops through `agent -> tools -> agent` until the model gives a final response or a configured
limit/error ends the run. Tools are validated and dispatched by the application `ToolRegistry`; model output cannot
execute arbitrary code. ReAct iteration and tool-call budgets have hard defaults.

For optional quality checks, wrap a `TaskExecutor` with `EvaluatedTaskExecutor` and provide a `ResultEvaluator` and,
when refinements are enabled, a `TaskRefiner`. Evaluation requires accepted output, sufficient confidence, and no
unresolved uncertainty. Refinements only change task title and description and are bounded by `EvaluationLimits`.

## Add a tool

Implement the application `Tool` protocol with a unique name, clear description, Pydantic `args_schema`, and a
deterministic `execute()` method that returns JSON-compatible data. Register it in a `ToolRegistry` and pass that
registry to `build_react_graph()`. Keep external I/O in an infrastructure adapter and inject that adapter into the tool.
See [tool system](docs/design/tool-system.md) for the contracts and validation behavior.

## Tests and quality checks

Run the full deterministic suite and lint checks from the project root:

```powershell
uv run pytest
uvx ruff check src tests
uv lock --check
```

Tests use fake executors and chat models. They do not require credentials, a live Ollama service, or external network
access.

## Error handling and troubleshooting

- If settings reject the provider configuration, check the `.env` variable names and endpoint scheme.
- If Ollama requests fail, make sure the service is available at `OLLAMA_HOST` and the configured model is pulled.
- If an OpenAI-compatible call fails, verify the key, base URL, model name, and support for tool calling.
- A task graph result with `complete=False` or a non-empty `error` indicates planning, scheduling, or runtime-limit
  failure; inspect each task in `results` for its outcome.
- ReAct returns its `status`, `iterations`, and `tool_calls` alongside the answer and observations. `limit_reached`
  means the configured budget stopped the loop.

## Documentation and decisions

- [Documentation index](docs/index.md)
- [Architecture overview](docs/architecture/overview.md)
- [LangGraph workflow](docs/architecture/langgraph-workflow.md)
- [State management](docs/architecture/state-management.md)
- [Application contracts](docs/design/application-contracts.md)
- [Task planning](docs/design/task-planning.md)
- [Tool system](docs/design/tool-system.md)
- [Evaluation and refinement](docs/design/evaluation.md)
- [Configuration](docs/development/configuration.md)
- [Testing](docs/development/testing.md)
- [Limits and budgets](docs/operations/limits-and-budgets.md)
- [Architecture Decision Records](docs/architecture/decisions/)

## Known limitations and future work

Task decomposition remains deterministic. The included executor example is only a template; applications must provide
their own task behavior. Risk assessment is a keyword-based triage aid, not a business judgment. The project has no CLI,
web UI, persistent run store, human approval interface, or external business integrations. See the roadmap and milestone
notes in the [documentation index](docs/index.md) for the current project scope.
