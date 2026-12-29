"""Light and dark colors for the Streamlit UI, applied without a config.toml."""

from __future__ import annotations

import streamlit as st
from streamlit import config

_SHARED = {"baseRadius": "0.6rem", "showWidgetBorder": True}

_LIGHT = {
    "primaryColor": "#0F766E",
    "backgroundColor": "#FFFFFF",
    "secondaryBackgroundColor": "#F1F5F7",
    "textColor": "#17232E",
    "linkColor": "#0F766E",
    "borderColor": "#D5DEE5",
    "sidebar.backgroundColor": "#F6F8FA",
    "sidebar.secondaryBackgroundColor": "#E9EEF2",
}

_DARK = {
    "primaryColor": "#0F766E",
    "backgroundColor": "#0F1720",
    "secondaryBackgroundColor": "#18232F",
    "textColor": "#E6EDF3",
    "linkColor": "#5EEAD4",
    "borderColor": "#2C3B4A",
    "sidebar.backgroundColor": "#131D28",
    "sidebar.secondaryBackgroundColor": "#1D2A37",
}


def apply_theme() -> None:
    """Register both palettes, then rerun once so the browser receives them."""
    options = {f"theme.{key}": value for key, value in _SHARED.items()}
    for mode, palette in (("light", _LIGHT), ("dark", _DARK)):
        options.update({f"theme.{mode}.{key}": value for key, value in palette.items()})
    for name, value in options.items():
        config.set_option(name, value)

    if not st.session_state.get("_theme_applied"):
        st.session_state["_theme_applied"] = True
        st.rerun()