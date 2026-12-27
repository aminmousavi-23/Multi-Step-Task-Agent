# Architecture overview

## Purpose

The Multi-Step Task Agent will translate a high-level business goal into a validated plan and execute that plan through bounded workflow steps. Milestone 0 establishes the repository boundaries; later milestones add the domain and workflow behavior.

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

The graph and infrastructure layers are outer adapters. The domain layer remains independent of LangGraph, model vendors, and external services. The active graph composes planning and bounded execution through explicit LangGraph nodes and conditional routing.

## Current implementation

The package currently exposes a version and a small logging boundary. No business workflow has been implemented yet. This document will be expanded as each milestone adds real components.

