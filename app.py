"""FundScope — Research Funding & Innovation Intelligence Explorer."""

from __future__ import annotations

from typing import Optional

import pandas as pd
import streamlit as st

from src.api.openalex_client import OpenAlexAPIError, OpenAlexClient
from src.api.response_parser import parse_works_list
from src.components.charts import (
    create_publications_by_year_chart,
    create_topic_comparison_chart,
    create_top_funders_chart,
    create_top_topics_chart,
)
from src.components.report_view import render_compare_and_reports
from src.components.result_cards import (
    render_award_card,
    render_funder_card,
    render_work_card,
)
from src.components.search import (
    render_empty_state,
    render_friendly_error,
    render_search_panel,
)
from src.components.sidebar import render_sidebar
from src.services.analytics_service import (
    build_publications_by_year_df,
    build_topic_comparison_df,
    build_top_funders_df,
    build_top_topics_df,
)
from src.services.funding_service import (
    filter_and_sort_awards,
    summarize_award_amounts_by_currency,
    summarize_top_funders,
)
from src.services.report_service import awards_to_csv_bytes, works_to_csv_bytes
from src.services.research_service import (
    DiscoveryBundle,
    discover_topic,
    filter_and_sort_works,
)
from src.utils.formatting import (
    NOT_AVAILABLE,
    compact_html,
    escape_html,
    format_compact_number,
)
from src.utils.validators import validate_search_query, validate_year_range

st.set_page_config(
    page_title="FundScope · Research & Funding Intelligence",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Base editorial canvas */
    .stApp {
        background-color: #F8F7F4;
        color: #0F172A;
    }
    .block-container {
        padding-top: 3.25rem;
        padding-bottom: 3rem;
        max-width: 1220px;
    }
    div[data-testid="stHorizontalBlock"] .stButton > button {
        min-height: 2.75rem;
        font-size: 0.82rem;
        line-height: 1.2;
        padding: 0.35rem 0.5rem;
    }

    /* Midnight navy sidebar */
    section[data-testid="stSidebar"] {
        background-color: #0F172A;
        border-right: 1px solid #1E293B;
    }
    section[data-testid="stSidebar"] * {
        color: #E2E8F0;
    }
    section[data-testid="stSidebar"] .stRadio > div {
        gap: 0.25rem;
    }
    section[data-testid="stSidebar"] .stRadio label {
        padding: 0.48rem 0.7rem;
        border-radius: 8px;
        transition: background-color 0.15s ease;
    }
    section[data-testid="stSidebar"] .stRadio label:hover {
        background-color: #1E293B;
    }

    .fs-brand {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        padding: 0.25rem 0 1.25rem 0;
        border-bottom: 1px solid #1E293B;
        margin-bottom: 1rem;
    }
    .fs-brand-badge {
        width: 38px;
        height: 38px;
        border-radius: 9px;
        background-color: #0D9488;
        color: #FFFFFF !important;
        font-weight: 700;
        font-size: 0.95rem;
        display: flex;
        align-items: center;
        justify-content: center;
        letter-spacing: 0.04em;
    }
    .fs-brand-name {
        font-size: 1.15rem;
        font-weight: 700;
        color: #FFFFFF !important;
        line-height: 1.15;
    }
    .fs-brand-tag {
        font-size: 0.74rem;
        color: #94A3B8 !important;
    }
    .fs-side-label {
        font-size: 0.7rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        color: #64748B !important;
        margin: 1.1rem 0 0.45rem 0;
    }
    .fs-context-box {
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 8px;
        padding: 0.55rem 0.75rem;
        font-size: 0.84rem;
    }
    .fs-compare-pill {
        margin-top: 0.75rem;
        background-color: rgba(13, 148, 136, 0.16);
        border: 1px solid rgba(13, 148, 136, 0.45);
        border-radius: 8px;
        padding: 0.45rem 0.75rem;
        font-size: 0.82rem;
    }
    .fs-recent-item {
        font-size: 0.82rem;
        color: #CBD5E1 !important;
        padding: 0.15rem 0;
    }
    .fs-api-status {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        background-color: #1E293B;
        border-radius: 8px;
        padding: 0.5rem 0.7rem;
        font-size: 0.82rem;
        font-weight: 500;
    }
    .fs-status-dot {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        display: inline-block;
    }
    .fs-api-caption {
        font-size: 0.72rem;
        color: #64748B !important;
        margin-top: 0.4rem;
        line-height: 1.35;
    }

    /* Hero & editorial headers */
    .fs-eyebrow {
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #0F766E;
        margin-bottom: 0.35rem;
    }
    .fs-hero-title {
        font-size: 2rem;
        font-weight: 700;
        color: #0F172A;
        letter-spacing: -0.02em;
        line-height: 1.2;
        margin-bottom: 0.5rem;
    }
    .fs-hero-sub {
        font-size: 1rem;
        color: #475569;
        max-width: 780px;
        line-height: 1.55;
        margin-bottom: 1.25rem;
    }
    .fs-pills-label {
        font-size: 0.8rem;
        color: #64748B;
        margin: 0.45rem 0 0.35rem 0;
    }

    /* KPI cards */
    .fs-kpi {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1rem 1.1rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    }
    .fs-kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.04em;
        color: #64748B;
        margin-bottom: 0.35rem;
    }
    .fs-kpi-value {
        font-size: 1.55rem;
        font-weight: 700;
        color: #0F172A;
        line-height: 1.15;
    }
    .fs-kpi-sub {
        font-size: 0.78rem;
        color: #64748B;
        margin-top: 0.25rem;
    }

    /* Result cards */
    .fs-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1.15rem 1.25rem;
        margin-top: 0.75rem;
        margin-bottom: 0.35rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .fs-card-award {
        border-left: 3px solid #0D9488;
    }
    .fs-card-top {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.45rem;
        margin-bottom: 0.55rem;
    }
    .fs-pill {
        font-size: 0.72rem;
        font-weight: 600;
        padding: 0.18rem 0.55rem;
        border-radius: 999px;
    }
    .fs-pill-work {
        background-color: #F1F5F9;
        color: #334155;
    }
    .fs-pill-award {
        background-color: #CCFBF1;
        color: #0F766E;
    }
    .fs-pill-funder {
        background-color: #E0F2FE;
        color: #0369A1;
    }
    .fs-pill-oa {
        background-color: #DCFCE7;
        color: #15803D;
    }
    .fs-pill-neutral {
        background-color: #F1F5F9;
        color: #475569;
    }
    .fs-score-pill {
        margin-left: auto;
        font-size: 0.74rem;
        font-weight: 600;
        color: #0F766E;
        background-color: #F0FDFA;
        border: 1px solid #99F6E4;
        padding: 0.16rem 0.55rem;
        border-radius: 999px;
    }
    .fs-card-title {
        font-size: 1.03rem;
        font-weight: 600;
        color: #0F172A;
        line-height: 1.38;
        margin-bottom: 0.65rem;
    }
    .fs-meta-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 0.35rem 1rem;
        font-size: 0.84rem;
        color: #334155;
        margin-bottom: 0.55rem;
    }
    .fs-meta-k {
        font-weight: 600;
        color: #64748B;
    }
    .fs-card-desc {
        font-size: 0.85rem;
        color: #475569;
        line-height: 1.5;
        background-color: #F8FAFC;
        border-radius: 6px;
        padding: 0.55rem 0.75rem;
        margin-bottom: 0.55rem;
    }
    .fs-card-footer {
        font-size: 0.82rem;
        padding-top: 0.35rem;
        border-top: 1px solid #F1F5F9;
    }
    .fs-links a {
        color: #0F766E;
        text-decoration: none;
        font-weight: 600;
    }
    .fs-links a:hover {
        text-decoration: underline;
    }

    /* Notice, error & empty states */
    .fs-notice-bar {
        background-color: #F0FDFA;
        border: 1px solid #99F6E4;
        border-left: 4px solid #0D9488;
        border-radius: 8px;
        padding: 0.75rem 1rem;
        font-size: 0.88rem;
        color: #134E4A;
        margin-bottom: 1rem;
    }
    .fs-alert {
        border-radius: 10px;
        padding: 1rem 1.15rem;
        margin: 0.75rem 0 1rem 0;
    }
    .fs-alert-error {
        background-color: #FEF2F2;
        border: 1px solid #FECACA;
        border-left: 4px solid #DC2626;
        color: #7F1D1D;
    }
    .fs-alert-title {
        font-weight: 700;
        font-size: 0.98rem;
        margin-bottom: 0.25rem;
    }
    .fs-alert-body {
        font-size: 0.88rem;
        margin-bottom: 0.35rem;
    }
    .fs-alert-next {
        font-size: 0.84rem;
    }
    .fs-empty-state {
        background-color: #FFFFFF;
        border: 1px dashed #CBD5E1;
        border-radius: 10px;
        padding: 1.35rem 1.5rem;
        margin: 0.85rem 0;
    }
    .fs-empty-title {
        font-weight: 700;
        font-size: 1rem;
        color: #0F172A;
        margin-bottom: 0.35rem;
    }
    .fs-empty-body {
        font-size: 0.88rem;
        color: #475569;
        margin-bottom: 0.55rem;
    }
    .fs-empty-tips {
        margin: 0;
        padding-left: 1.2rem;
        font-size: 0.85rem;
        color: #334155;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _init_session_state() -> None:
    defaults = {
        "current_page": "Overview",
        "current_bundle": None,
        "last_error": None,
        "last_warning": "",
        "recent_queries": [],
        "compare_work_ids": [],
        "compare_award_ids": [],
        "api_status": {"state": "ready", "label": "Ready · OpenAlex Keyless"},
        "search_input_value": "",
        "search_scope": "All",
        "use_year_filter": False,
        "per_page": 15,
        "comparison_topic_result": None,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


@st.cache_data(ttl=600, show_spinner=False)
def cached_discover_topic(
    query: str,
    scope: str,
    year_start: Optional[int],
    year_end: Optional[int],
    per_page: int,
) -> DiscoveryBundle:
    """Cached wrapper around live OpenAlex discovery so reruns reuse results."""
    client = OpenAlexClient()
    return discover_topic(
        client=client,
        query=query,
        scope=scope,
        year_start=year_start,
        year_end=year_end,
        per_page=per_page,
    )


@st.cache_data(ttl=600, show_spinner=False)
def cached_topic_works_sample(
    query: str,
    year_start: Optional[int],
    year_end: Optional[int],
) -> tuple[list, int]:
    """Bounded cached /works query for comparing a second research topic."""
    client = OpenAlexClient()
    res = client.search_works(
        query=query,
        per_page=20,
        year_start=year_start,
        year_end=year_end,
    )
    return parse_works_list(res.results), res.total_count


def _execute_search(
    raw_query: str,
    scope: str,
    year_start: Optional[int],
    year_end: Optional[int],
    per_page: int,
) -> None:
    validation = validate_search_query(raw_query)
    if not validation.is_valid:
        st.session_state["last_error"] = (
            validation.error_title,
            validation.error_message,
            validation.suggestion,
        )
        st.session_state["last_warning"] = ""
        return

    years_ok, year_err, (valid_s, valid_e) = validate_year_range(year_start, year_end)
    if not years_ok:
        st.session_state["last_error"] = (
            "Invalid year filter",
            year_err,
            "Adjust the year slider so start year is less than or equal to end year.",
        )
        return

    st.session_state["last_error"] = None
    st.session_state["last_warning"] = validation.warning_message

    with st.spinner(f'Querying live OpenAlex records for "{validation.cleaned_query}"...'):
        try:
            bundle = cached_discover_topic(
                query=validation.cleaned_query,
                scope=scope,
                year_start=valid_s,
                year_end=valid_e,
                per_page=per_page,
            )
            st.session_state["current_bundle"] = bundle
            st.session_state["compare_work_ids"] = []
            st.session_state["compare_award_ids"] = []
            st.session_state["comparison_topic_result"] = None

            recent: list[str] = list(st.session_state.get("recent_queries", []))
            if validation.cleaned_query in recent:
                recent.remove(validation.cleaned_query)
            recent.insert(0, validation.cleaned_query)
            st.session_state["recent_queries"] = recent[:5]

            if bundle.is_slow_response:
                st.session_state["api_status"] = {
                    "state": "slow",
                    "label": f"Slow API ({bundle.max_latency_ms} ms)",
                }
            else:
                st.session_state["api_status"] = {
                    "state": "live",
                    "label": f"Live · {bundle.max_latency_ms} ms",
                }
        except OpenAlexAPIError as exc:
            st.session_state["last_error"] = (exc.user_title, exc.user_message, exc.next_steps)
            st.session_state["api_status"] = {
                "state": "error",
                "label": f"API Notice ({exc.code})",
            }


def _render_kpi_row(bundle: DiscoveryBundle) -> None:
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        st.markdown(
            compact_html(
                f"""
                <div class="fs-kpi">
                    <div class="fs-kpi-label">Sampled Publications</div>
                    <div class="fs-kpi-value">{len(bundle.works)}</div>
                    <div class="fs-kpi-sub">{format_compact_number(bundle.works_total_count)} matching in OpenAlex</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            compact_html(
                f"""
                <div class="fs-kpi">
                    <div class="fs-kpi-label">Recorded Awards</div>
                    <div class="fs-kpi-value">{len(bundle.awards)}</div>
                    <div class="fs-kpi-sub">{format_compact_number(bundle.awards_total_count)} matching in OpenAlex</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    with k3:
        distinct_award_funders = len(summarize_top_funders(bundle.awards, top_n=50))
        st.markdown(
            compact_html(
                f"""
                <div class="fs-kpi">
                    <div class="fs-kpi-label">Funders Identified</div>
                    <div class="fs-kpi-value">{max(distinct_award_funders, len(bundle.funders))}</div>
                    <div class="fs-kpi-sub">{len(bundle.funders)} from /funders endpoint</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )
    with k4:
        oa_count = sum(1 for w in bundle.works if w.is_open_access is True)
        st.markdown(
            compact_html(
                f"""
                <div class="fs-kpi">
                    <div class="fs-kpi-label">Open Access Works</div>
                    <div class="fs-kpi-value">{oa_count} / {len(bundle.works)}</div>
                    <div class="fs-kpi-sub">Retrieved {escape_html(bundle.retrieved_at_utc)}</div>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )


def _render_no_search_yet() -> None:
    render_empty_state(
        title="Ready to explore live research and funding records",
        message=(
            "Enter any research topic above or click one of the suggested topics to retrieve live "
            "publications, recorded research awards, and funding organizations from OpenAlex."
        ),
        tips=[
            "Discover which funding organizations have supported research in your field.",
            "Compare recorded awards and highly cited publications side-by-side.",
            "Inspect yearly publication activity and export a transparent Research Intelligence Brief.",
        ],
    )


def _render_overview(bundle: Optional[DiscoveryBundle]) -> None:
    st.markdown('<div class="fs-eyebrow">FundScope · Research &amp; Funding Intelligence</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="fs-hero-title">Turn research questions into useful intelligence.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="fs-hero-sub">Explore live OpenAlex publications, recorded research awards, and funding '
        "organizations in one workspace. Compare records, inspect research trends, and export an "
        "evidence-backed intelligence brief without dealing with raw API JSON.</div>",
        unsafe_allow_html=True,
    )

    submitted_query, scope, year_start, year_end, per_page = render_search_panel()
    if submitted_query is not None:
        _execute_search(submitted_query, scope, year_start, year_end, per_page)
        bundle = st.session_state.get("current_bundle")

    if st.session_state.get("last_warning"):
        st.warning(st.session_state["last_warning"])

    if st.session_state.get("last_error"):
        title, msg, nxt = st.session_state["last_error"]
        render_friendly_error(title, msg, nxt)

    if bundle is None:
        _render_no_search_yet()
        return

    if bundle.endpoint_warnings:
        for warn in bundle.endpoint_warnings:
            st.warning(warn)

    if bundle.is_slow_response:
        st.info(
            f"OpenAlex took {bundle.max_latency_ms} ms to respond. "
            "Results are now cached in your session for instant switching between views."
        )

    _render_kpi_row(bundle)
    st.write("")

    if not bundle.works and not bundle.awards and not bundle.funders:
        render_empty_state(
            title=f'No OpenAlex records matched "{escape_html(bundle.query)}"',
            message="The live OpenAlex search completed cleanly, but zero publications, awards, or funders matched your query.",
            tips=[
                "Check spelling or try broader plain-language keywords (e.g., 'Solar Energy' instead of an acronym).",
                "Disable or widen the publication/award year filter if it is active.",
                "Select one of the suggested research topics above to explore active domains.",
            ],
        )
        return

    col_left, col_right = st.columns(2, gap="large")
    with col_left:
        st.markdown("#### Top Retrieved Publications")
        if bundle.works:
            for idx, work in enumerate(bundle.works[:3]):
                render_work_card(work, idx)
        else:
            st.info("No publication records were returned in this query.")
    with col_right:
        st.markdown("#### Top Recorded Awards")
        st.caption("Recorded grant records in OpenAlex — not confirmation of currently open funding calls.")
        if bundle.awards:
            for idx, award in enumerate(bundle.awards[:3]):
                render_award_card(award, idx)
        else:
            st.info("No recorded award records were returned in this query.")


def _render_research_discovery(bundle: Optional[DiscoveryBundle]) -> None:
    st.markdown("## Research Discovery")
    st.caption("Live publications, recorded awards, and funding organizations retrieved from OpenAlex.")

    submitted_query, scope, year_start, year_end, per_page = render_search_panel()
    if submitted_query is not None:
        _execute_search(submitted_query, scope, year_start, year_end, per_page)
        bundle = st.session_state.get("current_bundle")

    if st.session_state.get("last_error"):
        title, msg, nxt = st.session_state["last_error"]
        render_friendly_error(title, msg, nxt)

    if bundle is None:
        _render_no_search_yet()
        return

    tab_works, tab_awards, tab_funders = st.tabs(
        [
            f"Research Publications ({len(bundle.works)})",
            f"Recorded Awards ({len(bundle.awards)})",
            f"Funding Organizations ({len(bundle.funders)})",
        ]
    )

    with tab_works:
        if not bundle.works:
            render_empty_state(
                title="No publications in current result set",
                message="Try broadening your search keywords or selecting 'All' under Information Type.",
                tips=["Use 2–4 general keywords.", "Widen or disable the year range filter."],
            )
        else:
            topics = ["All Topics"] + sorted(
                {w.primary_topic for w in bundle.works if w.primary_topic != NOT_AVAILABLE}
            )
            c1, c2, c3, c4 = st.columns([1.4, 1.4, 1.0, 1.1], gap="small")
            with c1:
                topic_filter = st.selectbox("Primary Topic", options=topics, key="disc_topic_filter")
            with c2:
                sort_by = st.selectbox(
                    "Sort Publications",
                    options=["Topic Relevance", "Most Cited", "Newest First", "Oldest First"],
                    key="disc_work_sort",
                )
            with c3:
                only_oa = st.checkbox("Open Access only", key="disc_oa_only")
            filtered_works = filter_and_sort_works(
                bundle.works,
                only_open_access=only_oa,
                topic_filter=topic_filter,
                sort_by=sort_by,
            )
            with c4:
                if filtered_works:
                    st.download_button(
                        "Export Works CSV",
                        data=works_to_csv_bytes(filtered_works),
                        file_name=f"fundscope_works_{bundle.query.lower().replace(' ', '_')}.csv",
                        mime="text/csv",
                        width="stretch",
                    )

            st.caption(
                f"Showing {len(filtered_works)} of {len(bundle.works)} sampled publications. "
                "Topic Match % is a transparent heuristic (title/topic keyword overlap + API rank), not an official OpenAlex metric."
            )
            if not filtered_works:
                st.info("No publications match the active local filters. Clear 'Open Access only' or topic filter.")
            for idx, work in enumerate(filtered_works):
                render_work_card(work, idx)

    with tab_awards:
        st.markdown(
            '<div class="fs-notice-bar"><strong>Data Accuracy Note:</strong> These are recorded research award '
            "records, not confirmation of currently open grant applications.</div>",
            unsafe_allow_html=True,
        )
        if not bundle.awards:
            render_empty_state(
                title="No recorded awards in current result set",
                message="No OpenAlex /awards records matched this query and year filter.",
                tips=["Broaden your topic to a wider discipline (e.g., 'Artificial Intelligence' or 'Energy')."],
            )
        else:
            for idx, award in enumerate(bundle.awards):
                render_award_card(award, idx)

    with tab_funders:
        if not bundle.funders:
            st.info(
                "No direct /funders matches were returned for this topic name. "
                "Check the Funding Intelligence module to see funders appearing on recorded awards."
            )
        else:
            for funder in bundle.funders:
                render_funder_card(funder)


def _render_funding_intelligence(bundle: Optional[DiscoveryBundle]) -> None:
    st.markdown("## Funding Intelligence")
    st.markdown(
        '<div class="fs-notice-bar"><strong>Important Notice:</strong> These are recorded research award records, '
        "not confirmation of currently open grant applications. Missing amounts or investigator details reflect "
        "fields omitted by source agencies in OpenAlex.</div>",
        unsafe_allow_html=True,
    )

    if bundle is None:
        _render_no_search_yet()
        return

    if not bundle.awards:
        render_empty_state(
            title=f'No recorded awards found for "{escape_html(bundle.query)}"',
            message="OpenAlex /awards did not return grant records for the current query or year filter.",
            tips=[
                "Go to Overview or Research Discovery to search a broader research topic.",
                "Disable the year filter if you want to inspect older historical grant records.",
            ],
        )
        return

    # Currency-grouped numeric summaries (only when actual numeric amounts and currencies exist)
    currency_summaries = summarize_award_amounts_by_currency(bundle.awards)
    top_funders = summarize_top_funders(bundle.awards, top_n=10)

    c_left, c_right = st.columns([1.2, 1], gap="large")
    with c_left:
        st.markdown("#### Award Amount Summary (By Reported Currency)")
        if currency_summaries:
            summary_rows = [
                {
                    "Currency": cs.currency,
                    "Awards w/ Amount": cs.award_count,
                    "Total Recorded": cs.total_display,
                    "Average Recorded": cs.average_display,
                }
                for cs in currency_summaries
            ]
            st.dataframe(pd.DataFrame(summary_rows), width="stretch", hide_index=True)
            st.caption("Amounts are grouped strictly by reported currency and computed only from awards with numeric values.")
        else:
            st.info("Monetary amounts and currencies were not reported on the retrieved award records.")

    with c_right:
        st.markdown("#### Most Frequent Funders in Sample")
        if top_funders:
            funder_rows = [
                {"Funding Organization": item.funder_name, "Recorded Awards": item.award_count}
                for item in top_funders
            ]
            st.dataframe(pd.DataFrame(funder_rows), width="stretch", hide_index=True)
        else:
            st.info("No funding organization names were available in this sample.")

    st.divider()
    funder_options = ["All Funders"] + sorted(
        {a.funder_name for a in bundle.awards if a.funder_name != NOT_AVAILABLE}
    )
    f1, f2, f3, f4 = st.columns([1.6, 1.4, 1.1, 1.1], gap="small")
    with f1:
        funder_filter = st.selectbox("Filter by Funder", options=funder_options, key="fi_funder_filter")
    with f2:
        award_sort = st.selectbox(
            "Sort Awards",
            options=[
                "Topic Relevance",
                "Highest Amount (USD equiv. / Native)",
                "Newest Start Year",
                "Most Linked Outputs",
            ],
            key="fi_award_sort",
        )
    with f3:
        only_with_amount = st.checkbox("Has numeric amount", key="fi_only_amount")

    filtered_awards = filter_and_sort_awards(
        bundle.awards,
        funder_filter=funder_filter,
        only_with_amount=only_with_amount,
        sort_by=award_sort,
    )
    with f4:
        if filtered_awards:
            st.download_button(
                "Export Awards CSV",
                data=awards_to_csv_bytes(filtered_awards),
                file_name=f"fundscope_awards_{bundle.query.lower().replace(' ', '_')}.csv",
                mime="text/csv",
                width="stretch",
            )

    st.caption(f"Showing {len(filtered_awards)} of {len(bundle.awards)} recorded awards.")
    if not filtered_awards:
        st.info("No awards matched your active funder or amount filters.")
    for idx, award in enumerate(filtered_awards):
        render_award_card(award, idx)


def _render_research_trends(bundle: Optional[DiscoveryBundle]) -> None:
    st.markdown("## Research Trends & Visual Analytics")
    st.caption(
        "All charts below are computed directly from the live OpenAlex dataset retrieved for your current search."
    )

    if bundle is None:
        _render_no_search_yet()
        return

    years_df, years_reason = build_publications_by_year_df(bundle.works)
    topics_df, topics_reason = build_top_topics_df(bundle.works)
    funders_df, funders_reason = build_top_funders_df(bundle.awards)

    col1, col2 = st.columns(2, gap="large")
    with col1:
        if years_reason:
            st.info(f"Publications by Year unavailable: {years_reason}")
        else:
            st.plotly_chart(create_publications_by_year_chart(years_df), width="stretch")

    with col2:
        if topics_reason:
            st.info(f"Top Topics unavailable: {topics_reason}")
        else:
            st.plotly_chart(create_top_topics_chart(topics_df), width="stretch")

    st.write("")
    if funders_reason:
        st.info(f"Top Award Funders unavailable: {funders_reason}")
    else:
        st.plotly_chart(create_top_funders_chart(funders_df), width="stretch")

    st.divider()
    st.markdown("#### Compare With Another Research Topic")
    st.caption(
        "Optionally fetch a bounded sample of publications for a second topic to compare year distribution and total OpenAlex volume."
    )
    with st.form("topic_compare_form"):
        tc1, tc2 = st.columns([4, 1.3], gap="small")
        with tc1:
            second_topic = st.text_input(
                "Second Research Topic",
                placeholder="e.g., Renewable Energy, Cybersecurity, Quantum Computing...",
                label_visibility="collapsed",
            )
        with tc2:
            run_compare = st.form_submit_button("Compare Topic", width="stretch")

    if run_compare:
        val = validate_search_query(second_topic)
        if not val.is_valid:
            render_friendly_error(val.error_title, val.error_message, val.suggestion)
        else:
            with st.spinner(f'Fetching OpenAlex comparison sample for "{val.cleaned_query}"...'):
                try:
                    sec_works, sec_total = cached_topic_works_sample(
                        val.cleaned_query, bundle.year_start, bundle.year_end
                    )
                    st.session_state["comparison_topic_result"] = (
                        val.cleaned_query,
                        sec_works,
                        sec_total,
                    )
                except OpenAlexAPIError as exc:
                    render_friendly_error(exc.user_title, exc.user_message, exc.next_steps)

    comp_data = st.session_state.get("comparison_topic_result")
    if comp_data is not None:
        sec_query, sec_works, sec_total = comp_data
        m1, m2 = st.columns(2, gap="medium")
        with m1:
            st.metric(f'Total OpenAlex Works · "{bundle.query}"', format_compact_number(bundle.works_total_count))
        with m2:
            st.metric(f'Total OpenAlex Works · "{sec_query}"', format_compact_number(sec_total))

        comp_df, comp_reason = build_topic_comparison_df(
            primary_topic=bundle.query,
            primary_works=bundle.works,
            primary_total=bundle.works_total_count,
            secondary_topic=sec_query,
            secondary_works=sec_works,
            secondary_total=sec_total,
        )
        if comp_reason:
            st.info(comp_reason)
        else:
            st.plotly_chart(create_topic_comparison_chart(comp_df), width="stretch")


def _render_compare_reports_page(bundle: Optional[DiscoveryBundle]) -> None:
    st.markdown("## Compare & Reports")
    if bundle is None:
        _render_no_search_yet()
        return
    render_compare_and_reports(bundle)


def main() -> None:
    _init_session_state()

    bundle: Optional[DiscoveryBundle] = st.session_state.get("current_bundle")
    compare_count = len(st.session_state.get("compare_work_ids", [])) + len(
        st.session_state.get("compare_award_ids", [])
    )

    selected_page = render_sidebar(
        current_page=st.session_state.get("current_page", "Overview"),
        api_status=st.session_state["api_status"],
        active_query=bundle.query if bundle else "",
        recent_queries=st.session_state.get("recent_queries", []),
        compare_count=compare_count,
    )
    st.session_state["current_page"] = selected_page

    if selected_page == "Overview":
        _render_overview(bundle)
    elif selected_page == "Research Discovery":
        _render_research_discovery(bundle)
    elif selected_page == "Funding Intelligence":
        _render_funding_intelligence(bundle)
    elif selected_page == "Research Trends":
        _render_research_trends(bundle)
    elif selected_page == "Compare & Reports":
        _render_compare_reports_page(bundle)


if __name__ == "__main__":
    main()
