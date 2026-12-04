"""Tests for input and year-range validation."""

from __future__ import annotations

import json
from pathlib import Path

from src.utils.validators import validate_search_query, validate_year_range

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "test_cases.json"


def test_query_cases_from_fixture() -> None:
    cases = json.loads(DATA_PATH.read_text(encoding="utf-8"))["query_cases"]
    for case in cases:
        res = validate_search_query(case["input"])
        assert res.is_valid is case["expected_valid"], f"Failed case: {case['name']}"
        if case["expected_valid"]:
            assert res.cleaned_query == case["expected_cleaned"]
        else:
            assert res.error_title
            assert res.error_message
            assert res.suggestion


def test_none_and_too_short_and_too_long_queries() -> None:
    assert not validate_search_query(None).is_valid
    assert not validate_search_query("a").is_valid
    assert not validate_search_query("x" * 151).is_valid
    assert validate_search_query("AI").is_valid


def test_year_range_validation() -> None:
    ok, msg, bounds = validate_year_range(2020, 2024)
    assert ok and msg == "" and bounds == (2020, 2024)

    ok_bad, msg_bad, _ = validate_year_range(2025, 2020)
    assert not ok_bad
    assert "Start year" in msg_bad

    ok_bounds, msg_bounds, _ = validate_year_range(1800, 2024)
    assert not ok_bounds
    assert "1900" in msg_bounds
