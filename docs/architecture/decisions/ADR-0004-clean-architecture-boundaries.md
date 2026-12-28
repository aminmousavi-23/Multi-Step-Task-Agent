# ADR-0004: Clean Architecture framework boundaries

- Status: Accepted
- Date: 2026-12-28

## Context

The project previously placed LangGraph modules in a top-level `graph` package beside domain and application code.
That layout made it unclear whether graph orchestration was an inner policy or an outer framework adapter.

## Decision

Use `domain`, `application`, and `infrastructure` as the primary layers. Domain code imports no project layer. Application
code may depend on domain and defines ports such as `AgentModel`, `TaskExecutor`, and `Worker`. Infrastructure depends
inward on those ports and contains framework integrations, provider SDK adapters, and environment configuration.
LangGraph code belongs in `infrastructure/langgraph`; provider implementations belong in `infrastructure/llm`.

## Consequences

The framework can be replaced without changing domain rules or application protocols. Import paths become explicit about
outer dependencies. Tests and documentation must use the infrastructure paths for compiled graph construction.
