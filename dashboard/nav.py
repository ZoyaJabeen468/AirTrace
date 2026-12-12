"""The page objects, so one page can send the reader to another (st.switch_page)."""

from __future__ import annotations

PAGES: dict = {}


def go(name: str, **state) -> None:
    import streamlit as st

    st.session_state.update(state)
    st.switch_page(PAGES[name])
