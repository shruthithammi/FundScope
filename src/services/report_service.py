"""CSV export and transparent Research Intelligence Brief generator."""

from __future__ import annotations

import io
from typing import Optional

import pandas as pd

from src.api.response_parser import AwardRecord, FunderRecord, WorkRecord
from src.services.funding_service import (
    summarize_award_amounts_by_currency,
    summarize_top_funders,
)
from src.services.research_service import DiscoveryBundle
from src.utils.formatting import NOT_AVAILABLE, format_compact_number, sanitize_csv_cell


def works_to_csv_bytes(works: list[WorkRecord]) -> bytes:
    """Export filtered publication records to UTF-8 CSV bytes."""
    rows = [
        {
            "Record Type": "Research Publication",
            "OpenAlex ID": sanitize_csv_cell(w.record_id),
            "Title": sanitize_csv_cell(w.title),
            "Publication Year": w.publication_year if w.publication_year is not None else NOT_AVAILABLE,
            "Authors": sanitize_csv_cell(w.authors_display),
            "Primary Topic": sanitize_csv_cell(w.primary_topic),
            "Venue": sanitize_csv_cell(w.venue),
            "Cited By Count": w.cited_by_count,
            "Open Access": "Yes" if w.is_open_access is True else ("No" if w.is_open_access is False else NOT_AVAILABLE),
            "Topic Match Indicator (%)": w.topic_relevance_score,
            "Source URL": sanitize_csv_cell(w.source_url or w.openalex_url),
        }
        for w in works
    ]
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def awards_to_csv_bytes(awards: list[AwardRecord]) -> bytes:
    """Export filtered recorded award records to UTF-8 CSV bytes."""
    rows = [
        {
            "Record Type": "Recorded Research Award (Historical)",
            "OpenAlex ID": sanitize_csv_cell(a.record_id),
            "Award Title": sanitize_csv_cell(a.title),
            "Funder": sanitize_csv_cell(a.funder_name),
            "Funder Award ID": sanitize_csv_cell(a.funder_award_id),
            "Amount": a.amount if a.amount is not None else NOT_AVAILABLE,
            "Currency": sanitize_csv_cell(a.currency or NOT_AVAILABLE),
            "Award Period": sanitize_csv_cell(a.period_display),
            "Principal Investigator": sanitize_csv_cell(a.principal_investigator),
            "Lead Institution": sanitize_csv_cell(a.lead_institution),
            "Topic Match Indicator (%)": a.topic_relevance_score,
            "Source URL": sanitize_csv_cell(a.source_url or a.openalex_url),
        }
        for a in awards
    ]
    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def comparison_to_csv_bytes(
    selected_works: list[WorkRecord],
    selected_awards: list[AwardRecord],
) -> bytes:
    """Export side-by-side compared publications and awards to UTF-8 CSV bytes."""
    rows: list[dict[str, object]] = []
    for w in selected_works:
        rows.append(
            {
                "Category": "Research Publication",
                "Title": sanitize_csv_cell(w.title),
                "Year / Period": w.publication_year if w.publication_year is not None else NOT_AVAILABLE,
                "Funder / Venue": sanitize_csv_cell(
                    ", ".join(w.funders_mentioned) if w.funders_mentioned else w.venue
                ),
                "Amount": NOT_AVAILABLE,
                "Lead / Authors": sanitize_csv_cell(w.authors_display),
                "Citations / Linked Outputs": w.cited_by_count,
                "Topic Match Indicator (%)": w.topic_relevance_score,
                "Source URL": sanitize_csv_cell(w.source_url or w.openalex_url),
            }
        )
    for a in selected_awards:
        rows.append(
            {
                "Category": "Recorded Award",
                "Title": sanitize_csv_cell(a.title),
                "Year / Period": sanitize_csv_cell(a.period_display),
                "Funder / Venue": sanitize_csv_cell(a.funder_name),
                "Amount": sanitize_csv_cell(a.amount_display),
                "Lead / Authors": sanitize_csv_cell(a.principal_investigator),
                "Citations / Linked Outputs": (
                    a.funded_outputs_count if a.funded_outputs_count is not None else NOT_AVAILABLE
                ),
                "Topic Match Indicator (%)": a.topic_relevance_score,
                "Source URL": sanitize_csv_cell(a.source_url or a.openalex_url),
            }
        )

    df = pd.DataFrame(rows)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def generate_intelligence_brief(
    bundle: DiscoveryBundle,
    selected_works: Optional[list[WorkRecord]] = None,
    selected_awards: Optional[list[AwardRecord]] = None,
    as_plain_text: bool = False,
) -> Optional[str]:
    """Generate a factual Research Intelligence Brief grounded strictly in returned data.

    Returns None when no works, awards, or funders were returned so the app never
    creates a misleading report from empty results.
    """
    works = bundle.works
    awards = bundle.awards
    funders: list[FunderRecord] = bundle.funders

    if not works and not awards and not funders:
        return None

    chosen_works = selected_works if selected_works else works[:3]
    chosen_awards = selected_awards if selected_awards else awards[:3]

    top_funders = summarize_top_funders(awards, top_n=5)
    currency_summaries = summarize_award_amounts_by_currency(awards)

    years = [w.publication_year for w in works if w.publication_year is not None]
    year_span = f"{min(years)}–{max(years)}" if years else NOT_AVAILABLE
    top_cited_work = max(works, key=lambda w: w.cited_by_count) if works else None
    oa_count = sum(1 for w in works if w.is_open_access is True)

    filter_desc = (
        f"{bundle.year_start} to {bundle.year_end}"
        if bundle.year_start and bundle.year_end
        else "All available years"
    )

    lines: list[str] = []
    h1 = "" if as_plain_text else "# "
    h2 = "" if as_plain_text else "## "
    bullet = "- "

    lines.append(f"{h1}FundScope Research Intelligence Brief: {bundle.query}")
    lines.append("")
    lines.append(f"- **Retrieved:** {bundle.retrieved_at_utc}")
    lines.append("- **Source API:** OpenAlex REST API (https://api.openalex.org — /works, /awards, /funders)")
    lines.append(f"- **Search Scope:** {bundle.scope} | **Year Filter:** {filter_desc}")
    lines.append(
        "- **Important Notice:** OpenAlex award records represent recorded historical or active grant records, "
        "not confirmation of currently open funding calls or guaranteed available grants."
    )
    lines.append("")

    # 1. What did the user search for?
    lines.append(f"{h2}1. Search Context")
    lines.append(
        f'Live OpenAlex queries were executed for **"{bundle.query}"** using bounded keyless requests '
        f"(sampled up to 25 records per endpoint)."
    )
    lines.append("")

    # 2. What relevant records were retrieved?
    lines.append(f"{h2}2. Retrieved Dataset Overview")
    lines.append(
        f"{bullet}**Research Publications (/works):** {len(works)} sampled "
        f"(out of {format_compact_number(bundle.works_total_count)} matching records in OpenAlex)"
    )
    lines.append(
        f"{bullet}**Recorded Awards (/awards):** {len(awards)} sampled "
        f"(out of {format_compact_number(bundle.awards_total_count)} matching records in OpenAlex)"
    )
    lines.append(
        f"{bullet}**Funding Organizations (/funders):** {len(funders)} sampled "
        f"(out of {format_compact_number(bundle.funders_total_count)} matching records in OpenAlex)"
    )
    lines.append("")

    # 3. Which funders or organizations appeared?
    lines.append(f"{h2}3. Observed Funding Organizations & Recorded Award Amounts")
    if top_funders:
        for item in top_funders:
            lines.append(f"{bullet}{item.funder_name} — {item.award_count} recorded award(s) in sample")
    elif funders:
        for f in funders[:5]:
            lines.append(
                f"{bullet}{f.name} ({f.country_code}) — {format_compact_number(f.awards_count)} total recorded awards"
            )
    else:
        lines.append(f"{bullet}No funding organization names were available in the sampled award records.")

    if currency_summaries:
        lines.append("")
        lines.append("Observed recorded award totals (grouped strictly by reported currency):")
        for cs in currency_summaries:
            lines.append(
                f"{bullet}**{cs.currency}:** {cs.award_count} award(s) with reported amounts | "
                f"Total: {cs.total_display} | Average: {cs.average_display}"
            )
    else:
        lines.append(f"{bullet}Numeric award amounts and currencies were not available in this sample.")
    lines.append("")

    # 4. What publication patterns were observed?
    lines.append(f"{h2}4. Publication Patterns in Sample")
    if works:
        lines.append(f"{bullet}**Publication Year Span:** {year_span}")
        lines.append(f"{bullet}**Open Access Availability:** {oa_count} of {len(works)} sampled publications")
        if top_cited_work is not None:
            lines.append(
                f"{bullet}**Highest-Cited Publication in Sample:** \"{top_cited_work.title}\" "
                f"({top_cited_work.publication_year or NOT_AVAILABLE}, "
                f"{format_compact_number(top_cited_work.cited_by_count)} citations)"
            )
    else:
        lines.append(f"{bullet}No publication records were retrieved for this query.")
    lines.append("")

    # 5. Which records are worth investigating further?
    lines.append(f"{h2}5. Selected Records for Further Investigation")
    if chosen_works:
        lines.append("**Key Publications:**")
        for w in chosen_works:
            link = w.source_url or w.openalex_url
            lines.append(
                f"{bullet}{w.title} ({w.publication_year or NOT_AVAILABLE}) — "
                f"Topic match: {w.topic_relevance_score}% | Citations: {w.cited_by_count} | {link}"
            )
    if chosen_awards:
        lines.append("")
        lines.append("**Key Recorded Awards:**")
        for a in chosen_awards:
            link = a.source_url or a.openalex_url
            lines.append(
                f"{bullet}{a.title} | Funder: {a.funder_name} | Amount: {a.amount_display} | "
                f"Period: {a.period_display} | {link}"
            )
    lines.append("")

    # 6. Limitations
    lines.append(f"{h2}6. Methodology & Limitations")
    lines.append(
        f"{bullet}Results reflect a bounded live sample (top {max(len(works), len(awards), 1)} items per query) "
        "rather than an exhaustive census of all OpenAlex records."
    )
    lines.append(
        f"{bullet}Award records are historical/recorded grants in OpenAlex; some agencies omit monetary amounts, "
        "currencies, or principal investigator names."
    )
    lines.append(
        f"{bullet}FundScope's Topic Match Indicator (0–100%) is a transparent heuristic combining title/topic "
        "keyword overlap and relative API rank—it is NOT an official OpenAlex metric or a funding prediction."
    )

    raw_text = "\n".join(lines)
    if as_plain_text:
        return raw_text.replace("**", "")
    return raw_text
