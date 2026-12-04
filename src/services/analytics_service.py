"""Dataset-grounded analytical summaries for Plotly charts and insights."""

from __future__ import annotations

from collections import Counter
from typing import Optional

import pandas as pd

from src.api.response_parser import AwardRecord, WorkRecord
from src.services.funding_service import summarize_top_funders
from src.utils.formatting import NOT_AVAILABLE


def build_publications_by_year_df(works: list[WorkRecord]) -> tuple[pd.DataFrame, Optional[str]]:
    """Aggregate publication counts and citations by year from returned works.

    Returns a (DataFrame, inadequacy_reason) tuple so charts are never fabricated
    when the returned dataset lacks sufficient year diversity.
    """
    valid_years = [w for w in works if w.publication_year is not None]
    if len(valid_years) < 2:
        return (
            pd.DataFrame(columns=["year", "publications", "citations"]),
            "At least 2 publications with known publication years are needed to display a yearly trend.",
        )

    year_counts: Counter[int] = Counter()
    year_cites: Counter[int] = Counter()
    for work in valid_years:
        assert work.publication_year is not None
        year_counts[work.publication_year] += 1
        year_cites[work.publication_year] += work.cited_by_count

    rows = [
        {
            "year": year,
            "publications": year_counts[year],
            "citations": year_cites[year],
        }
        for year in sorted(year_counts)
    ]
    return pd.DataFrame(rows), None


def build_top_topics_df(works: list[WorkRecord], top_n: int = 8) -> tuple[pd.DataFrame, Optional[str]]:
    """Aggregate primary research topics present in the returned works."""
    topic_counts: Counter[str] = Counter()
    for work in works:
        if work.primary_topic and work.primary_topic != NOT_AVAILABLE:
            topic_counts[work.primary_topic] += 1

    if not topic_counts:
        return (
            pd.DataFrame(columns=["topic", "publications"]),
            "The returned works did not include OpenAlex primary topic classifications.",
        )

    rows = [
        {"topic": topic, "publications": count}
        for topic, count in topic_counts.most_common(top_n)
    ]
    return pd.DataFrame(rows), None


def build_top_funders_df(awards: list[AwardRecord], top_n: int = 8) -> tuple[pd.DataFrame, Optional[str]]:
    """Build a DataFrame of the most frequent funders across returned award records."""
    ranked = summarize_top_funders(awards, top_n=top_n)
    if not ranked:
        return (
            pd.DataFrame(columns=["funder", "awards"]),
            "No named funding organizations were included in the returned award records.",
        )

    rows = [{"funder": item.funder_name, "awards": item.award_count} for item in ranked]
    return pd.DataFrame(rows), None


def build_topic_comparison_df(
    primary_topic: str,
    primary_works: list[WorkRecord],
    primary_total: int,
    secondary_topic: str,
    secondary_works: list[WorkRecord],
    secondary_total: int,
) -> tuple[pd.DataFrame, Optional[str]]:
    """Compare yearly distribution in returned samples across two research topics."""
    rows: list[dict[str, object]] = []
    for work in primary_works:
        if work.publication_year is not None:
            rows.append({"year": work.publication_year, "topic": primary_topic})
    for work in secondary_works:
        if work.publication_year is not None:
            rows.append({"year": work.publication_year, "topic": secondary_topic})

    if len(rows) < 2:
        return (
            pd.DataFrame(columns=["year", "topic", "publications"]),
            "Not enough dated publications across the two topics to plot a comparison.",
        )

    df = pd.DataFrame(rows)
    grouped = df.groupby(["year", "topic"], as_index=False).size().rename(columns={"size": "publications"})
    return grouped, None
