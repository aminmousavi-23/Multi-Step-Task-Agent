"""Compose application ports and infrastructure for one interactive agent run."""

from __future__ import annotations

from multi_step_task_agent.application.react import ReActLimits
from multi_step_task_agent.application.tools import default_tool_registry
from multi_step_task_agent.infrastructure.config import Settings
from multi_step_task_agent.infrastructure.langgraph import build_react_graph
from multi_step_task_agent.infrastructure.langgraph.react_workflow import ReActGraphState
from multi_step_task_agent.infrastructure.llm.agent_model import ChatModelAgent


async def run_agent(
    settings: Settings,
    goal: str,
    *,
    limits: ReActLimits | None = None,
) -> ReActGraphState:
    """Run a user goal through the configured model and registered local tools."""

    graph = build_react_graph(ChatModelAgent(settings), default_tool_registry(), limits=limits)
    return await graph.ainvoke({"goal": goal.strip()})


def override_settings(settings: Settings, **overrides: object) -> Settings:
    """Apply presentation-level overrides while keeping Settings validation active."""

    values = settings.model_dump()
    values.update(overrides)
    return Settings.model_validate(values)
