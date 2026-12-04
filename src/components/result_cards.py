"""Editorial result cards for Research Publications, Recorded Awards, and Funders."""

from __future__ import annotations

import streamlit as st

from src.api.response_parser import AwardRecord, FunderRecord, WorkRecord
from src.utils.formatting import (
    NOT_AVAILABLE,
    compact_html,
    escape_html,
    format_compact_number,
    truncate_text,
)


def _toggle_compare_id(session_key: str, record_id: str, checked: bool) -> None:
    selected: list[str] = list(st.session_state.get(session_key, []))
    if checked and record_id not in selected:
        selected.append(record_id)
    elif not checked and record_id in selected:
        selected.remove(record_id)
    st.session_state[session_key] = selected


def render_work_card(work: WorkRecord, idx: int) -> None:
    """Render a clean editorial card for a single OpenAlex publication."""
    title_html = escape_html(work.title)
    authors_html = escape_html(work.authors_display)
    topic_html = escape_html(work.primary_topic)
    venue_html = escape_html(work.venue)
    year_str = str(work.publication_year) if work.publication_year is not None else NOT_AVAILABLE
    oa_badge = (
        '<span class="fs-pill fs-pill-oa">Open Access</span>'
        if work.is_open_access is True
        else ""
    )
    abstract_preview = (
        escape_html(truncate_text(work.abstract, 240))
        if work.abstract != NOT_AVAILABLE
        else ""
    )
    abstract_block = (
        f'<div class="fs-card-desc">{abstract_preview}</div>' if abstract_preview else ""
    )
    funders_line = (
        f'<div><span class="fs-meta-k">Funders noted:</span> {escape_html(", ".join(work.funders_mentioned[:3]))}</div>'
        if work.funders_mentioned
        else ""
    )

    links_html = []
    if work.doi_url:
        links_html.append(f'<a href="{escape_html(work.doi_url)}" target="_blank">DOI Record ↗</a>')
    if work.openalex_url:
        links_html.append(f'<a href="{escape_html(work.openalex_url)}" target="_blank">OpenAlex Record ↗</a>')
    links_str = " · ".join(links_html) if links_html else NOT_AVAILABLE

    st.markdown(
        compact_html(
            f"""
            <div class="fs-card">
                <div class="fs-card-top">
                    <span class="fs-pill fs-pill-work">Research Publication</span>
                    {oa_badge}
                    <span class="fs-score-pill" title="{escape_html(work.relevance_explanation)}">
                        Topic Match: {work.topic_relevance_score:.0f}%
                    </span>
                </div>
                <div class="fs-card-title">{title_html}</div>
                <div class="fs-meta-grid">
                    <div><span class="fs-meta-k">Year:</span> {escape_html(year_str)}</div>
                    <div><span class="fs-meta-k">Citations:</span> {format_compact_number(work.cited_by_count)}</div>
                    <div><span class="fs-meta-k">Primary Topic:</span> {topic_html}</div>
                    <div><span class="fs-meta-k">Authors:</span> {authors_html}</div>
                    <div><span class="fs-meta-k">Venue:</span> {venue_html}</div>
                    {funders_line}
                </div>
                {abstract_block}
                <div class="fs-card-footer">
                    <span class="fs-links">{links_str}</span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    selected_ids = st.session_state.get("compare_work_ids", [])
    checked = st.checkbox(
        "Compare this publication",
        value=work.record_id in selected_ids,
        key=f"cmp_work_{work.record_id}_{idx}",
    )
    _toggle_compare_id("compare_work_ids", work.record_id, checked)


def render_award_card(award: AwardRecord, idx: int) -> None:
    """Render a clean editorial card for a recorded research award."""
    title_html = escape_html(award.title)
    funder_html = escape_html(award.funder_name)
    amount_html = escape_html(award.amount_display)
    period_html = escape_html(award.period_display)
    pi_html = escape_html(award.principal_investigator)
    inst_html = escape_html(award.lead_institution)
    scheme_html = escape_html(award.funder_scheme)

    desc_preview = (
        escape_html(truncate_text(award.description, 220))
        if award.description != NOT_AVAILABLE and award.description.strip().lower() != award.title.strip().lower()
        else ""
    )
    desc_block = f'<div class="fs-card-desc">{desc_preview}</div>' if desc_preview else ""

    links_html = []
    if award.landing_page_url:
        links_html.append(f'<a href="{escape_html(award.landing_page_url)}" target="_blank">Official Award Page ↗</a>')
    if award.doi_url:
        links_html.append(f'<a href="{escape_html(award.doi_url)}" target="_blank">Grant DOI ↗</a>')
    if award.openalex_url:
        links_html.append(f'<a href="{escape_html(award.openalex_url)}" target="_blank">OpenAlex Record ↗</a>')
    links_str = " · ".join(links_html) if links_html else NOT_AVAILABLE

    outputs_str = (
        format_compact_number(award.funded_outputs_count)
        if award.funded_outputs_count is not None
        else NOT_AVAILABLE
    )

    st.markdown(
        compact_html(
            f"""
            <div class="fs-card fs-card-award">
                <div class="fs-card-top">
                    <span class="fs-pill fs-pill-award">Recorded Research Award</span>
                    <span class="fs-score-pill" title="{escape_html(award.relevance_explanation)}">
                        Topic Match: {award.topic_relevance_score:.0f}%
                    </span>
                </div>
                <div class="fs-card-title">{title_html}</div>
                <div class="fs-meta-grid">
                    <div><span class="fs-meta-k">Funder:</span> {funder_html}</div>
                    <div><span class="fs-meta-k">Recorded Amount:</span> {amount_html}</div>
                    <div><span class="fs-meta-k">Award Period:</span> {period_html}</div>
                    <div><span class="fs-meta-k">Principal Investigator:</span> {pi_html}</div>
                    <div><span class="fs-meta-k">Lead Institution:</span> {inst_html}</div>
                    <div><span class="fs-meta-k">Linked Outputs:</span> {escape_html(outputs_str)}</div>
                    <div><span class="fs-meta-k">Programme / Scheme:</span> {scheme_html}</div>
                    <div><span class="fs-meta-k">Funder Award ID:</span> {escape_html(award.funder_award_id)}</div>
                </div>
                {desc_block}
                <div class="fs-card-footer">
                    <span class="fs-links">{links_str}</span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    selected_ids = st.session_state.get("compare_award_ids", [])
    checked = st.checkbox(
        "Compare this award",
        value=award.record_id in selected_ids,
        key=f"cmp_award_{award.record_id}_{idx}",
    )
    _toggle_compare_id("compare_award_ids", award.record_id, checked)


def render_funder_card(funder: FunderRecord) -> None:
    """Render a clean editorial card for a funding organization."""
    links = []
    if funder.homepage_url:
        links.append(f'<a href="{escape_html(funder.homepage_url)}" target="_blank">Organization Homepage ↗</a>')
    if funder.openalex_url:
        links.append(f'<a href="{escape_html(funder.openalex_url)}" target="_blank">OpenAlex Funder Profile ↗</a>')
    links_str = " · ".join(links) if links else NOT_AVAILABLE

    st.markdown(
        compact_html(
            f"""
            <div class="fs-card">
                <div class="fs-card-top">
                    <span class="fs-pill fs-pill-funder">Funding Organization</span>
                    <span class="fs-pill fs-pill-neutral">{escape_html(funder.country_code)}</span>
                </div>
                <div class="fs-card-title">{escape_html(funder.name)}</div>
                <div class="fs-meta-grid">
                    <div><span class="fs-meta-k">Recorded Awards:</span> {format_compact_number(funder.awards_count)}</div>
                    <div><span class="fs-meta-k">Linked Works:</span> {format_compact_number(funder.works_count)}</div>
                    <div><span class="fs-meta-k">Total Citations:</span> {format_compact_number(funder.cited_by_count)}</div>
                    <div><span class="fs-meta-k">Description:</span> {escape_html(funder.description)}</div>
                </div>
                <div class="fs-card-footer">
                    <span class="fs-links">{links_str}</span>
                </div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )
