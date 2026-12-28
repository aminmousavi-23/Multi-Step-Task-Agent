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
    Graph[Infrastructure LangGraph adapter] --> App
    Infra[Infrastructure adapters] --> Ports
    Infra --> Domain
```

LangGraph and provider SDK code live in the outer infrastructure layer. The domain and application layers remain
independent of LangGraph, model vendors, and external services. The active graphs compose application contracts through
explicit LangGraph nodes and conditional routing.

## Current implementation

Implemented components include validated domain models, deterministic planning, sequential and parallel execution,
LangGraph goal and ReAct workflows, deterministic registered tools, dynamic Ollama/OpenAI-compatible model adapters,
environment settings, and bounded typed worker dispatch. There is no user-facing CLI yet.

