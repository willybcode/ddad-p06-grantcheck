"""Frankfurter exchange-rate client with an on-disk response cache."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import requests

BASE_URL = "https://api.frankfurter.dev/v1"


class ApiError(RuntimeError):
    """A clear, user-facing API/cache error."""


@dataclass(frozen=True)
class Rate:
    currency: str
    request_date: date
    rate_date: date
    rate_to_huf: Decimal


def _parse_rate_date(payload: dict, cache_path: Path | None = None) -> date:
    raw = payload.get("date")
    if not isinstance(raw, str):
        where = f" in {cache_path}" if cache_path else ""
        raise ApiError(f"Frankfurter response has no date{where}")
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        where = f" in {cache_path}" if cache_path else ""
        raise ApiError(f"Frankfurter response has an invalid date {raw!r}{where}") from exc


def _parse_huf_rate(payload: dict, cache_path: Path | None = None) -> Decimal:
    rates = payload.get("rates")
    if not isinstance(rates, dict) or "HUF" not in rates:
        where = f" in {cache_path}" if cache_path else ""
        raise ApiError(f"Frankfurter response has no HUF rate{where}")
    try:
        rate = Decimal(str(rates["HUF"]))
    except (InvalidOperation, ValueError) as exc:
        where = f" in {cache_path}" if cache_path else ""
        raise ApiError(f"Frankfurter returned an invalid HUF rate{where}") from exc
    if not rate.is_finite() or rate <= 0:
        where = f" in {cache_path}" if cache_path else ""
        raise ApiError(f"Frankfurter returned a non-positive HUF rate{where}")
    return rate


class FrankfurterClient:
    """Fetch and cache the HUF rate of one claim currency on one date."""

    def __init__(
        self,
        cache_dir: Path,
        *,
        timeout: float = 15.0,
        session: requests.Session | None = None,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.timeout = timeout
        self.session = session or requests.Session()

    def _cache_path(self, currency: str, request_date: date) -> Path:
        return self.cache_dir / f"{currency}_{request_date.isoformat()}.json"

    def _fetch(self, currency: str, request_date: date) -> dict:
        url = f"{BASE_URL}/{request_date.isoformat()}?base={currency}&symbols=HUF"
        try:
            response = self.session.get(url, timeout=self.timeout)
        except requests.RequestException as exc:
            raise ApiError(
                f"Frankfurter request failed for {currency} {request_date}: {exc}"
            ) from exc

        if response.status_code != 200:
            raise ApiError(
                f"Frankfurter returned HTTP {response.status_code} for {currency} {request_date} "
                f"({url})"
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise ApiError(
                f"Frankfurter returned invalid JSON for {currency} {request_date}"
            ) from exc
        if not isinstance(payload, dict):
            raise ApiError(
                f"Frankfurter returned an unexpected payload for {currency} {request_date}"
            )

        # Validate before writing, so a bad response never becomes a poisoned cache.
        _parse_rate_date(payload)
        _parse_huf_rate(payload)

        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cache_path = self._cache_path(currency, request_date)
        cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return payload

    def get_rate(self, currency: str, request_date: date) -> Rate:
        if currency == "HUF":
            return Rate(
                currency=currency,
                request_date=request_date,
                rate_date=request_date,
                rate_to_huf=Decimal("1"),
            )

        cache_path = self._cache_path(currency, request_date)
        if cache_path.exists():
            try:
                payload = json.loads(cache_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ApiError(
                    f"Cached Frankfurter response is unreadable: {cache_path}. Delete it and rerun."
                ) from exc
            if not isinstance(payload, dict):
                raise ApiError(
                    f"Cached Frankfurter response is invalid: {cache_path}. Delete it and rerun."
                )
        else:
            payload = self._fetch(currency, request_date)

        return Rate(
            currency=currency,
            request_date=request_date,
            rate_date=_parse_rate_date(payload, cache_path),
            rate_to_huf=_parse_huf_rate(payload, cache_path),
        )
