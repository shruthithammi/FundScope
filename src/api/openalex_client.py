"""Keyless OpenAlex REST API client with bounded retries and graceful errors."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Optional

import requests

BASE_URL = "https://api.openalex.org"
DEFAULT_TIMEOUT_SECONDS = 12.0
SLOW_RESPONSE_THRESHOLD_MS = 4000
MAX_PER_PAGE = 25
MAX_RETRIES = 2

WORKS_SELECT_FIELDS = ",".join(
    [
        "id",
        "doi",
        "display_name",
        "publication_year",
        "publication_date",
        "cited_by_count",
        "type",
        "authorships",
        "primary_topic",
        "topics",
        "open_access",
        "primary_location",
        "funders",
        "awards",
        "abstract_inverted_index",
        "relevance_score",
    ]
)

AWARDS_SELECT_FIELDS = ",".join(
    [
        "id",
        "display_name",
        "description",
        "funder_award_id",
        "funder",
        "amount",
        "currency",
        "amount_usd",
        "start_date",
        "end_date",
        "start_year",
        "end_year",
        "lead_investigator",
        "recipients",
        "landing_page_url",
        "doi",
        "funded_outputs_count",
        "funding_type",
        "funder_scheme",
        "primary_topic",
        "relevance_score",
    ]
)

FUNDERS_SELECT_FIELDS = ",".join(
    [
        "id",
        "display_name",
        "alternate_titles",
        "country_code",
        "description",
        "homepage_url",
        "awards_count",
        "works_count",
        "cited_by_count",
        "summary_stats",
        "relevance_score",
    ]
)


class OpenAlexAPIError(Exception):
    """Structured, user-safe API error carrying guidance for the UI."""

    def __init__(
        self,
        code: str,
        user_title: str,
        user_message: str,
        next_steps: str,
        status_code: Optional[int] = None,
    ) -> None:
        super().__init__(user_message)
        self.code = code
        self.user_title = user_title
        self.user_message = user_message
        self.next_steps = next_steps
        self.status_code = status_code


@dataclass
class OpenAlexListResult:
    """Normalized container for an OpenAlex list endpoint response."""

    endpoint: str
    results: list[dict[str, Any]]
    total_count: int
    page: int
    per_page: int
    elapsed_ms: int
    is_slow: bool
    meta: dict[str, Any] = field(default_factory=dict)


class OpenAlexClient:
    """HTTP client for OpenAlex /works, /awards, and /funders endpoints."""

    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_retries: int = MAX_RETRIES,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "FundScope/1.0 (Research Intelligence Explorer; https://openalex.org)",
                "Accept": "application/json",
            }
        )

    def _request_json(self, endpoint: str, params: dict[str, Any]) -> OpenAlexListResult:
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        attempts = self.max_retries + 1

        for attempt in range(attempts):
            started = time.monotonic()
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
            except requests.Timeout as exc:
                raise OpenAlexAPIError(
                    code="timeout",
                    user_title="OpenAlex took too long to respond",
                    user_message="The live API request timed out before data could be retrieved.",
                    next_steps="Wait a few seconds and retry, or narrow your search with a year filter.",
                ) from exc
            except requests.ConnectionError as exc:
                raise OpenAlexAPIError(
                    code="connection_error",
                    user_title="Unable to reach OpenAlex",
                    user_message="A network connection to api.openalex.org could not be established.",
                    next_steps="Check your internet connection or firewall/VPN settings and try again.",
                ) from exc
            except requests.RequestException as exc:
                raise OpenAlexAPIError(
                    code="request_error",
                    user_title="Request failed",
                    user_message="An unexpected network error occurred while contacting OpenAlex.",
                    next_steps="Retry the search in a moment.",
                ) from exc

            elapsed_ms = int((time.monotonic() - started) * 1000)
            status = response.status_code

            if status == 429:
                if attempt < self.max_retries:
                    retry_after = self._parse_retry_after(response.headers.get("Retry-After"))
                    time.sleep(min(retry_after, 2.5))
                    continue
                raise OpenAlexAPIError(
                    code="rate_limit",
                    user_title="OpenAlex rate limit reached (HTTP 429)",
                    user_message="Too many keyless requests were sent in a short period.",
                    next_steps="Wait 15–30 seconds before running another search. Cached results remain usable.",
                    status_code=429,
                )

            if 500 <= status < 600:
                if attempt < self.max_retries:
                    time.sleep(0.6 * (attempt + 1))
                    continue
                raise OpenAlexAPIError(
                    code="server_error",
                    user_title=f"OpenAlex service temporarily unavailable (HTTP {status})",
                    user_message="The OpenAlex server returned an upstream error.",
                    next_steps="This is usually temporary. Try your search again in a few moments.",
                    status_code=status,
                )

            if 400 <= status < 500:
                raise OpenAlexAPIError(
                    code="client_error",
                    user_title=f"Search request rejected by OpenAlex (HTTP {status})",
                    user_message="OpenAlex could not process the query parameters.",
                    next_steps="Simplify your search phrase or reset the year filters and try again.",
                    status_code=status,
                )

            if not (200 <= status < 300):
                raise OpenAlexAPIError(
                    code="unexpected_status",
                    user_title=f"Unexpected API status (HTTP {status})",
                    user_message="OpenAlex returned an unrecognized response status.",
                    next_steps="Please retry in a moment.",
                    status_code=status,
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise OpenAlexAPIError(
                    code="invalid_response",
                    user_title="Unexpected response format from OpenAlex",
                    user_message="The server response could not be parsed as valid JSON.",
                    next_steps="Please retry shortly; OpenAlex may be experiencing a transient gateway issue.",
                    status_code=status,
                ) from exc

            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                raise OpenAlexAPIError(
                    code="invalid_response",
                    user_title="Unexpected OpenAlex payload structure",
                    user_message="The API response did not contain the expected list of records.",
                    next_steps="Retry the query or try another topic.",
                    status_code=status,
                )

            meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
            raw_count = meta.get("count", len(payload["results"]))
            try:
                total_count = int(raw_count) if raw_count is not None else len(payload["results"])
            except (TypeError, ValueError):
                total_count = len(payload["results"])

            return OpenAlexListResult(
                endpoint=endpoint,
                results=payload["results"],
                total_count=total_count,
                page=int(meta.get("page") or params.get("page", 1)),
                per_page=int(meta.get("per_page") or params.get("per-page", MAX_PER_PAGE)),
                elapsed_ms=elapsed_ms,
                is_slow=elapsed_ms >= SLOW_RESPONSE_THRESHOLD_MS,
                meta=meta,
            )

        raise OpenAlexAPIError(
            code="server_error",
            user_title="OpenAlex request did not complete",
            user_message="Maximum retry attempts were reached without a successful response.",
            next_steps="Please try again shortly.",
        )

    @staticmethod
    def _parse_retry_after(header_value: Optional[str]) -> float:
        if not header_value:
            return 1.0
        try:
            return max(0.2, float(header_value))
        except ValueError:
            return 1.0

    def search_works(
        self,
        query: str,
        per_page: int = 20,
        page: int = 1,
        year_start: Optional[int] = None,
        year_end: Optional[int] = None,
        sort: str = "relevance_score:desc",
    ) -> OpenAlexListResult:
        """Query OpenAlex /works with bounded pagination and optional year filters."""
        bounded_per_page = max(1, min(int(per_page), MAX_PER_PAGE))
        params: dict[str, Any] = {
            "search": query,
            "per-page": bounded_per_page,
            "page": max(1, int(page)),
            "select": WORKS_SELECT_FIELDS,
        }
        if year_start is not None and year_end is not None:
            params["filter"] = f"publication_year:{int(year_start)}-{int(year_end)}"
        elif year_start is not None:
            params["filter"] = f"publication_year:>={int(year_start)}"
        elif year_end is not None:
            params["filter"] = f"publication_year:<={int(year_end)}"

        if sort:
            params["sort"] = sort

        return self._request_json("works", params)

    def search_awards(
        self,
        query: str,
        per_page: int = 20,
        page: int = 1,
        year_start: Optional[int] = None,
        year_end: Optional[int] = None,
        sort: str = "relevance_score:desc",
    ) -> OpenAlexListResult:
        """Query OpenAlex /awards for recorded research grant records."""
        bounded_per_page = max(1, min(int(per_page), MAX_PER_PAGE))
        params: dict[str, Any] = {
            "search": query,
            "per-page": bounded_per_page,
            "page": max(1, int(page)),
            "select": AWARDS_SELECT_FIELDS,
        }
        if year_start is not None and year_end is not None:
            params["filter"] = f"start_year:{int(year_start)}-{int(year_end)}"
        elif year_start is not None:
            params["filter"] = f"start_year:>={int(year_start)}"
        elif year_end is not None:
            params["filter"] = f"start_year:<={int(year_end)}"

        if sort:
            params["sort"] = sort

        return self._request_json("awards", params)

    def search_funders(
        self,
        query: str,
        per_page: int = 10,
        page: int = 1,
        sort: str = "relevance_score:desc",
    ) -> OpenAlexListResult:
        """Query OpenAlex /funders for funding organization records."""
        bounded_per_page = max(1, min(int(per_page), MAX_PER_PAGE))
        params: dict[str, Any] = {
            "search": query,
            "per-page": bounded_per_page,
            "page": max(1, int(page)),
            "select": FUNDERS_SELECT_FIELDS,
        }
        if sort:
            params["sort"] = sort

        return self._request_json("funders", params)
