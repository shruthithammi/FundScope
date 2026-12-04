"""Offline tests for analytics, currency aggregation, CSV export, and intelligence brief."""

from __future__ import annotations

import json
from pathlib import Path

from src.api.response_parser import parse_award, parse_funder, parse_work
from src.services.analytics_service import (
    build_publications_by_year_df,
    build_top_funders_df,
    build_top_topics_df,
)
from src.services.funding_service import summarize_award_amounts_by_currency
from src.services.report_service import (
    awards_to_csv_bytes,
    comparison_to_csv_bytes,
    generate_intelligence_brief,
    works_to_csv_bytes,
)
from src.services.research_service import DiscoveryBundle, annotate_relevance

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "test_cases.json"


def _sample_bundle() -> DiscoveryBundle:
    fixtures = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    w1 = parse_work(fixtures["sample_work_payload"])
    w2_raw = dict(fixtures["sample_work_payload"])
    w2_raw["id"] = "https://openalex.org/W4300000002"
    w2_raw["publication_year"] = 2022
    w2_raw["cited_by_count"] = 10
    w2 = parse_work(w2_raw)

    a1 = parse_award(fixtures["sample_award_payload"])
    a2_raw = dict(fixtures["sample_award_payload"])
    a2_raw["id"] = "https://openalex.org/G9000000002"
    a2_raw["amount"] = 100000.0
    a2_raw["currency"] = "EUR"
    a2_raw["funder"] = {"id": "https://openalex.org/F99", "display_name": "European Research Council"}
    a2 = parse_award(a2_raw)

    f1 = parse_funder(fixtures["sample_funder_payload"])

    assert w1 and w2 and a1 and a2 and f1
    works = [w1, w2]
    awards = [a1, a2]
    annotate_relevance("Artificial Intelligence", works, awards)

    return DiscoveryBundle(
        query="Artificial Intelligence",
        retrieved_at_utc="2026-12-04 06:00 UTC",
        scope="All",
        year_start=2020,
        year_end=2025,
        works=works,
        awards=awards,
        funders=[f1],
        works_total_count=100,
        awards_total_count=25,
        funders_total_count=2,
    )


def test_currency_summary_separates_currencies() -> None:
    bundle = _sample_bundle()
    summaries = summarize_award_amounts_by_currency(bundle.awards)
    currencies = {s.currency: s for s in summaries}
    assert set(currencies.keys()) == {"USD", "EUR"}
    assert currencies["USD"].total_amount == 450000.0
    assert currencies["EUR"].total_amount == 100000.0


def test_analytics_dataframes_and_inadequacy_guards() -> None:
    bundle = _sample_bundle()
    years_df, years_err = build_publications_by_year_df(bundle.works)
    assert years_err is None
    assert list(years_df["year"]) == [2022, 2024]

    topics_df, topics_err = build_top_topics_df(bundle.works)
    assert topics_err is None
    assert not topics_df.empty

    funders_df, funders_err = build_top_funders_df(bundle.awards)
    assert funders_err is None
    assert len(funders_df) == 2

    # Adequacy guard when fewer than 2 dated works exist
    _, small_err = build_publications_by_year_df(bundle.works[:1])
    assert small_err is not None


def test_csv_exports_and_formula_sanitization() -> None:
    bundle = _sample_bundle()
    bundle.works[0].title = "=SUM(A1:A2)"

    works_csv = works_to_csv_bytes(bundle.works).decode("utf-8")
    assert "'=SUM(A1:A2)" in works_csv
    assert "OpenAlex ID" in works_csv

    awards_csv = awards_to_csv_bytes(bundle.awards).decode("utf-8")
    assert "National Science Foundation" in awards_csv
    assert "Recorded Research Award (Historical)" in awards_csv

    comp_csv = comparison_to_csv_bytes(bundle.works[:1], bundle.awards[:1]).decode("utf-8")
    assert "Research Publication" in comp_csv
    assert "Recorded Award" in comp_csv


def test_intelligence_brief_generation_and_empty_guard() -> None:
    bundle = _sample_bundle()
    brief_md = generate_intelligence_brief(bundle, as_plain_text=False)
    assert brief_md is not None
    assert "Artificial Intelligence" in brief_md
    assert "National Science Foundation" in brief_md
    assert "not confirmation of currently open funding calls" in brief_md
    assert "https://doi.org/10.1000/ai-energy-2024" in brief_md

    empty_bundle = DiscoveryBundle(
        query="EmptyTopic",
        retrieved_at_utc="2026-12-04 06:00 UTC",
        scope="All",
        year_start=None,
        year_end=None,
    )
    assert generate_intelligence_brief(empty_bundle) is None
