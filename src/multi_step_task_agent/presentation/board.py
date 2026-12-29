"""Sample tasks, Lottie animations and the subtask to-do list."""

from __future__ import annotations

import json
import re
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

import streamlit as st
from streamlit_lottie import st_lottie

_ANIMATIONS = Path(__file__).parent / "animations"
STATUSES = {"todo": "⏳ To do", "doing": "🚧 Doing", "done": "✅ Done"}

SAMPLES: dict[str, str] = {
    "🧳 Plan a weekend trip": "Plan a two-day weekend trip on a small budget.",
    "📚 Build a study plan": "Create a one-week study plan for learning the basics of Docker.",
    "🐞 Debug an API": "Make a checklist to find why a web API has become slow.",
    "🚀 Prepare a release": "Prepare a release checklist for a small web application.",
}
# Added to sample prompts so the answer contains steps the to-do list can read
SAMPLE_SUFFIX = " Give the steps as a numbered list."


@lru_cache
def _load(name: str) -> dict[str, Any]:
    return json.loads((_ANIMATIONS / f"{name}.json").read_text(encoding="utf-8"))


def animate(name: str, key: str, height: int = 120, loop: bool = True) -> None:
    st_lottie(_load(name), key=key, height=height, loop=loop)


# A list line: "- x", "1. x", "- [ ] x", "[x] x", "☐ x"
_ITEM = re.compile(
    r"^[ \t]*(?:(?:\d+[.)]|[-*+•])[ \t]+(?:(?P<box>\[[ xX]?\]|[☐☑✅⬜])[ \t]*)?"
    r"|(?P<bare>\[[ xX]?\]|[☐☑✅⬜])[ \t]*)(?P<title>.+)$",
    flags=re.MULTILINE,
)
# Emojis and symbols the model may put in front of a title
_LEADING_SYMBOLS = re.compile(r"^(?:[\u2300-\u2bff\U0001F000-\U0001FAFF\ufe0f\u200d\u20e3]\s*)+")
_EMOJIS = ("🎯", "🧩", "🔍", "🛠️", "📝", "🧪", "📦", "💡", "📌", "🎉")


def _new_task(title: str, index: int, done: bool = False) -> dict[str, str]:
    return {
        "id": uuid.uuid4().hex,
        "title": title,
        "emoji": _EMOJIS[index % len(_EMOJIS)],
        "status": "done" if done else "todo",
    }


def set_subtasks(items: list[str] | list[tuple[str, bool]]) -> None:
    pairs = [(item, False) if isinstance(item, str) else item for item in items]
    st.session_state.subtasks = [_new_task(t, i, done) for i, (t, done) in enumerate(pairs)]


def extract_subtasks(answer: str, limit: int = 30) -> list[tuple[str, bool]]:
    """Return (title, already_done) for the list lines in the agent's answer."""
    items = []
    for match in _ITEM.finditer(answer):
        box = match["box"] or match["bare"] or ""
        title = _LEADING_SYMBOLS.sub("", match["title"].replace("**", "").strip()).strip()
        if title:
            items.append((title, box.lower() in ("[x]", "☑", "✅")))
    return items[:limit]


def clean_checkboxes(text: str) -> str:
    """Show Markdown checkboxes as emojis, because st.markdown prints them as [ ]."""
    text = re.sub(r"^([ \t]*(?:[-*+]|\d+[.)])[ \t]+)\[ ?\]", r"\1⬜", text, flags=re.MULTILINE)
    return re.sub(r"^([ \t]*(?:[-*+]|\d+[.)])[ \t]+)\[[xX]\]", r"\1✅", text, flags=re.MULTILINE)


def _save_status(task: dict[str, str]) -> None:
    # Clicking the selected option again returns None: keep the old status.
    task["status"] = st.session_state[f"status_{task['id']}"] or task["status"]
    st.session_state[f"status_{task['id']}"] = task["status"]


def _add_subtask() -> None:
    title = st.session_state.new_subtask.strip()
    if title:
        tasks = st.session_state.subtasks
        tasks.append(_new_task(title, len(tasks)))
    st.session_state.new_subtask = ""


def _delete(task_id: str) -> None:
    st.session_state.subtasks = [t for t in st.session_state.subtasks if t["id"] != task_id]


def render_board() -> None:
    progress = st.empty()
    tasks = st.session_state.subtasks
    if not tasks:
        st.info("No subtasks yet. Run a task that returns a list, or add one below.", icon="🪄")
    for task in tasks:
        with st.container(border=True):
            title, delete = st.columns([10, 1], vertical_alignment="center")
            mark = "~~" if task["status"] == "done" else ""
            title.markdown(f"{task['emoji']} {mark}{task['title']}{mark}")
            delete.button("🗑️", key=f"delete_{task['id']}", on_click=_delete, args=(task["id"],))
            key = f"status_{task['id']}"
            st.session_state.setdefault(key, task["status"])
            st.segmented_control(
                "Status",
                options=list(STATUSES),
                format_func=STATUSES.get,
                key=key,
                on_change=_save_status,
                args=(task,),
                label_visibility="collapsed",
            )
    st.text_input("Add a subtask", key="new_subtask", on_change=_add_subtask, placeholder="Type and press Enter")

    if tasks:
        done = sum(t["status"] == "done" for t in tasks)
        progress.progress(done / len(tasks), text=f"🏁 {done} of {len(tasks)} done")
        if done == len(tasks):
            animate("done", key="all_done", height=90, loop=False)