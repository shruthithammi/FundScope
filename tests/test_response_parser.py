"""Offline tests for OpenAlex response parsing with missing/null/malformed fields."""

from __future__ import annotations

import json
from pathlib import Path

from src.api.response_parser import (
    parse_award,
    parse_funder,
    parse_work,
    reconstruct_abstract,
)
from src.utils.formatting import NOT_AVAILABLE

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "test_cases.json"


def test_parse_valid_work_award_funder_from_fixtures() -> None:
    fixtures = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    work = parse_work(fixtures["sample_work_payload"])
    assert work is not None
    assert work.record_id == "W4300000001"
    assert work.publication_year == 2024
    assert work.is_open_access is True
    assert "Ada Lovelace" in work.authors_display
    assert work.abstract == "Artificial intelligence improves grid forecasting."
    assert work.funders_mentioned == ["National Science Foundation"]

    award = parse_award(fixtures["sample_award_payload"])
    assert award is not None
    assert award.record_id == "G9000000001"
    assert award.funder_name == "National Science Foundation"
    assert award.principal_investigator == "Grace Hopper"
    assert "$450,000 (USD)" == award.amount_display
    assert award.period_display == "2023-09-01 to 2026-08-31"

    funder = parse_funder(fixtures["sample_funder_payload"])
    assert funder is not None
    assert funder.name == "National Science Foundation"
    assert funder.country_code == "US"
    assert funder.h_index == 2362


def test_parse_missing_and_null_fields_safely() -> None:
    minimal_work = parse_work(
        {
            "id": "https://openalex.org/W1",
            "display_name": None,
            "title": None,
            "publication_year": None,
            "authorships": None,
            "primary_topic": None,
            "open_access": None,
            "primary_location": None,
            "abstract_inverted_index": None,
            "cited_by_count": None,
        }
    )
    assert minimal_work is not None
    assert minimal_work.title == "Untitled Publication"
    assert minimal_work.publication_year is None
    assert minimal_work.authors_display == NOT_AVAILABLE
    assert minimal_work.primary_topic == NOT_AVAILABLE
    assert minimal_work.abstract == NOT_AVAILABLE
    assert minimal_work.cited_by_count == 0

    minimal_award = parse_award(
        {
            "id": "https://openalex.org/G1",
            "display_name": "Sparse Award",
            "funder": None,
            "amount": None,
            "currency": None,
            "lead_investigator": None,
            "recipients": None,
            "start_date": None,
            "end_date": None,
            "start_year": None,
            "end_year": None,
        }
    )
    assert minimal_award is not None
    assert minimal_award.funder_name == NOT_AVAILABLE
    assert minimal_award.amount_display == NOT_AVAILABLE
    assert minimal_award.principal_investigator == NOT_AVAILABLE
    assert minimal_award.period_display == NOT_AVAILABLE


def test_parse_non_dict_and_bad_inverted_index() -> None:
    assert parse_work("not-a-dict") is None
    assert parse_award(None) is None
    assert parse_funder([1, 2, 3]) is None

    assert reconstruct_abstract(None) == ""
    assert reconstruct_abstract({"hello": "bad-pos", "world": [1, -5, "x"]}) == "world"
