# ADR-0006: Graph task fan-out and stateless execution

## Status

Accepted

## Context

The application workflow already executes independent tasks concurrently, but the LangGraph workflow used one node to
run the entire application workflow. This hid task-level execution from graph state and prevented LangGraph from
coordinating fan-out and fan-in directly. The project has no requirement for resuming runs, human review, or retaining
state between requests.

## Decision

The task graph dispatches dependency-ready tasks with LangGraph `Send`. Each worker branch returns one validated
`ExecutionResult`; reducers merge result mappings and add task steps. Dispatch limits the number of branches to the
configured concurrency and remaining step budgets. Failure policy is applied after each completed parallel wave.

The compiled graph has no checkpointer by default. Runs are stateless across invocations until a deployment requirement
justifies selecting a persistence backend, retention period, and data access policy.

## Consequences

- Independent tasks can execute concurrently as graph branches, while dependent tasks wait for their prerequisites.
- Result and step reducers make parallel state updates deterministic and reject duplicate task result keys.
- There is no resume capability or cross-request state retention.
- Adding persistence later requires an explicit backend and data-retention decision.
