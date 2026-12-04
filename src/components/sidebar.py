"""Sidebar navigation, search context, and live API status indicator."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from src.utils.formatting import compact_html, escape_html

NAV_ITEMS = [
    ("Overview", "🏠"),
    ("Research Discovery", "🔎"),
    ("Funding Intelligence", "🏛️"),
    ("Research Trends", "📈"),
    ("Compare & Reports", "📑"),
]


def render_sidebar(
    current_page: str,
    api_status: dict[str, str],
    active_query: str = "",
    recent_queries: Optional[list[str]] = None,
    compare_count: int = 0,
) -> str:
    """Render the midnight-navy sidebar and return the selected module name."""
    with st.sidebar:
        st.markdown(
            compact_html(
                """
                <div class="fs-brand">
                    <div class="fs-brand-badge">FS</div>
                    <div>
                        <div class="fs-brand-name">FundScope</div>
                        <div class="fs-brand-tag">Research &amp; Funding Intelligence</div>
                    </div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

        st.markdown('<div class="fs-side-label">WORKSPACE</div>', unsafe_allow_html=True)

        labels = [f"{icon}  {name}" for name, icon in NAV_ITEMS]
        names = [name for name, _ in NAV_ITEMS]
        current_idx = names.index(current_page) if current_page in names else 0

        selected_label = st.radio(
            "Navigation",
            options=labels,
            index=current_idx,
            label_visibility="collapsed",
            key="nav_radio_selection",
        )
        selected_page = names[labels.index(selected_label)]

        if compare_count > 0:
            st.markdown(
                f'<div class="fs-compare-pill">Selected for comparison: <strong>{compare_count}</strong></div>',
                unsafe_allow_html=True,
            )

        if active_query:
            st.markdown('<div class="fs-side-label">CURRENT CONTEXT</div>', unsafe_allow_html=True)
            st.markdown(
                f'<div class="fs-context-box"><span>Topic:</span> <strong>{escape_html(active_query)}</strong></div>',
                unsafe_allow_html=True,
            )

        if recent_queries:
            st.markdown('<div class="fs-side-label">RECENT SEARCHES</div>', unsafe_allow_html=True)
            for item in recent_queries[:4]:
                st.markdown(f'<div class="fs-recent-item">• {escape_html(item)}</div>', unsafe_allow_html=True)

        state_key = api_status.get("state", "ready")
        status_text = api_status.get("label", "Ready · OpenAlex Keyless")
        dot_colors = {
            "live": "#10B981",
            "cached": "#14B8A6",
            "slow": "#F59E0B",
            "error": "#EF4444",
            "ready": "#94A3B8",
        }
        dot_color = dot_colors.get(state_key, "#94A3B8")

        st.markdown('<div class="fs-side-label">DATA SOURCE</div>', unsafe_allow_html=True)
        st.markdown(
            compact_html(
                f"""
                <div class="fs-api-status">
                    <span class="fs-status-dot" style="background:{dot_color};"></span>
                    <span>{escape_html(status_text)}</span>
                </div>
                <div class="fs-api-caption">Live REST integration with OpenAlex (/works, /awards, /funders)</div>
                """
            ),
            unsafe_allow_html=True,
        )

    return selected_page
