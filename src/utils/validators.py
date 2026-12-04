"""Input validation helpers for FundScope searches and filters."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

MAX_QUERY_LENGTH = 150
MIN_QUERY_LENGTH = 2
MIN_VALID_YEAR = 1900


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating user search or filter input."""

    is_valid: bool
    cleaned_query: str = ""
    error_title: str = ""
    error_message: str = ""
    suggestion: str = ""
    warning_message: str = ""


def _looks_like_gibberish(text: str) -> bool:
    """Detect obvious keyboard mashing or unsearchable nonsense strings.

    Keeps false positives low: allows acronyms (AI, NLP, IoT), hyphenated
    terms (COVID-19), and non-ASCII research terms, while flagging strings
    with no alphanumeric content, repeated single characters, or long
    consonant-only tokens.
    """
    stripped = text.strip()
    alnum_chars = [ch for ch in stripped if ch.isalnum()]
    if len(alnum_chars) < MIN_QUERY_LENGTH:
        return True

    # Reject strings made only of digits (e.g., "123456") when >= 4 digits and no letters
    if not any(ch.isalpha() for ch in stripped):
        return True

    # Repeated same character (e.g., "aaaaaa", "zzzz")
    unique_alnum = {ch.lower() for ch in alnum_chars}
    if len(unique_alnum) == 1 and len(alnum_chars) >= 3:
        return True

    # Single long ASCII word with zero vowels or 6+ consecutive consonants (e.g., "zxcvbnmqwerty")
    tokens = re.findall(r"[A-Za-z]+", stripped)
    for token in tokens:
        if len(token) >= 7 and not re.search(r"[aeiouyAEIOUY]", token):
            return True
        if re.search(r"[bcdfghjklmnpqrstvwxzBCDFGHJKLMNPQRSTVWXZ]{6,}", token):
            return True

    return False


def validate_search_query(raw_query: Optional[str]) -> ValidationResult:
    """Validate and normalize a research topic search query."""
    if raw_query is None:
        return ValidationResult(
            is_valid=False,
            error_title="No search topic entered",
            error_message="Please enter a research topic before searching.",
            suggestion="Try a suggested topic like Artificial Intelligence, Climate Change, or Renewable Energy.",
        )

    # Remove control characters and collapse excessive internal whitespace
    sanitized = re.sub(r"[\x00-\x1f\x7f]+", " ", str(raw_query))
    cleaned = re.sub(r"\s+", " ", sanitized).strip()

    if not cleaned:
        return ValidationResult(
            is_valid=False,
            error_title="Empty search input",
            error_message="Your search input only contained spaces or blank characters.",
            suggestion="Enter a descriptive research topic (for example: Healthcare Technology or Cybersecurity).",
        )

    if len(cleaned) < MIN_QUERY_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_title="Search query is too short",
            error_message="Please enter at least 2 characters so OpenAlex can return meaningful records.",
            suggestion="Try a full keyword or phrase such as AI, Solar Energy, or CRISPR.",
        )

    if len(cleaned) > MAX_QUERY_LENGTH:
        return ValidationResult(
            is_valid=False,
            error_title="Search query is too long",
            error_message=f"Please keep your search topic under {MAX_QUERY_LENGTH} characters.",
            suggestion="Focus on 2 to 5 core keywords instead of a full paragraph.",
        )

    if _looks_like_gibberish(cleaned):
        return ValidationResult(
            is_valid=False,
            error_title="Unrecognized search term",
            error_message="That input does not look like a recognizable research topic.",
            suggestion="Use plain-language research terms such as Agricultural Technology, Battery Storage, or Genomics.",
        )

    warning = ""
    if len(cleaned.split()) > 8:
        warning = "Long multi-word queries can narrow results sharply. If few records appear, try 2–4 core keywords."

    return ValidationResult(
        is_valid=True,
        cleaned_query=cleaned,
        warning_message=warning,
    )


def validate_year_range(
    start_year: Optional[int],
    end_year: Optional[int],
) -> tuple[bool, str, tuple[Optional[int], Optional[int]]]:
    """Validate an optional inclusive publication/award year range."""
    current_year = datetime.now().year + 1

    if start_year is None and end_year is None:
        return True, "", (None, None)

    try:
        s_val = int(start_year) if start_year is not None else MIN_VALID_YEAR
        e_val = int(end_year) if end_year is not None else current_year
    except (TypeError, ValueError):
        return False, "Year filters must be whole numbers.", (None, None)

    if s_val < MIN_VALID_YEAR or e_val > current_year:
        return (
            False,
            f"Year range must fall between {MIN_VALID_YEAR} and {current_year}.",
            (None, None),
        )

    if s_val > e_val:
        return (
            False,
            "Start year cannot be greater than end year.",
            (None, None),
        )

    return True, "", (s_val, e_val)
