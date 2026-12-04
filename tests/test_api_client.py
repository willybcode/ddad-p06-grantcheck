from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
import requests

from src.api_client import ApiError, FrankfurterClient

EUR_PAYLOAD = {
    "amount": 1.0,
    "base": "EUR",
    "date": "2026-07-14",
    "rates": {"HUF": 400.0},
}


class FakeResponse:
    def __init__(self, status_code: int = 200, payload=None, invalid_json: bool = False):
        self.status_code = status_code
        self._payload = payload
        self._invalid_json = invalid_json

    def json(self):
        if self._invalid_json:
            raise ValueError("not json")
        return self._payload


class FakeSession:
    def __init__(self, response=None, error: Exception | None = None):
        self.response = response or FakeResponse(payload=EUR_PAYLOAD)
        self.error = error
        self.calls: list[tuple[str, float | None]] = []

    def get(self, url: str, timeout: float | None = None):
        self.calls.append((url, timeout))
        if self.error:
            raise self.error
        return self.response


def test_fetches_and_caches(tmp_path):
    session = FakeSession()
    client = FrankfurterClient(tmp_path / "cache", timeout=9, session=session)

    first = client.get_rate("EUR", date(2026, 7, 14))
    second = client.get_rate("EUR", date(2026, 7, 14))

    assert first == second
    assert first.rate_date == date(2026, 7, 14)
    assert first.rate_to_huf == Decimal("400.0")
    assert len(session.calls) == 1
    assert session.calls[0][1] == 9
    assert (tmp_path / "cache" / "EUR_2026-07-14.json").exists()


def test_weekend_uses_returned_rate_date(tmp_path):
    payload = {
        "amount": 1.0,
        "base": "EUR",
        "date": "2026-07-10",
        "rates": {"HUF": 395.5},
    }
    session = FakeSession(FakeResponse(payload=payload))
    client = FrankfurterClient(tmp_path / "cache", session=session)

    rate = client.get_rate("EUR", date(2026, 7, 12))

    assert rate.request_date == date(2026, 7, 12)
    assert rate.rate_date == date(2026, 7, 10)
    assert rate.rate_to_huf == Decimal("395.5")


def test_huf_needs_no_api_call(tmp_path):
    session = FakeSession()
    client = FrankfurterClient(tmp_path / "cache", session=session)

    rate = client.get_rate("HUF", date(2026, 7, 14))

    assert rate.rate_to_huf == Decimal("1")
    assert rate.rate_date == date(2026, 7, 14)
    assert session.calls == []
    assert not (tmp_path / "cache").exists()


def test_http_error_is_clear(tmp_path):
    session = FakeSession(FakeResponse(status_code=503))
    client = FrankfurterClient(tmp_path / "cache", session=session)

    with pytest.raises(ApiError, match="HTTP 503"):
        client.get_rate("EUR", date(2026, 7, 14))


def test_timeout_is_clear(tmp_path):
    session = FakeSession(error=requests.Timeout("slow"))
    client = FrankfurterClient(tmp_path / "cache", session=session)

    with pytest.raises(ApiError, match="request failed"):
        client.get_rate("EUR", date(2026, 7, 14))


def test_invalid_payload_is_rejected_before_cache_write(tmp_path):
    session = FakeSession(FakeResponse(payload={"date": "2026-07-14", "rates": {}}))
    client = FrankfurterClient(tmp_path / "cache", session=session)

    with pytest.raises(ApiError, match="no HUF rate"):
        client.get_rate("EUR", date(2026, 7, 14))
    assert not (tmp_path / "cache" / "EUR_2026-07-14.json").exists()


def test_corrupt_cache_is_reported(tmp_path):
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    (cache_dir / "EUR_2026-07-14.json").write_text("{not json", encoding="utf-8")
    client = FrankfurterClient(cache_dir, session=FakeSession())

    with pytest.raises(ApiError, match="Delete it"):
        client.get_rate("EUR", date(2026, 7, 14))
