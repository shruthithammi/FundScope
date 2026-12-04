"""Funding intelligence filtering, funder aggregation, and currency-safe summaries."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from src.api.response_parser import AwardRecord
from src.utils.formatting import NOT_AVAILABLE, format_currency_amount


@dataclass(frozen=True)
class CurrencySummary:
    """Aggregated funding amounts for a single native currency."""

    currency: str
    award_count: int
    total_amount: float
    average_amount: float
    min_amount: float
    max_amount: float
    total_display: str
    average_display: str


@dataclass(frozen=True)
class FunderFrequency:
    """Count of recorded awards per funding organization."""

    funder_name: str
    funder_id: str
    award_count: int


def filter_and_sort_awards(
    awards: list[AwardRecord],
    funder_filter: str = "All Funders",
    only_with_amount: bool = False,
    sort_by: str = "Topic Relevance",
) -> list[AwardRecord]:
    """Filter and sort recorded award records locally."""
    filtered = list(awards)

    if funder_filter and funder_filter != "All Funders":
        filtered = [a for a in filtered if a.funder_name == funder_filter]

    if only_with_amount:
        filtered = [a for a in filtered if a.amount is not None]

    if sort_by == "Highest Amount (USD equiv. / Native)":
        filtered.sort(
            key=lambda a: (a.amount_usd if a.amount_usd is not None else (a.amount or -1.0)),
            reverse=True,
        )
    elif sort_by == "Newest Start Year":
        filtered.sort(key=lambda a: a.start_year or 0, reverse=True)
    elif sort_by == "Most Linked Outputs":
        filtered.sort(key=lambda a: a.funded_outputs_count or -1, reverse=True)
    else:
        filtered.sort(key=lambda a: a.topic_relevance_score, reverse=True)

    return filtered


def summarize_top_funders(awards: list[AwardRecord], top_n: int = 10) -> list[FunderFrequency]:
    """Count the most frequent funders appearing in the retrieved awards."""
    counts: Counter[tuple[str, str]] = Counter()
    for award in awards:
        if award.funder_name and award.funder_name != NOT_AVAILABLE:
            counts[(award.funder_name, award.funder_id)] += 1

    ranked = counts.most_common(top_n)
    return [
        FunderFrequency(funder_name=name, funder_id=fid, award_count=count)
        for (name, fid), count in ranked
    ]


def summarize_award_amounts_by_currency(awards: list[AwardRecord]) -> list[CurrencySummary]:
    """Compute award amount statistics grouped strictly by native currency.

    Awards without numeric amounts or currency codes are excluded rather than
    invented or combined across incompatible currencies.
    """
    grouped: dict[str, list[float]] = defaultdict(list)
    for award in awards:
        if award.amount is not None and award.currency:
            grouped[award.currency.upper()].append(award.amount)

    summaries: list[CurrencySummary] = []
    for currency, values in sorted(grouped.items(), key=lambda kv: len(kv[1]), reverse=True):
        total = sum(values)
        avg = total / len(values)
        summaries.append(
            CurrencySummary(
                currency=currency,
                award_count=len(values),
                total_amount=total,
                average_amount=avg,
                min_amount=min(values),
                max_amount=max(values),
                total_display=format_currency_amount(total, currency),
                average_display=format_currency_amount(avg, currency),
            )
        )
    return summaries
