# Milestone 3: Sequential and conditional workflow execution

## Objective

Execute dependency-aware plans in order, route failures explicitly, and enforce bounded workflow behavior.

## Implemented features

- Added `ExecutionState` and `ExecutionLimits`.
- Added `SequentialWorkflow` with dependency-aware scheduling.
- Added conditional failure routing through `FailurePolicy`.
- Added blocked results for failed prerequisites.
- Added conversion of executor exceptions into failed results.
- Added deadlock, mismatched-result, and step-limit errors.

## Tests and verification

Tests cover dependency ordering, independent task continuation, stop-on-failure behavior, and step limits. The complete suite is run with `uv run pytest`.

## Known limitations

Execution is sequential even when multiple tasks are ready. Parallel fan-out and fan-in are deferred to Milestone 4. LangGraph graph construction is deferred to Milestone 8.

Real LLM integration is also deferred. Future provider adapters will implement application-level contracts without coupling domain or workflow code to OpenAI or Ollama.

## Recommended next milestone

Milestone 4: execute independent tasks concurrently with bounded concurrency.
