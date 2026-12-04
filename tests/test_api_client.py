"""Offline tests for OpenAlexClient error handling and bounded retries."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
import requests

from src.api.openalex_client import OpenAlexAPIError, OpenAlexClient


def _mock_response(status_code: int, json_data=None, headers=None, json_error: bool = False) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    resp.headers = headers or {}
    if json_error:
        resp.json.side_effect = ValueError("Invalid JSON")
    else:
        resp.json.return_value = json_data
    return resp


def test_search_works_success_and_no_results() -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.return_value = _mock_response(
        200,
        json_data={"meta": {"count": 0, "page": 1, "per_page": 15}, "results": []},
    )
    client = OpenAlexClient(session=session)
    res = client.search_works("NonexistentTopic12345", per_page=15, year_start=2020, year_end=2024)

    assert res.total_count == 0
    assert res.results == []
    assert res.endpoint == "works"
    called_params = session.get.call_args.kwargs["params"]
    assert called_params["filter"] == "publication_year:2020-2024"


def test_timeout_exception_mapped_gracefully() -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.side_effect = requests.Timeout("timed out")
    client = OpenAlexClient(session=session)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_works("Artificial Intelligence")

    assert exc_info.value.code == "timeout"
    assert "timed out" in exc_info.value.user_message.lower()


def test_connection_error_mapped_gracefully() -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.side_effect = requests.ConnectionError("offline")
    client = OpenAlexClient(session=session)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_awards("Climate Change")

    assert exc_info.value.code == "connection_error"
    assert "internet" in exc_info.value.next_steps.lower()


@patch("src.api.openalex_client.time.sleep", return_value=None)
def test_http_429_bounded_retries_then_raises(mock_sleep: MagicMock) -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.return_value = _mock_response(429, headers={"Retry-After": "1"})
    client = OpenAlexClient(session=session, max_retries=2)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_works("Cybersecurity")

    assert exc_info.value.code == "rate_limit"
    assert exc_info.value.status_code == 429
    assert session.get.call_count == 3
    assert mock_sleep.call_count == 2


@patch("src.api.openalex_client.time.sleep", return_value=None)
def test_http_500_bounded_retries_then_raises(mock_sleep: MagicMock) -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.return_value = _mock_response(500)
    client = OpenAlexClient(session=session, max_retries=1)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_funders("NSF")

    assert exc_info.value.code == "server_error"
    assert exc_info.value.status_code == 500
    assert session.get.call_count == 2
    assert mock_sleep.call_count == 1


def test_http_400_no_retry() -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.return_value = _mock_response(400)
    client = OpenAlexClient(session=session, max_retries=2)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_works("bad")

    assert exc_info.value.code == "client_error"
    assert session.get.call_count == 1


def test_invalid_json_and_unexpected_payload_structure() -> None:
    session = MagicMock(spec=requests.Session)
    session.headers = {}
    session.get.return_value = _mock_response(200, json_error=True)
    client = OpenAlexClient(session=session)

    with pytest.raises(OpenAlexAPIError) as exc_info:
        client.search_works("AI")
    assert exc_info.value.code == "invalid_response"

    session.get.return_value = _mock_response(200, json_data={"unexpected": "dict"})
    with pytest.raises(OpenAlexAPIError) as exc_info2:
        client.search_works("AI")
    assert exc_info2.value.code == "invalid_response"
