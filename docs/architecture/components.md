# Components

Milestone 1 adds the domain and application boundaries to the foundation package:

- `multi_step_task_agent`: package metadata and public version.
- `multi_step_task_agent.logging`: process logging configuration with an environment override.
- `multi_step_task_agent.domain.models`: validated task, plan, dependency, status, and execution result models.
- `multi_step_task_agent.application.contracts`: provider-agnostic asynchronous protocols for planning, execution,
  evaluation, and workers.
- `multi_step_task_agent.application.evaluation`: bounded evaluation and task refinement around the task executor port.
- `multi_step_task_agent.application.planning`: deterministic goal decomposition, plan limits, and dependency cycle
  validation.
- `multi_step_task_agent.application.tools`: explicit tool contracts, Pydantic argument validation, safe observations,
  and deterministic business tools.
- `multi_step_task_agent.application.react`: provider-neutral model decision contract and ReAct execution limits.
- `multi_step_task_agent.infrastructure.langgraph`: LangGraph task fan-out, result reducers, and agent/tool workflows
  with bounded routing.
- `multi_step_task_agent.infrastructure.llm.factory`: dynamic Ollama or OpenAI-compatible chat model construction.
- `multi_step_task_agent.infrastructure.llm.agent_model`: LangChain chat response adapter for `AgentModel`.
- `multi_step_task_agent.infrastructure.llm.evaluation`: structured evaluation and refinement adapters.
- `multi_step_task_agent.infrastructure.config`: provider selection and environment-backed settings.
- `multi_step_task_agent.application.workers`: typed worker routing with a total delegation cap.

Planned components are introduced only when implemented. The dependency boundaries are domain, application, and
infrastructure. Framework integrations belong under `infrastructure`; application and domain
code must never import infrastructure modules.

