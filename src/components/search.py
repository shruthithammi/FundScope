"""Search bar, suggested topics, compact filters, and friendly status states."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import streamlit as st

from src.utils.formatting import compact_html, escape_html

SUGGESTED_TOPICS = [
    "Artificial Intelligence",
    "Climate Change",
    "Healthcare Technology",
    "Renewable Energy",
    "Agricultural Technology",
    "Cybersecurity",
]

SEARCH_SCOPES = [
    "All",
    "Publications & Awards",
    "Research Publications",
    "Recorded Awards",
    "Funders",
]


def render_search_panel(default_query: str = "") -> tuple[Optional[str], str, Optional[int], Optional[int], int]:
    """Render the main search bar, suggested topic pills, and bounded filter controls.

    Returns (submitted_query_or_None, scope, year_start, year_end, per_page).
    """
    current_year = datetime.now().year

    with st.form(key="fundscope_search_form", clear_on_submit=False):
        col_input, col_btn = st.columns([5, 1.2], gap="small")
        with col_input:
            raw_query = st.text_input(
                "Research Topic",
                value=st.session_state.get("search_input_value", default_query),
                placeholder="Enter a research topic (e.g., Artificial Intelligence, Climate Change, Renewable Energy)...",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Search Live Data", type="primary", width="stretch")

        f1, f2, f3, f4 = st.columns([1.8, 1.3, 1.6, 1.1], gap="small")
        with f1:
            scope = st.selectbox(
                "Information Type",
                options=SEARCH_SCOPES,
                index=SEARCH_SCOPES.index(st.session_state.get("search_scope", "All")),
            )
        with f2:
            use_year_filter = st.checkbox(
                "Filter by year range",
                value=st.session_state.get("use_year_filter", False),
            )
        with f3:
            year_range = st.slider(
                "Year Range",
                min_value=2000,
                max_value=current_year,
                value=st.session_state.get("year_range", (2019, current_year)),
                disabled=not use_year_filter,
                label_visibility="collapsed",
            )
        with f4:
            per_page = st.selectbox(
                "Sample Size",
                options=[10, 15, 20, 25],
                index=[10, 15, 20, 25].index(st.session_state.get("per_page", 15)),
            )

    st.session_state["search_scope"] = scope
    st.session_state["use_year_filter"] = use_year_filter
    st.session_state["year_range"] = year_range
    st.session_state["per_page"] = per_page

    year_start = year_range[0] if use_year_filter else None
    year_end = year_range[1] if use_year_filter else None

    # Suggested topic pills
    st.markdown('<div class="fs-pills-label">Suggested research topics:</div>', unsafe_allow_html=True)
    pill_cols = st.columns(len(SUGGESTED_TOPICS), gap="small")
    clicked_topic: Optional[str] = None
    for idx, topic in enumerate(SUGGESTED_TOPICS):
        with pill_cols[idx]:
            if st.button(topic, key=f"suggested_topic_{idx}", width="stretch"):
                clicked_topic = topic

    if clicked_topic is not None:
        st.session_state["search_input_value"] = clicked_topic
        return clicked_topic, scope, year_start, year_end, per_page

    if submitted:
        st.session_state["search_input_value"] = raw_query
        return raw_query, scope, year_start, year_end, per_page

    return None, scope, year_start, year_end, per_page


def render_friendly_error(title: str, message: str, next_steps: str) -> None:
    """Display a calm, actionable error card without exposing tracebacks."""
    st.markdown(
        compact_html(
            f"""
            <div class="fs-alert fs-alert-error">
                <div class="fs-alert-title">{escape_html(title)}</div>
                <div class="fs-alert-body">{escape_html(message)}</div>
                <div class="fs-alert-next"><strong>Recommended next step:</strong> {escape_html(next_steps)}</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, message: str, tips: list[str]) -> None:
    """Display an informative empty state when no matching OpenAlex records exist."""
    tip_items = "".join(f"<li>{escape_html(tip)}</li>" for tip in tips)
    st.markdown(
        compact_html(
            f"""
            <div class="fs-empty-state">
                <div class="fs-empty-title">{escape_html(title)}</div>
                <div class="fs-empty-body">{escape_html(message)}</div>
                <ul class="fs-empty-tips">{tip_items}</ul>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
