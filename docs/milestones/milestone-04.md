# Milestone 4: Bounded parallel execution

## Objective

Execute independent tasks concurrently while preserving dependency ordering, explicit limits, and failure routing.

## Implemented features

- Added `ParallelWorkflow`.
- Added `ExecutionLimits.max_concurrency`.
- Added bounded concurrent execution with `asyncio`.
- Preserved dependency barriers and failure policies.
- Added tests for concurrency limits and dependency barriers.

## Known limitations

Parallel execution is implemented as an application workflow. LangGraph fan-out and fan-in integration remains scheduled for Milestone 8.

## LLM configuration note

Real LLM adapters remain deferred to the ReAct and tool-calling milestone. They will use environment-based configuration and a committed `.env.example`; secrets will not be stored in the repository.

## Recommended next milestone

Milestone 5: implement the bounded ReAct agent loop and deterministic tool system.
