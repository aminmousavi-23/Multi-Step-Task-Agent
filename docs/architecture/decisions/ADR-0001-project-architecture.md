# ADR-0001: Layered architecture with LangGraph orchestration

- Status: Accepted
- Date: 2026-12-27

## Context

The project needs to turn business goals into structured plans and execute dependent work with explicit limits. The system must remain testable without a live model provider and must keep orchestration concerns separate from business rules.

## Problem

A single agent script would mix validation, planning, model calls, tool execution, and workflow control. That makes failures difficult to isolate and encourages provider-specific behavior to leak into core logic.

## Decision

Use a layered Python package with domain, application, and infrastructure boundaries. Use LangGraph 1.x as the orchestration runtime while keeping provider and tool integrations behind application-level contracts. Use Pydantic 2.x at system boundaries and standard logging for the initial foundation. The later Clean Architecture folder placement is recorded in ADR-0004.

## Alternatives considered

- A single script: fast to start, but difficult to test and extend safely.
- A provider-specific agent framework: reduces initial wiring, but couples core behavior to one model vendor.
- A custom workflow engine: provides control, but duplicates orchestration capabilities already supplied by LangGraph.

## Consequences

The project gains clear dependency direction and testable seams. It requires deliberate interfaces and documentation as features are added. LangGraph is an orchestration dependency, not a domain dependency.

## Trade-offs

The layered structure adds modest setup work. The trade-off is justified by the need for bounded execution, deterministic tests, and future parallel workflows.

## References

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [Pydantic documentation](https://docs.pydantic.dev/)
- [Python documentation](https://docs.python.org/3/)

