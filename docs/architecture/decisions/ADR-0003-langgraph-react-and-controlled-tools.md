# ADR-0003: LangGraph ReAct loop with controlled local tools

- Status: Accepted
- Date: 2026-12-28

## Context

The task agent needs bounded model-directed tool use while preserving explicit permissions and deterministic tests.
LangGraph is already the orchestration framework for planning and execution.

## Problem

An unbounded loop or provider-specific tool dispatcher could permit excessive calls, make invalid arguments difficult to
handle, or couple core logic to a particular model SDK.

## Decision

Represent the ReAct loop as a LangGraph `StateGraph` with explicit agent and tool nodes. Put the provider-neutral
`AgentModel` contract in the application layer. Dispatch only through an application-owned `ToolRegistry`, validate
arguments with each tool's Pydantic schema, and enforce model-iteration and tool-call limits.

## Alternatives considered

- A hand-written loop: simpler initially, but duplicates routing and graph state behavior already provided by LangGraph.
- Provider SDK tool binding in the core: convenient for one provider, but couples application behavior and tests to that
  SDK.
- Arbitrary dynamically loaded tools: flexible, but removes the explicit permission boundary required by this project.

## Consequences

The loop has visible state transitions and can be tested with deterministic fake models. Tool registration is explicit.
A real provider adapter can be added behind `AgentModel` without changing tool implementations.

## Trade-offs

The initial graph has a fixed two-node loop and the default iteration bound is intentionally conservative. More advanced
orchestration can be introduced after the behavior and budgets are validated.

## References

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)
- [Pydantic models](https://docs.pydantic.dev/latest/concepts/models/)
