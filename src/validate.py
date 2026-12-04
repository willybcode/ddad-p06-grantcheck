"""Validation of the P06 claims file.

The validation order is fixed by PROJECT_RULES.md section 3.1.  The first
failed check decides the reason code and the row is rejected.
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.config import ALLOWED_CURRENCIES, AMOUNT_MAX, AMOUNT_MIN

MISSING_ID = "MISSING_ID"
DUPLICATE_ID = "DUPLICATE_ID"
UNKNOWN_REFERENCE = "UNKNOWN_REFERENCE"
INVALID_DATE = "INVALID_DATE"
INVALID_VALUE = "INVALID_VALUE"

REASON_CODES = (
    MISSING_ID,
    DUPLICATE_ID,
    UNKNOWN_REFERENCE,
    INVALID_DATE,
    INVALID_VALUE,
)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_AMOUNT_RE = re.compile(r"^\d+(\.\d+)?$")

REQUIRED_COLUMNS = (
    "ParticipantID",
    "CategoryCode",
    "ExpenseDate",
    "SubmittedDate",
    "Amount",
    "Currency",
    "ClaimNote",
)


@dataclass(frozen=True)
class AcceptedClaim:
    source_row: int
    claim_id: str
    participant_id: str
    category_code: str
    expense_date: date
    submitted_date: date
    amount: Decimal
    currency: str
    claim_note: str


@dataclass(frozen=True)
class RejectedRow:
    source_row: int
    record_id: str
    reason_code: str


@dataclass
class ValidationReport:
    accepted: list[AcceptedClaim]
    rejected: list[RejectedRow]

    @property
    def accepted_count(self) -> int:
        return len(self.accepted)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected)

    @property
    def total_count(self) -> int:
        return self.accepted_count + self.rejected_count

    def reason_counts(self) -> dict[str, int]:
        return dict(Counter(row.reason_code for row in self.rejected))


def _clean_row(row: dict[str, str | None]) -> dict[str, str]:
    return {key: (value or "").strip() for key, value in row.items()}


def is_valid_iso_date(value: str) -> bool:
    if not _DATE_RE.fullmatch(value):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def parse_amount(value: str) -> Decimal | None:
    """Return a valid amount, or None if the textual format/range is wrong."""
    if not _AMOUNT_RE.fullmatch(value):
        return None
    try:
        amount = Decimal(value)
    except InvalidOperation:
        return None
    if not amount.is_finite():
        return None
    if amount < Decimal(AMOUNT_MIN) or amount > Decimal(AMOUNT_MAX):
        return None
    return amount


def _load_keys(path: Path, key_column: str) -> set[str]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or key_column not in reader.fieldnames:
            raise ValueError(f"{path} must contain a {key_column!r} column")
        return {
            (row.get(key_column) or "").strip()
            for row in reader
            if (row.get(key_column) or "").strip()
        }


def validate_claims(
    records_path: Path,
    participants_path: Path,
    categories_path: Path,
) -> ValidationReport:
    participants = _load_keys(participants_path, "ParticipantID")
    categories = _load_keys(categories_path, "CategoryCode")

    accepted: list[AcceptedClaim] = []
    rejected: list[RejectedRow] = []
    seen_ids: set[str] = set()

    with records_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError(f"{records_path} has no header row")
        id_column = reader.fieldnames[0]
        missing_columns = [column for column in REQUIRED_COLUMNS if column not in reader.fieldnames]
        if missing_columns:
            raise ValueError(f"{records_path} is missing columns: {missing_columns}")

        for raw_row in reader:
            source_row = reader.line_num
            row = _clean_row(raw_row)
            claim_id = row[id_column]
            reason: str | None = None

            if not claim_id:
                reason = MISSING_ID
            elif claim_id in seen_ids:
                reason = DUPLICATE_ID
            else:
                # The earlier row keeps its own result.  The ID counts as seen even
                # if this row fails a later check.
                seen_ids.add(claim_id)

                participant_id = row["ParticipantID"]
                category_code = row["CategoryCode"]
                if not participant_id or participant_id not in participants:
                    reason = UNKNOWN_REFERENCE
                elif not category_code or category_code not in categories:
                    reason = UNKNOWN_REFERENCE
                elif not is_valid_iso_date(row["ExpenseDate"]) or not is_valid_iso_date(
                    row["SubmittedDate"]
                ):
                    reason = INVALID_DATE
                else:
                    amount = parse_amount(row["Amount"])
                    if amount is None or row["Currency"] not in ALLOWED_CURRENCIES:
                        reason = INVALID_VALUE

            if reason is not None:
                rejected.append(
                    RejectedRow(source_row=source_row, record_id=claim_id, reason_code=reason)
                )
                continue

            amount = parse_amount(row["Amount"])
            if amount is None:  # defensive: should be unreachable
                raise RuntimeError(f"internal validation error at source row {source_row}")
            accepted.append(
                AcceptedClaim(
                    source_row=source_row,
                    claim_id=claim_id,
                    participant_id=row["ParticipantID"],
                    category_code=row["CategoryCode"],
                    expense_date=date.fromisoformat(row["ExpenseDate"]),
                    submitted_date=date.fromisoformat(row["SubmittedDate"]),
                    amount=amount,
                    currency=row["Currency"],
                    claim_note=row["ClaimNote"],
                )
            )

    return ValidationReport(accepted=accepted, rejected=rejected)


def write_rejected_rows(rejected: list[RejectedRow], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["SourceRow", "RecordID", "ReasonCode"])
        for row in rejected:
            writer.writerow([row.source_row, row.record_id, row.reason_code])
