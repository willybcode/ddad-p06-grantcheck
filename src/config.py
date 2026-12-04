"""Project-wide constants and scope configuration for P06 GrantCheck."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "output"

AS_OF_DATE = date(2026, 10, 30)

ALLOWED_CURRENCIES = frozenset({"EUR", "GBP", "CZK", "PLN", "CHF", "HUF"})
AMOUNT_MIN = "0.01"
AMOUNT_MAX = "10000000"


@dataclass(frozen=True)
class ScopeConfig:
    name: str
    records_file: str
    rules: tuple[str, ...]
    reports: tuple[str, ...]
    expected_rows: int
    expected_accepted: int
    expected_rejected: int


SCOPES: dict[str, ScopeConfig] = {
    "team": ScopeConfig(
        name="team",
        records_file="claims_team.csv",
        rules=("R1", "R2", "R3", "R4", "R5"),
        reports=("Q1", "Q2", "Q3", "Q4", "Q5"),
        expected_rows=66,
        expected_accepted=60,
        expected_rejected=6,
    ),
    "solo": ScopeConfig(
        name="solo",
        records_file="claims_solo.csv",
        rules=("R1", "R2", "R3"),
        reports=("Q1", "Q2"),
        expected_rows=24,
        expected_accepted=18,
        expected_rejected=6,
    ),
}


def get_scope(scope: str) -> ScopeConfig:
    try:
        return SCOPES[scope]
    except KeyError as exc:
        raise ValueError(f"Unknown scope {scope!r}; choose one of {sorted(SCOPES)}") from exc
