import asyncio

from multi_step_task_agent.application.react import AgentDecision, ReActLimits
from multi_step_task_agent.application.tools import ToolObservation, default_tool_registry
from multi_step_task_agent.infrastructure.langgraph.react_workflow import build_react_graph


class FakeAgentModel:
    def __init__(self, decisions: list[AgentDecision]) -> None:
        self.decisions = decisions
        self.calls = 0
        self.received_observations: list[tuple[ToolObservation, ...]] = []

    async def decide(self, goal, observations, available_tools):
        assert all("parameters" in tool for tool in available_tools)
        self.received_observations.append(tuple(observations))
        self.calls += 1
        return self.decisions.pop(0)


def test_react_graph_runs_tool_then_returns_final_answer() -> None:
    model = FakeAgentModel([
        AgentDecision(action="tool", tool_name="calculator", arguments={"expression": "6 * 7"}),
        AgentDecision(action="final", answer="The result is 42."),
    ])
    graph = build_react_graph(model, default_tool_registry())
    state = asyncio.run(graph.ainvoke({"goal": "Calculate 6 times 7"}))
    assert state["status"] == "completed"
    assert state["answer"] == "The result is 42."
    assert state["iterations"] == 2
    assert state["tool_calls"] == 1
    assert state["observations"][0].data["result"] == 42
    assert len(model.received_observations[1]) == 1


def test_react_graph_exposes_tool_failures_as_observations() -> None:
    model = FakeAgentModel([
        AgentDecision(action="tool", tool_name="not_registered", arguments={}),
        AgentDecision(action="final", answer="No registered tool matched."),
    ])
    state = asyncio.run(
        build_react_graph(model, default_tool_registry()).ainvoke({"goal": "Use a tool"}),
    )
    assert state["observations"][0].ok is False
    assert model.received_observations[1][0].error == "tool is not registered"


def test_react_graph_stops_at_tool_call_limit() -> None:
    model = FakeAgentModel([
        AgentDecision(action="tool", tool_name="calculator", arguments={"expression": "2+2"}),
    ])
    state = asyncio.run(
        build_react_graph(
            model,
            default_tool_registry(),
            limits=ReActLimits(max_tool_calls=1),
        ).ainvoke(
            {"goal": "Calculate"},
        ),
    )
    assert state["status"] == "limit_reached"
    assert state["tool_calls"] == 1
    assert model.calls == 1


def test_react_graph_does_not_execute_when_tool_limit_is_zero() -> None:
    model = FakeAgentModel([
        AgentDecision(action="tool", tool_name="calculator", arguments={"expression": "2+2"}),
    ])
    state = asyncio.run(
        build_react_graph(
            model,
            default_tool_registry(),
            limits=ReActLimits(max_tool_calls=0),
        ).ainvoke(
            {"goal": "Calculate"},
        ),
    )
    assert state["status"] == "limit_reached"
    assert state.get("observations", []) == []


def test_react_graph_enforces_iteration_limit_after_tool_observation() -> None:
    model = FakeAgentModel([
        AgentDecision(action="tool", tool_name="calculator", arguments={"expression": "2+2"}),
    ])
    state = asyncio.run(
        build_react_graph(
            model,
            default_tool_registry(),
            limits=ReActLimits(max_iterations=1, max_tool_calls=10),
        ).ainvoke({"goal": "Calculate"}),
    )
    assert state["status"] == "limit_reached"
    assert state["iterations"] == 1
    assert state["observations"][0].ok is True
    assert model.calls == 1


class InvalidAgentModel:
    async def decide(self, goal, observations, available_tools):
        return {"action": "tool", "arguments": {}}


def test_react_graph_stops_safely_on_invalid_model_response() -> None:
    state = asyncio.run(
        build_react_graph(InvalidAgentModel(), default_tool_registry()).ainvoke(
            {"goal": "Use tools"},
        ),
    )
    assert state["status"] == "error"
    assert state["error"] == "model decision failed: ValidationError"
