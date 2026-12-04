"""Defensive parsers converting raw OpenAlex JSON records into typed models."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from src.utils.formatting import (
    NOT_AVAILABLE,
    format_award_period,
    format_currency_amount,
    safe_text,
)


@dataclass
class WorkRecord:
    """Normalized research publication record from OpenAlex /works."""

    record_id: str
    openalex_url: str
    title: str
    publication_year: Optional[int]
    publication_date: str
    authors: list[str]
    authors_display: str
    primary_topic: str
    topics: list[str]
    venue: str
    cited_by_count: int
    is_open_access: Optional[bool]
    oa_status: str
    doi_url: str
    source_url: str
    funders_mentioned: list[str]
    abstract: str
    api_relevance_score: Optional[float]
    topic_relevance_score: float = 0.0
    relevance_explanation: str = ""


@dataclass
class AwardRecord:
    """Normalized recorded research award from OpenAlex /awards."""

    record_id: str
    openalex_url: str
    title: str
    description: str
    funder_award_id: str
    funder_id: str
    funder_name: str
    amount: Optional[float]
    currency: str
    amount_usd: Optional[float]
    amount_display: str
    start_date: str
    end_date: str
    start_year: Optional[int]
    end_year: Optional[int]
    period_display: str
    principal_investigator: str
    lead_institution: str
    recipient_countries: list[str]
    funding_type: str
    funder_scheme: str
    primary_topic: str
    funded_outputs_count: Optional[int]
    doi_url: str
    landing_page_url: str
    source_url: str
    api_relevance_score: Optional[float]
    topic_relevance_score: float = 0.0
    relevance_explanation: str = ""


@dataclass
class FunderRecord:
    """Normalized funding organization record from OpenAlex /funders."""

    record_id: str
    openalex_url: str
    name: str
    country_code: str
    description: str
    homepage_url: str
    awards_count: Optional[int]
    works_count: Optional[int]
    cited_by_count: Optional[int]
    h_index: Optional[int]
    alternate_titles: list[str] = field(default_factory=list)


def _short_id(openalex_id: Optional[str]) -> str:
    text = safe_text(openalex_id, fallback="")
    if not text:
        return ""
    return text.rstrip("/").split("/")[-1]


def _safe_int(value: Any) -> Optional[int]:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _safe_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalize_url(url_value: Any) -> str:
    text = safe_text(url_value, fallback="")
    if not text:
        return ""
    if text.startswith("http://") or text.startswith("https://"):
        return text
    if text.startswith("10."):
        return f"https://doi.org/{text}"
    return ""


def reconstruct_abstract(inverted_index: Any) -> str:
    """Reconstruct readable abstract text from OpenAlex abstract_inverted_index."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return ""

    positioned_tokens: list[tuple[int, str]] = []
    for word, positions in inverted_index.items():
        if not isinstance(word, str) or not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and pos >= 0:
                positioned_tokens.append((pos, word))

    if not positioned_tokens:
        return ""

    positioned_tokens.sort(key=lambda pair: pair[0])
    return " ".join(word for _, word in positioned_tokens).strip()


def parse_work(raw: Any) -> Optional[WorkRecord]:
    """Safely parse a raw OpenAlex /works object into a WorkRecord."""
    if not isinstance(raw, dict):
        return None

    openalex_url = _normalize_url(raw.get("id"))
    record_id = _short_id(openalex_url) or safe_text(raw.get("id"), fallback="unknown-work")
    title = safe_text(raw.get("display_name") or raw.get("title"), fallback="Untitled Publication")

    pub_year = _safe_int(raw.get("publication_year"))
    pub_date = safe_text(raw.get("publication_date"), fallback=str(pub_year) if pub_year else NOT_AVAILABLE)

    # Authors
    authors: list[str] = []
    raw_authorships = raw.get("authorships")
    if isinstance(raw_authorships, list):
        for authorship in raw_authorships[:6]:
            if not isinstance(authorship, dict):
                continue
            author_obj = authorship.get("author")
            if isinstance(author_obj, dict):
                name = safe_text(author_obj.get("display_name"), fallback="")
                if name:
                    authors.append(name)
    if authors:
        authors_display = ", ".join(authors[:3])
        if len(authors) > 3:
            authors_display = f"{authors_display} (+{len(authors) - 3} more)"
    else:
        authors_display = NOT_AVAILABLE

    # Topics
    primary_topic_obj = raw.get("primary_topic")
    primary_topic = (
        safe_text(primary_topic_obj.get("display_name"), fallback=NOT_AVAILABLE)
        if isinstance(primary_topic_obj, dict)
        else NOT_AVAILABLE
    )

    topics: list[str] = []
    raw_topics = raw.get("topics")
    if isinstance(raw_topics, list):
        for item in raw_topics[:5]:
            if isinstance(item, dict):
                t_name = safe_text(item.get("display_name"), fallback="")
                if t_name and t_name not in topics:
                    topics.append(t_name)
    if primary_topic != NOT_AVAILABLE and primary_topic not in topics:
        topics.insert(0, primary_topic)

    # Venue & landing URL
    venue = NOT_AVAILABLE
    landing_url = ""
    primary_location = raw.get("primary_location")
    if isinstance(primary_location, dict):
        landing_url = _normalize_url(primary_location.get("landing_page_url"))
        source_obj = primary_location.get("source")
        if isinstance(source_obj, dict):
            venue = safe_text(source_obj.get("display_name"), fallback=NOT_AVAILABLE)

    # Open access
    oa_obj = raw.get("open_access")
    is_oa: Optional[bool] = None
    oa_status = NOT_AVAILABLE
    if isinstance(oa_obj, dict):
        if isinstance(oa_obj.get("is_oa"), bool):
            is_oa = oa_obj.get("is_oa")
        oa_status = safe_text(oa_obj.get("oa_status"), fallback=NOT_AVAILABLE)

    # Funders mentioned on work
    funders_mentioned: list[str] = []
    raw_funders = raw.get("funders")
    if isinstance(raw_funders, list):
        for funder_item in raw_funders:
            if isinstance(funder_item, dict):
                f_name = safe_text(funder_item.get("display_name"), fallback="")
                if f_name and f_name not in funders_mentioned:
                    funders_mentioned.append(f_name)

    doi_url = _normalize_url(raw.get("doi"))
    source_url = doi_url or landing_url or openalex_url
    abstract_text = reconstruct_abstract(raw.get("abstract_inverted_index"))
    cited_by = _safe_int(raw.get("cited_by_count"))

    return WorkRecord(
        record_id=record_id,
        openalex_url=openalex_url,
        title=title,
        publication_year=pub_year,
        publication_date=pub_date,
        authors=authors,
        authors_display=authors_display,
        primary_topic=primary_topic,
        topics=topics,
        venue=venue,
        cited_by_count=cited_by if cited_by is not None else 0,
        is_open_access=is_oa,
        oa_status=oa_status,
        doi_url=doi_url,
        source_url=source_url,
        funders_mentioned=funders_mentioned,
        abstract=abstract_text if abstract_text else NOT_AVAILABLE,
        api_relevance_score=_safe_float(raw.get("relevance_score")),
    )


def parse_award(raw: Any) -> Optional[AwardRecord]:
    """Safely parse a raw OpenAlex /awards object into an AwardRecord."""
    if not isinstance(raw, dict):
        return None

    openalex_url = _normalize_url(raw.get("id"))
    record_id = _short_id(openalex_url) or safe_text(raw.get("id"), fallback="unknown-award")
    title = safe_text(raw.get("display_name"), fallback="Untitled Recorded Award")
    description = safe_text(raw.get("description"), fallback=NOT_AVAILABLE)
    funder_award_id = safe_text(raw.get("funder_award_id"), fallback=NOT_AVAILABLE)

    funder_obj = raw.get("funder")
    funder_id = ""
    funder_name = NOT_AVAILABLE
    if isinstance(funder_obj, dict):
        funder_id = _short_id(funder_obj.get("id"))
        funder_name = safe_text(funder_obj.get("display_name"), fallback=NOT_AVAILABLE)

    amount = _safe_float(raw.get("amount"))
    currency = safe_text(raw.get("currency"), fallback="")
    amount_usd = _safe_float(raw.get("amount_usd"))
    amount_display = format_currency_amount(amount, currency)

    start_date = safe_text(raw.get("start_date"), fallback="")
    end_date = safe_text(raw.get("end_date"), fallback="")
    start_year = _safe_int(raw.get("start_year"))
    end_year = _safe_int(raw.get("end_year"))
    period_display = format_award_period(start_date, end_date, start_year, end_year)

    # Principal investigator & affiliation
    pi_name = NOT_AVAILABLE
    lead_inst = NOT_AVAILABLE
    pi_obj = raw.get("lead_investigator")
    if isinstance(pi_obj, dict):
        given = safe_text(pi_obj.get("given_name"), fallback="")
        family = safe_text(pi_obj.get("family_name"), fallback="")
        author_obj = pi_obj.get("author")
        author_name = (
            safe_text(author_obj.get("display_name"), fallback="")
            if isinstance(author_obj, dict)
            else ""
        )
        full_name = f"{given} {family}".strip() or author_name
        if full_name:
            pi_name = full_name

        affil = pi_obj.get("affiliation")
        if isinstance(affil, dict):
            affil_name = safe_text(affil.get("name"), fallback="")
            if affil_name:
                lead_inst = affil_name

    # Fallback institution from recipients list
    countries: list[str] = []
    raw_recipients = raw.get("recipients")
    if isinstance(raw_recipients, list):
        for rec in raw_recipients:
            if not isinstance(rec, dict):
                continue
            if lead_inst == NOT_AVAILABLE:
                rec_name = safe_text(rec.get("display_name"), fallback="")
                if rec_name:
                    lead_inst = rec_name
            c_code = safe_text(rec.get("country_code"), fallback="").upper()
            if c_code and c_code not in countries:
                countries.append(c_code)

    topic_obj = raw.get("primary_topic")
    primary_topic = (
        safe_text(topic_obj.get("display_name"), fallback=NOT_AVAILABLE)
        if isinstance(topic_obj, dict)
        else NOT_AVAILABLE
    )

    doi_url = _normalize_url(raw.get("doi"))
    landing_url = _normalize_url(raw.get("landing_page_url"))
    source_url = landing_url or doi_url or openalex_url

    return AwardRecord(
        record_id=record_id,
        openalex_url=openalex_url,
        title=title,
        description=description,
        funder_award_id=funder_award_id,
        funder_id=funder_id,
        funder_name=funder_name,
        amount=amount,
        currency=currency,
        amount_usd=amount_usd,
        amount_display=amount_display,
        start_date=start_date or NOT_AVAILABLE,
        end_date=end_date or NOT_AVAILABLE,
        start_year=start_year,
        end_year=end_year,
        period_display=period_display,
        principal_investigator=pi_name,
        lead_institution=lead_inst,
        recipient_countries=countries,
        funding_type=safe_text(raw.get("funding_type"), fallback=NOT_AVAILABLE),
        funder_scheme=safe_text(raw.get("funder_scheme"), fallback=NOT_AVAILABLE),
        primary_topic=primary_topic,
        funded_outputs_count=_safe_int(raw.get("funded_outputs_count")),
        doi_url=doi_url,
        landing_page_url=landing_url,
        source_url=source_url,
        api_relevance_score=_safe_float(raw.get("relevance_score")),
    )


def parse_funder(raw: Any) -> Optional[FunderRecord]:
    """Safely parse a raw OpenAlex /funders object into a FunderRecord."""
    if not isinstance(raw, dict):
        return None

    openalex_url = _normalize_url(raw.get("id"))
    record_id = _short_id(openalex_url) or safe_text(raw.get("id"), fallback="unknown-funder")
    name = safe_text(raw.get("display_name"), fallback="Unnamed Funding Organization")

    alt_raw = raw.get("alternate_titles")
    alt_titles = (
        [str(item).strip() for item in alt_raw if isinstance(item, str) and item.strip()]
        if isinstance(alt_raw, list)
        else []
    )

    stats = raw.get("summary_stats")
    h_index = _safe_int(stats.get("h_index")) if isinstance(stats, dict) else None

    return FunderRecord(
        record_id=record_id,
        openalex_url=openalex_url,
        name=name,
        country_code=safe_text(raw.get("country_code"), fallback=NOT_AVAILABLE).upper()
        if raw.get("country_code")
        else NOT_AVAILABLE,
        description=safe_text(raw.get("description"), fallback=NOT_AVAILABLE),
        homepage_url=_normalize_url(raw.get("homepage_url")),
        awards_count=_safe_int(raw.get("awards_count")),
        works_count=_safe_int(raw.get("works_count")),
        cited_by_count=_safe_int(raw.get("cited_by_count")),
        h_index=h_index,
        alternate_titles=alt_titles[:5],
    )


def parse_works_list(raw_items: list[Any]) -> list[WorkRecord]:
    """Parse a list of raw OpenAlex work dictionaries, skipping invalid entries."""
    parsed: list[WorkRecord] = []
    for item in raw_items:
        record = parse_work(item)
        if record is not None:
            parsed.append(record)
    return parsed


def parse_awards_list(raw_items: list[Any]) -> list[AwardRecord]:
    """Parse a list of raw OpenAlex award dictionaries, skipping invalid entries."""
    parsed: list[AwardRecord] = []
    for item in raw_items:
        record = parse_award(item)
        if record is not None:
            parsed.append(record)
    return parsed


def parse_funders_list(raw_items: list[Any]) -> list[FunderRecord]:
    """Parse a list of raw OpenAlex funder dictionaries, skipping invalid entries."""
    parsed: list[FunderRecord] = []
    for item in raw_items:
        record = parse_funder(item)
        if record is not None:
            parsed.append(record)
    return parsed
