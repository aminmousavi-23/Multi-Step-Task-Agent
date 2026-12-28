# Architecture overview

## Purpose

The Multi-Step Task Agent translates a high-level business goal into a validated plan and executes it through bounded
workflow steps. It also provides a separate bounded ReAct graph for model-directed use of deterministic local tools.

## Layering

```mermaid
flowchart TD
    User[Business goal] --> App[Application use cases]
    App --> Domain[Domain models and rules]
    App --> Ports[Provider and tool contracts]
    Graph[LangGraph workflow] --> App
    Infra[Infrastructure adapters] --> Ports
    Infra --> Domain
```

The graph and infrastructure layers are outer adapters. The domain layer remains independent of LangGraph, model
vendors, and external services. The active graph composes planning and bounded execution through explicit LangGraph
nodes and conditional routing.

## Current implementation

Implemented components include validated domain models, deterministic planning, sequential and parallel execution, a
LangGraph goal workflow, a LangGraph ReAct loop, and four registered deterministic tools. There is no live model
provider or user-facing CLI yet.

