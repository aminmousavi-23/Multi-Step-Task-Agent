# Milestone 5: ReAct agent and controlled tools

## Objective

Add a bounded provider-neutral ReAct loop, deterministic tools, explicit tool permissions, and LangGraph routing.

## Implemented features

- Added `AgentDecision`, `AgentModel`, and `ReActLimits` contracts.
- Added Pydantic-validated tool arguments and JSON-compatible tool observations.
- Added explicit registry dispatch and safe handling for unknown names, invalid arguments, and tool failures.
- Added Calculator, Text Analyzer, Checklist Generator, and Risk Assessment Helper tools.
- Added the calculator AST allowlist; arbitrary Python execution is not available.
- Added a LangGraph loop with agent and tool nodes and conditional edges.
- Added iteration and tool-call stop conditions.
- Added deterministic fake-model graph tests.

## Important files

- `src/multi_step_task_agent/application/react.py`
- `src/multi_step_task_agent/application/tools.py`
- `src/multi_step_task_agent/infrastructure/langgraph/react_workflow.py` (moved in Milestone 6)
- `tests/test_tools.py`
- `tests/test_react_graph.py`

## Design decisions

The ReAct graph uses an application-level model protocol. Tool calls must match explicit registry entries and pass each
tool's schema. Real model providers remain separate so tests do not require credentials or network access.

## Tests and verification

Tests cover each tool family, safe calculator rejection, unknown tools, invalid arguments, observation feedback, final
answers, and limit enforcement. Full-suite results are recorded at completion.

## Documentation changes

Added the agent-loop and tool-system designs, updated architecture/state documentation and README, and added ADR-0003.

## Known limitations

No real LLM adapter is implemented yet. When provider support begins, settings will use environment variables, a safe
`.env.example`, and an ignored local `.env` file. Tool outputs and the risk helper are deterministic aids, not
authoritative business decisions.

## Follow-up implemented in Milestone 6

Milestone 6 added selectable Ollama and OpenAI-compatible providers and bounded orchestrator-worker delegation.
