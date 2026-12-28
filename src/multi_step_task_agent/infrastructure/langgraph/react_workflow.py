"""LangGraph ReAct loop with explicit tool dispatch and bounded routing."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from multi_step_task_agent.application.react import AgentDecision, AgentModel, ReActLimits
from multi_step_task_agent.application.tools import ToolObservation, ToolRegistry


class ReActGraphState(TypedDict, total=False):
    goal: str
    observations: list[ToolObservation]
    decision: AgentDecision
    answer: str
    iterations: int
    tool_calls: int
    status: Literal["running", "completed", "limit_reached", "error"]
    error: str


def build_react_graph(
    model: AgentModel,
    tools: ToolRegistry,
    *,
    limits: ReActLimits | None = None,
):
    """Build and compile a model-tool-model ReAct graph with hard iteration limits."""

    active_limits = limits or ReActLimits()

    async def agent_node(state: ReActGraphState) -> dict[str, Any]:
        iterations = state.get("iterations", 0)
        if iterations >= active_limits.max_iterations:
            return {
                "status": "limit_reached",
                "answer": "Stopped after reaching the maximum ReAct iteration limit.",
            }
        try:
            decision = await model.decide(
                state["goal"],
                tuple(state.get("observations", [])),
                tools.descriptions(),
            )
            if not isinstance(decision, AgentDecision):
                decision = AgentDecision.model_validate(decision)
        except Exception as exc:  # noqa: BLE001 - stop safely on provider/model failures
            return {
                "status": "error",
                "error": f"model decision failed: {type(exc).__name__}",
                "iterations": iterations + 1,
            }
        if decision.action == "tool" and state.get("tool_calls", 0) >= active_limits.max_tool_calls:
            return {
                "decision": decision,
                "iterations": iterations + 1,
                "status": "limit_reached",
                "answer": (
                    "Stopped before tool execution because the maximum tool-call limit was reached."
                ),
            }
        patch: dict[str, Any] = {"decision": decision, "iterations": iterations + 1}
        if decision.action == "final":
            patch.update({"answer": decision.answer, "status": "completed"})
        else:
            patch["status"] = "running"
        return patch

    def route_after_agent(state: ReActGraphState) -> Literal["tool", "end"]:
        decision = state.get("decision")
        if state.get("status") == "running" and decision and decision.action == "tool":
            return "tool"
        return "end"

    def tool_node(state: ReActGraphState) -> dict[str, Any]:
        decision = state["decision"]
        observation = tools.dispatch(decision.tool_name or "", decision.arguments)
        observations = [*state.get("observations", []), observation]
        tool_calls = state.get("tool_calls", 0) + 1
        at_limit = (
            tool_calls >= active_limits.max_tool_calls
            or state.get("iterations", 0) >= active_limits.max_iterations
        )
        return {
            "observations": observations,
            "tool_calls": tool_calls,
            "status": "limit_reached" if at_limit else "running",
            "answer": (
                "Stopped after reaching the maximum ReAct tool or iteration limit."
                if at_limit
                else ""
            ),
        }

    def route_after_tool(state: ReActGraphState) -> Literal["agent", "end"]:
        return "agent" if state.get("status") == "running" else "end"

    builder = StateGraph(ReActGraphState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", route_after_agent, {"tool": "tools", "end": END})
    builder.add_conditional_edges("tools", route_after_tool, {"agent": "agent", "end": END})
    return builder.compile()
