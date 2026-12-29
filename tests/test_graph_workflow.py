import asyncio

from multi_step_task_agent.application.execution import ExecutionLimits
from multi_step_task_agent.application.planning import DeterministicPlanGenerator
from multi_step_task_agent.domain.models import ExecutionResult, ExecutionStatus, Task
from multi_step_task_agent.infrastructure.langgraph.workflow import build_task_agent_graph


class GraphExecutor:
    async def execute_task(
        self,
        task: Task,
        context: dict[str, ExecutionResult],
    ) -> ExecutionResult:
        return ExecutionResult(
            task_id=task.id,
            status=ExecutionStatus.SUCCEEDED,
            output=task.description,
        )


def test_langgraph_runs_planning_and_execution() -> None:
    graph = build_task_agent_graph(
        DeterministicPlanGenerator(),
        GraphExecutor(),
        limits=ExecutionLimits(max_concurrency=2),
    )
    result = asyncio.run(graph.ainvoke({"goal": "Draft scope; Review risks"}))
    assert result["error"] == ""
    assert result["complete"] is True
    assert set(result["results"]) == {"task-0", "task-1"}


def test_langgraph_routes_planning_errors_to_terminal_state() -> None:
    graph = build_task_agent_graph(DeterministicPlanGenerator(), GraphExecutor())
    result = asyncio.run(graph.ainvoke({"goal": "   "}))
    assert result["complete"] is True
    assert result["error"].startswith("planning error:")
