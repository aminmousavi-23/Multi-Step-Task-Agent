# Components

Milestone 1 adds the domain and application boundaries to the foundation package:

- `multi_step_task_agent`: package metadata and public version.
- `multi_step_task_agent.logging`: process logging configuration with an environment override.
- `multi_step_task_agent.domain.models`: validated task, plan, dependency, status, and execution result models.
- `multi_step_task_agent.application.contracts`: provider-agnostic asynchronous protocols for planning, execution,
  evaluation, and workers.
- `multi_step_task_agent.application.planning`: deterministic goal decomposition, plan limits, and dependency cycle
  validation.
- `multi_step_task_agent.application.tools`: explicit tool contracts, Pydantic argument validation, safe observations,
  and deterministic business tools.
- `multi_step_task_agent.application.react`: provider-neutral model decision contract and ReAct execution limits.
- `multi_step_task_agent.graph.react_workflow`: LangGraph agent/tool loop with bounded conditional routing.

Planned components are introduced only when implemented. The target boundaries remain domain, application,
infrastructure, and graph/workflow.

