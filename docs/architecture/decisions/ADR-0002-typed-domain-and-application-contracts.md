# ADR-0002: Typed domain models and application protocols

- Status: Accepted
- Date: 2026-12-27

## Context

The agent will receive model-generated data and results from independently implemented workers. Invalid or provider-specific structures must not leak into workflow state.

## Problem

Untyped dictionaries make task identity, dependency references, execution status, and failure semantics ambiguous. Concrete service classes would also couple the application to one provider before a provider is selected.

## Decision

Use Pydantic 2 models for domain boundaries and Python protocols for application contracts. Domain models reject unknown fields and enforce local invariants. Protocols define asynchronous planning, execution, evaluation, and worker interfaces without prescribing implementations.

## Alternatives considered

- Plain dictionaries: flexible, but validation and error reporting would be deferred to consumers.
- Dataclasses only: useful for internal values, but less suitable for consistent boundary validation and serialization.
- Abstract base classes: stronger inheritance coupling than needed for provider-agnostic adapters.

## Consequences

Invalid state is rejected early and contracts can be tested with fakes. The project must keep model invariants focused and avoid putting orchestration policy into domain classes.

## Trade-offs

Pydantic adds a runtime dependency and explicit schema code. The benefit is reliable validation for model-generated and integration data.

## References

- [Pydantic documentation](https://docs.pydantic.dev/)
- [Python typing protocols](https://docs.python.org/3/library/typing.html#typing.Protocol)

