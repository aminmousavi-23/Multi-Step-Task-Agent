"""Streamlit chat interface for the bounded ReAct goal agent.

Run with ``uv run streamlit run src/multi_step_task_agent/presentation/streamlit_app.py``.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import streamlit as st
from pydantic import ValidationError

from multi_step_task_agent.application.react import ReActLimits
from multi_step_task_agent.infrastructure.config import Settings
from multi_step_task_agent.presentation.board import (
    SAMPLE_SUFFIX,
    SAMPLES,
    animate,
    clean_checkboxes,
    extract_subtasks,
    render_board,
    set_subtasks,
)
from multi_step_task_agent.presentation.runtime import override_settings, run_agent
from multi_step_task_agent.presentation.theme import apply_theme

logger = logging.getLogger(__name__)

def _describe_error(exc: Exception) -> str:
    """Describe a configuration error without echoing input values (e.g. API keys)."""
    if isinstance(exc, ValidationError):
        return "\n".join(
            f"- `{'.'.join(map(str, error['loc'])) or 'settings'}`: {error['msg']}"
            for error in exc.errors()
        )
    return f"{type(exc).__name__}: check your .env file and the server log."


def _settings() -> tuple[Settings | None, str | None]:
    try:
        return Settings(), None
    except (ValueError, OSError) as exc:  # ValidationError is a ValueError
        logger.exception("Could not load settings")
        return None, _describe_error(exc)


def _render_observations(observations: list[Any]) -> None:
    if not observations:
        return
    failed = sum(not item.ok for item in observations)
    label = f"Tool activity: {len(observations)} calls"
    if failed:
        label += f", {failed} failed"
    with st.expander(label, icon=":material/build:"):
        for item in observations:
            icon = ":green[:material/check_circle:]" if item.ok else ":red[:material/error:]"
            st.markdown(f"{icon} **{item.tool_name}**")
            st.json(item.data if item.ok else {"error": item.error}, expanded=False)


def _render_message(message: dict[str, Any]) -> None:
    avatar = "🙂" if message["role"] == "user" else "🤖"
    with st.chat_message(message["role"], avatar=avatar):
        if message.get("error"):
            st.error(message["content"], icon=":material/error:")
        else:
            st.markdown(clean_checkboxes(message["content"]))
        _render_observations(message.get("observations", []))
        if message.get("summary"):
            st.caption(message["summary"])


def _run_goal(
    settings: Settings | None, goal: str, model: str, max_iterations: int, max_tool_calls: int
) -> dict[str, Any]:
    """Run the agent once and return the assistant message to store."""
    reply: dict[str, Any] = {"role": "assistant", "error": True}
    if settings is None:
        reply["content"] = "Add a valid provider to the project .env file, then try again."
        return reply
    try:
        run_settings = override_settings(settings, llm_model=model or settings.llm_model)
        limits = ReActLimits(max_iterations=max_iterations, max_tool_calls=max_tool_calls)
    except ValueError as exc:
        reply["content"] = f"The run settings are invalid.\n\n{_describe_error(exc)}"
        return reply
    try:
        result = asyncio.run(run_agent(run_settings, goal, limits=limits))
    except Exception as exc:  # UI boundary: keep the app alive, log the details
        logger.exception("Agent run failed")
        reply["content"] = (
            f"The agent could not complete this run ({type(exc).__name__}). "
            "Check provider availability and configuration."
        )
        return reply

    answer = result.get("answer")
    return {
        "role": "assistant",
        "content": answer or "The agent did not produce a final answer. Try raising the limits.",
        "error": not answer,
        "observations": result.get("observations", []),
        "summary": (
            f"Status: {result.get('status', 'unknown')}, "
            f"model turns: {result.get('iterations', 0)}, "
            f"tool calls: {result.get('tool_calls', 0)}"
        ),
    }


def main() -> None:
    st.set_page_config(page_title="Multi-Step Task Agent", page_icon="📝", layout="centered")
    apply_theme()
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("subtasks", [])
    settings, settings_error = _settings()

    with st.sidebar:
        st.subheader("🎛️ Agent configuration")
        if settings is None:
            st.error("The provider configuration needs attention.")
            st.markdown(settings_error)
        else:
            provider = settings.llm_provider.replace("_", " ").title()
            st.badge(f"{provider} provider", icon=":material/check:", color="green")
            st.caption(f"Configured model: `{settings.llm_model}`")
        model = st.text_input(
            "🧠 Model override",
            placeholder=settings.llm_model if settings else "LLM_MODEL",
            help="Leave empty to use the configured model.",
        ).strip()
        max_iterations = st.slider("🔁 Model turns", 1, 10, 8)
        max_tool_calls = st.slider("🧰 Tool calls", 0, 20, 8)
        st.caption("Each goal starts a fresh run. The agent does not remember earlier messages.")
        if st.button(
            "Clear chat",
            icon="🧹",
            width="stretch",
            disabled=not st.session_state.messages,
        ):
            st.session_state.messages = []
            st.session_state.subtasks = []
            st.rerun()

    st.title("📝 Multi-Step Task Agent")
    st.caption("Give the model a goal. It works through it using bounded, registered local tools.")

    typed = st.chat_input("What would you like the agent to do?")
    chat_tab, board_tab = st.tabs(["💬 Chat", "🗂️ Subtasks"])
    picked = None
    with chat_tab:
        empty = st.empty()
        if not st.session_state.messages and not typed:
            with empty.container():
                animate("idle", key="idle")
                st.markdown("**✨ Try a sample task**")
                columns = st.columns(2)
                for index, (label, prompt) in enumerate(SAMPLES.items()):
                    if columns[index % 2].button(label, help=prompt, width="stretch"):
                        picked = prompt + SAMPLE_SUFFIX
        for message in st.session_state.messages:
            _render_message(message)
    with board_tab:
        render_board()

    if not (typed or picked):
        return
    goal = typed or picked
    empty.empty()

    with chat_tab:
        user_message = {"role": "user", "content": goal}
        st.session_state.messages.append(user_message)
        _render_message(user_message)
        working = st.empty()
        with working.container():
            animate("working", key="working", height=100)
            st.caption("🔭 Working on your goal…")
        reply = _run_goal(settings, goal, model, max_iterations, max_tool_calls)
        working.empty()

    st.session_state.messages.append(reply)
    answer_steps = [] if reply.get("error") else extract_subtasks(reply["content"])
    set_subtasks(answer_steps)
    st.rerun()  # redraw from history so the chat and subtasks stay in sync


if __name__ == "__main__":
    main()