"""Display and export formatting utilities for FundScope."""

from __future__ import annotations

import html
from typing import Any, Optional

NOT_AVAILABLE = "Not available"

CURRENCY_SYMBOLS = {
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "CAD": "CA$",
    "AUD": "A$",
    "CHF": "CHF ",
    "JPY": "¥",
    "CNY": "¥",
    "INR": "₹",
    "SEK": "SEK ",
    "NOK": "NOK ",
    "DKK": "DKK ",
}


def safe_text(value: Any, fallback: str = NOT_AVAILABLE) -> str:
    """Return a clean stripped string or fallback when missing/empty."""
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def escape_html(value: Any) -> str:
    """Escape text before embedding inside custom Streamlit HTML blocks."""
    return html.escape(safe_text(value, fallback=""))


def compact_html(raw_html: str) -> str:
    """Strip leading indentation and blank lines so Markdown never treats HTML as code blocks."""
    return "\n".join(line.strip() for line in raw_html.splitlines() if line.strip())


def truncate_text(text: Optional[str], max_length: int = 240) -> str:
    """Truncate long text cleanly at a word boundary."""
    cleaned = safe_text(text, fallback="")
    if not cleaned:
        return NOT_AVAILABLE
    if len(cleaned) <= max_length:
        return cleaned
    cutoff = cleaned[:max_length].rsplit(" ", 1)[0].strip()
    if not cutoff:
        cutoff = cleaned[:max_length].strip()
    return f"{cutoff}..."


def format_currency_amount(
    amount: Optional[float],
    currency: Optional[str] = None,
) -> str:
    """Format numeric award amounts strictly when real values exist."""
    if amount is None:
        return NOT_AVAILABLE
    try:
        numeric = float(amount)
    except (TypeError, ValueError):
        return NOT_AVAILABLE

    code = safe_text(currency, fallback="").upper()
    symbol = CURRENCY_SYMBOLS.get(code, f"{code} " if code else "")

    if numeric >= 1_000_000_000:
        formatted = f"{numeric / 1_000_000_000:,.2f}B"
    elif numeric >= 1_000_000:
        formatted = f"{numeric / 1_000_000:,.2f}M"
    elif numeric.is_integer():
        formatted = f"{int(numeric):,}"
    else:
        formatted = f"{numeric:,.2f}"

    if code and symbol != f"{code} ":
        return f"{symbol}{formatted} ({code})"
    return f"{symbol}{formatted}".strip()


def format_award_period(
    start_date: Optional[str],
    end_date: Optional[str],
    start_year: Optional[int],
    end_year: Optional[int],
) -> str:
    """Format an award period from available date or year fields."""
    start_label = safe_text(start_date, fallback="") or (str(start_year) if start_year else "")
    end_label = safe_text(end_date, fallback="") or (str(end_year) if end_year else "")

    if start_label and end_label:
        if start_label == end_label:
            return start_label
        return f"{start_label} to {end_label}"
    if start_label:
        return f"From {start_label}"
    if end_label:
        return f"Until {end_label}"
    return NOT_AVAILABLE


def format_compact_number(value: Optional[int | float]) -> str:
    """Format integer counts cleanly with thousands separators."""
    if value is None:
        return NOT_AVAILABLE
    try:
        num = float(value)
    except (TypeError, ValueError):
        return NOT_AVAILABLE
    if num.is_integer():
        return f"{int(num):,}"
    return f"{num:,.1f}"


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection characters in CSV exports."""
    text = safe_text(value, fallback="")
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text
