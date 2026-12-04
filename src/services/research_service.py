"""Research discovery orchestration, work filtering, and explainable relevance scoring."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from src.api.openalex_client import OpenAlexAPIError, OpenAlexClient
from src.api.response_parser import (
    AwardRecord,
    FunderRecord,
    WorkRecord,
    parse_awards_list,
    parse_funders_list,
    parse_works_list,
)
from src.utils.formatting import NOT_AVAILABLE


@dataclass
class DiscoveryBundle:
    """Complete result bundle from a bounded live OpenAlex search."""

    query: str
    retrieved_at_utc: str
    scope: str
    year_start: Optional[int]
    year_end: Optional[int]
    works: list[WorkRecord] = field(default_factory=list)
    awards: list[AwardRecord] = field(default_factory=list)
    funders: list[FunderRecord] = field(default_factory=list)
    works_total_count: int = 0
    awards_total_count: int = 0
    funders_total_count: int = 0
    max_latency_ms: int = 0
    is_slow_response: bool = False
    endpoint_warnings: list[str] = field(default_factory=list)
    from_cache: bool = False


def _tokenize(text: str) -> list[str]:
    return [tok for tok in re.findall(r"[a-z0-9]+", text.lower()) if len(tok) >= 2]


def compute_explainable_relevance(
    query: str,
    title: str,
    secondary_text: str,
    topic_text: str,
    api_score: Optional[float],
    max_api_score: float,
) -> tuple[float, str]:
    """Compute a transparent, rule-based topic match indicator (0-100).

    Formula (explicitly NOT an official OpenAlex metric or funding prediction):
      - 45 pts: Exact or token match in record title
      - 25 pts: Token match in abstract/description/topic metadata
      - 30 pts: Normalized OpenAlex search relevance within returned batch
    """
    tokens = _tokenize(query)
    if not tokens:
        return 0.0, "No query tokens available for scoring."

    title_lower = (title or "").lower()
    secondary_lower = (secondary_text or "").lower()
    topic_lower = (topic_text or "").lower()
    combined_meta = f"{secondary_lower} {topic_lower}"

    title_hits = sum(1 for tok in tokens if tok in title_lower)
    meta_hits = sum(1 for tok in tokens if tok in combined_meta)

    phrase_bonus = 10.0 if query.lower().strip() in title_lower else 0.0
    title_pts = min(45.0, (title_hits / len(tokens)) * 35.0 + phrase_bonus)
    meta_pts = (meta_hits / len(tokens)) * 25.0

    api_pts = 0.0
    if api_score is not None and max_api_score > 0:
        api_pts = min(30.0, max(0.0, (api_score / max_api_score) * 30.0))

    total = round(min(100.0, title_pts + meta_pts + api_pts), 1)
    explanation = (
        f"Title match {title_hits}/{len(tokens)} terms ({title_pts:.0f}/45), "
        f"abstract/topic match {meta_hits}/{len(tokens)} terms ({meta_pts:.0f}/25), "
        f"relative API rank ({api_pts:.0f}/30)"
    )
    return total, explanation


def annotate_relevance(
    query: str,
    works: list[WorkRecord],
    awards: list[AwardRecord],
) -> None:
    """Populate explainable topic relevance scores on works and awards in place."""
    max_work_api = max((w.api_relevance_score or 0.0) for w in works) if works else 0.0
    for work in works:
        score, detail = compute_explainable_relevance(
            query=query,
            title=work.title,
            secondary_text="" if work.abstract == NOT_AVAILABLE else work.abstract,
            topic_text=" ".join(work.topics),
            api_score=work.api_relevance_score,
            max_api_score=max_work_api,
        )
        work.topic_relevance_score = score
        work.relevance_explanation = detail

    max_award_api = max((a.api_relevance_score or 0.0) for a in awards) if awards else 0.0
    for award in awards:
        score, detail = compute_explainable_relevance(
            query=query,
            title=award.title,
            secondary_text="" if award.description == NOT_AVAILABLE else award.description,
            topic_text=f"{award.primary_topic} {award.funder_scheme}",
            api_score=award.api_relevance_score,
            max_api_score=max_award_api,
        )
        award.topic_relevance_score = score
        award.relevance_explanation = detail


def discover_topic(
    client: OpenAlexClient,
    query: str,
    scope: str = "All",
    year_start: Optional[int] = None,
    year_end: Optional[int] = None,
    per_page: int = 20,
) -> DiscoveryBundle:
    """Execute bounded live OpenAlex queries for works, awards, and funders."""
    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    bundle = DiscoveryBundle(
        query=query,
        retrieved_at_utc=retrieved_at,
        scope=scope,
        year_start=year_start,
        year_end=year_end,
    )

    fetch_works = scope in ("All", "Publications & Awards", "Research Publications")
    fetch_awards = scope in ("All", "Publications & Awards", "Recorded Awards")
    fetch_funders = scope in ("All", "Funders")

    latencies: list[int] = []
    errors: list[OpenAlexAPIError] = []

    if fetch_works:
        try:
            works_res = client.search_works(
                query=query,
                per_page=per_page,
                year_start=year_start,
                year_end=year_end,
            )
            bundle.works = parse_works_list(works_res.results)
            bundle.works_total_count = works_res.total_count
            latencies.append(works_res.elapsed_ms)
            if works_res.is_slow:
                bundle.is_slow_response = True
        except OpenAlexAPIError as exc:
            errors.append(exc)
            bundle.endpoint_warnings.append(f"Publications endpoint (/works): {exc.user_message}")

    if fetch_awards:
        try:
            awards_res = client.search_awards(
                query=query,
                per_page=per_page,
                year_start=year_start,
                year_end=year_end,
            )
            bundle.awards = parse_awards_list(awards_res.results)
            bundle.awards_total_count = awards_res.total_count
            latencies.append(awards_res.elapsed_ms)
            if awards_res.is_slow:
                bundle.is_slow_response = True
        except OpenAlexAPIError as exc:
            errors.append(exc)
            bundle.endpoint_warnings.append(f"Awards endpoint (/awards): {exc.user_message}")

    if fetch_funders:
        try:
            funders_res = client.search_funders(query=query, per_page=min(per_page, 10))
            bundle.funders = parse_funders_list(funders_res.results)
            bundle.funders_total_count = funders_res.total_count
            latencies.append(funders_res.elapsed_ms)
            if funders_res.is_slow:
                bundle.is_slow_response = True
        except OpenAlexAPIError as exc:
            errors.append(exc)
            bundle.endpoint_warnings.append(f"Funders endpoint (/funders): {exc.user_message}")

    # If every requested endpoint failed, raise the primary structured error cleanly
    requested_count = sum([fetch_works, fetch_awards, fetch_funders])
    if requested_count > 0 and len(errors) == requested_count:
        raise errors[0]

    bundle.max_latency_ms = max(latencies) if latencies else 0
    annotate_relevance(query=query, works=bundle.works, awards=bundle.awards)
    return bundle


def filter_and_sort_works(
    works: list[WorkRecord],
    only_open_access: bool = False,
    topic_filter: str = "All Topics",
    sort_by: str = "Topic Relevance",
) -> list[WorkRecord]:
    """Filter and sort retrieved publication records without extra API calls."""
    filtered = list(works)

    if only_open_access:
        filtered = [w for w in filtered if w.is_open_access is True]

    if topic_filter and topic_filter != "All Topics":
        filtered = [w for w in filtered if w.primary_topic == topic_filter]

    if sort_by == "Most Cited":
        filtered.sort(key=lambda w: w.cited_by_count, reverse=True)
    elif sort_by == "Newest First":
        filtered.sort(key=lambda w: w.publication_year or 0, reverse=True)
    elif sort_by == "Oldest First":
        filtered.sort(key=lambda w: w.publication_year or 9999)
    else:
        filtered.sort(key=lambda w: w.topic_relevance_score, reverse=True)

    return filtered
