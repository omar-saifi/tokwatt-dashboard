"""Global visual language for the TokWatt dashboard."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

_THEME_PATH = Path(__file__).with_name("theme.css")
CSS = f"<style>\n{_THEME_PATH.read_text(encoding='utf-8')}\n</style>"


def apply_theme() -> None:
    """Inject the global stylesheet once, before any page content is drawn."""
    st.markdown(CSS, unsafe_allow_html=True)
