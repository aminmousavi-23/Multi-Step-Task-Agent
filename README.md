<div align="center">

# Multi-Step Task Agent

**Give it a goal. A bounded ReAct agent works through it with local tools.**

![Python](https://img.shields.io/badge/Python-3.14%2B-3776AB?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1.x-7c3aed)
![Pydantic](https://img.shields.io/badge/Pydantic-2.x-E92063?logo=pydantic&logoColor=white)
![uv](https://img.shields.io/badge/uv-0.4%2B-DE5FE9?logo=uv&logoColor=white)
![pytest](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)

<img src="docs/files/streamlit-preview.gif" alt="Multi-Step Task Agent showing the subtasks" width="900">

</div>

An internal business assistant built on LangGraph. It offers a CLI and a Streamlit chat UI, and connects to local
Ollama or OpenAI-compatible models.

## Features

- ReAct agent with explicitly registered, validated tools and hard iteration and tool-call limits.
- Task graph with deterministic planning, parallel execution, and optional evaluation and refinement.
- Streamlit UI with light and dark themes, sample tasks, animations, and a subtask to-do list.
- Clean Architecture: domain and application layers do not depend on LangGraph or provider SDKs.
- Tests run offline, without API keys or Ollama.

## Architecture

```mermaid
flowchart LR
    User[CLI or Streamlit user] --> Presentation
    Presentation --> ReAct[LangGraph ReAct workflow]
    ReAct --> Agent[ChatModelAgent]
    Agent --> Provider[Ollama or OpenAI-compatible model]
    Agent --> Registry[ToolRegistry]
    Registry --> Tools[Local tools]
```

Dependencies point inward: `presentation -> infrastructure/application -> domain`.

## Project structure

```text
src/multi_step_task_agent/
  domain/            Task, plan, and result models
  application/       Ports, planning, execution, tools, and evaluation
  infrastructure/    LangGraph workflows and LLM adapters
  presentation/      CLI, shared runtime, and Streamlit UI
    streamlit_app.py   Chat screen
    theme.py           Light and dark colors
    board.py           Sample tasks and subtask list
    animations/        Lottie JSON files
vendor/              Local streamlit-lottie wheel (keep it in Git)
tests/               Offline test suite
docs/                Design and operations guides
```

## Getting started

You need Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync --dev --extra ui      # omit --extra ui if you only need the CLI
Copy-Item .env.example .env
```

### Configure a model

Local Ollama is the default. Pull the model with `ollama pull llama3.2:3b`.

```dotenv
LLM_PROVIDER=local
LLM_MODEL=llama3.2:3b
OLLAMA_HOST=http://127.0.0.1:11434
LLM_TIMEOUT_SECONDS=120
```

For an OpenAI-compatible endpoint:

```dotenv
LLM_PROVIDER=openai_compatible
LLM_MODEL=your-tool-capable-model
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=your-private-key
```

The model must support tool calling. Endpoints must use HTTPS, except on localhost. Never commit `.env`.

## Usage

### Web UI

```powershell
uv run streamlit run src/multi_step_task_agent/presentation/streamlit_app.py
```

- Type a goal or pick a sample task.
- Open **Subtasks** to see the list items from the answer, then mark them To do, Doing, or Done.
- Change the model and run limits in the sidebar.

Statuses are set by hand. Chat and subtasks last only for the browser session, and each goal starts a fresh run.

### CLI

```powershell
uv run multi-step-task-agent
uv run multi-step-task-agent "Use the calculator to add 17 and 25."
uv run multi-step-task-agent --json "Create a checklist for launching a pilot."
uv run multi-step-task-agent --max-iterations 6 --max-tool-calls 4 "Assess these risks: data loss; delay"
```

## Add a tool

Implement the `Tool` protocol (unique name, description, Pydantic `args_schema`, and a deterministic `execute()` that
returns JSON-compatible data). Register it in a `ToolRegistry` and pass the registry to `build_react_graph()`.
See [tool system](docs/design/tool-system.md).

## Tests and quality checks

```powershell
uv run pytest
uvx ruff check src tests
uv lock --check
```

## Troubleshooting

| Problem | What to check |
| --- | --- |
| Settings are rejected | Variable names and endpoint scheme in `.env` |
| Ollama requests fail | The service is running at `OLLAMA_HOST` and the model is pulled |
| OpenAI-compatible calls fail | Key, base URL, model name, and tool-calling support |
| Run ends with `limit_reached` | Raise the model turn or tool call limit |
| `streamlit-lottie` is not found | The wheel exists in `vendor/` |

## Documentation

See the [documentation index](docs/index.md) and [architecture decisions](docs/architecture/decisions/).