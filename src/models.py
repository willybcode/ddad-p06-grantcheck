"""Typed records shared by the pipeline stages and the SQLite loaders."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class ClaimRecord:
    claim_id: str
    participant_id: str
    category_code: str
    expense_date: date
    submitted_date: date
    amount: Decimal
    currency: str
    claim_note: str
    amount_huf: int
    days_to_submit: int


@dataclass(frozen=True)
class ExtractionRecord:
    claim_id: str
    receipt_status: str | None
    personal_items_included: bool | None
    shared_with_others: bool | None
    extraction_status: str  # "ok" | "failed"


@dataclass(frozen=True)
class FlagRecord:
    claim_id: str
    rule_id: str
    reason_code: str
    severity: str
    risk_score: float


@dataclass(frozen=True)
class CaseRecord:
    case_id: str
    severity: str
    risk_score: float
    reason_codes: str
    status: str
    participant_alias: str
    category_name: str
    amount: Decimal
    currency: str
    amount_huf: int
    receipt_status: str | None


@dataclass(frozen=True)
class ReviewRecord:
    case_id: str
    review_decision: str
    reviewer_notes: str
    confirmed_codes: tuple[str, ...]
