"""Provider-agnostic bounded ReAct loop contracts."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from multi_step_task_agent.application.tools import ToolObservation


class AgentDecision(BaseModel):
    """One validated decision from a model or deterministic fake."""

    model_config = ConfigDict(extra="forbid")

    action: Literal["tool", "final"]
    tool_name: str | None = Field(default=None, min_length=1, max_length=100)
    arguments: dict[str, object] = Field(default_factory=dict)
    answer: str | None = Field(default=None, min_length=1, max_length=20_000)

    @model_validator(mode="after")
    def validate_action_fields(self) -> "AgentDecision":
        if self.action == "tool" and (self.tool_name is None or self.answer is not None):
            raise ValueError("tool decisions require tool_name and cannot include answer")
        if self.action == "final" and (self.answer is None or self.tool_name is not None):
            raise ValueError("final decisions require answer and cannot include tool_name")
        return self


class AgentModel(Protocol):
    """Provider-neutral interface for one bounded ReAct decision."""

    async def decide(
        self,
        goal: str,
        observations: Sequence[ToolObservation],
        available_tools: Sequence[dict[str, object]],
    ) -> AgentDecision:
        """Choose one registered tool or return a final answer."""


class ReActLimits(BaseModel):
    """Maximum model decisions and tool calls in one agent run."""

    model_config = ConfigDict(extra="forbid", validate_assignment=True)

    # Two graph nodes run per tool iteration; ten leaves margin under LangGraph's
    # default recursion limit while still permitting callers to raise it explicitly.
    max_iterations: int = Field(default=8, ge=1, le=10)
    max_tool_calls: int = Field(default=8, ge=0, le=100)
