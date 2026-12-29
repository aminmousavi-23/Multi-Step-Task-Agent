"""Command-line interface for asking the ReAct agent a goal."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from multi_step_task_agent.application.react import ReActLimits
from multi_step_task_agent.infrastructure.config import Settings
from multi_step_task_agent.presentation.runtime import override_settings, run_agent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ask the configured task agent to answer a goal using its bounded local tools."
    )
    parser.add_argument("goal", nargs="?", help="Goal or question to send to the agent.")
    parser.add_argument("--model", help="Override LLM_MODEL for this run.")
    parser.add_argument("--ollama-host", help="Override OLLAMA_HOST for this run.")
    parser.add_argument(
        "--max-iterations", type=int, default=8, help="Model decision limit (1-10)."
    )
    parser.add_argument(
        "--max-tool-calls", type=int, default=8, help="Tool call limit (0-100)."
    )
    parser.add_argument("--json", action="store_true", help="Print the complete result as JSON.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    goal = (args.goal or input("What would you like the agent to do? ")).strip()
    if not goal:
        parser.error("goal must not be empty")

    try:
        settings = Settings()
        overrides: dict[str, object] = {}
        if args.model:
            overrides["llm_model"] = args.model
        if args.ollama_host:
            overrides["ollama_host"] = args.ollama_host
        if overrides:
            settings = override_settings(settings, **overrides)
        limits = ReActLimits(
            max_iterations=args.max_iterations,
            max_tool_calls=args.max_tool_calls,
        )
        state = asyncio.run(run_agent(settings, goal, limits=limits))
    except (ValueError, OSError) as exc:
        print(f"Agent configuration failed: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # Provider details can include request metadata or endpoint data.
        print(f"Agent run failed: {type(exc).__name__}.", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(state, ensure_ascii=False, indent=2, default=_json_default))
    else:
        print(state.get("answer") or "The agent did not produce a final answer.")
        for observation in state.get("observations", []):
            result = observation.model_dump(mode="json")
            print(f"\n[{result['tool_name']}] {'ok' if result['ok'] else 'failed'}")
            print(json.dumps(result.get("data") or result.get("error"), ensure_ascii=False))
        print(
            f"\nStatus: {state.get('status', 'unknown')} | "
            f"model turns: {state.get('iterations', 0)} | "
            f"tool calls: {state.get('tool_calls', 0)}"
        )
    return 0 if state.get("status") == "completed" else 1


def _json_default(value: object) -> object:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")  # type: ignore[union-attr]
    raise TypeError(f"cannot encode {type(value).__name__}")


if __name__ == "__main__":
    raise SystemExit(main())
