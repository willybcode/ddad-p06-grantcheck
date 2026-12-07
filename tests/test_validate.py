from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest

from src.config import DATA_DIR
from src.validate import (
    DUPLICATE_ID,
    INVALID_DATE,
    INVALID_VALUE,
    MISSING_ID,
    UNKNOWN_REFERENCE,
    validate_claims,
    write_rejected_rows,
)

HEADER = "ClaimID,ParticipantID,CategoryCode,ExpenseDate,SubmittedDate,Amount,Currency,ClaimNote"
PARTICIPANTS = (
    "ParticipantID,ParticipantAlias,Department,Role,MobilityBudgetHUF\n"
    "MP01,Alice,Informatics,Staff,900000\n"
)
CATEGORIES = "CategoryCode,CategoryName,CapHUF\nTRAVEL,Long-distance travel,180000\n"


def write_text(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def run_claims(tmp_path: Path, claims_text: str):
    participants = write_text(tmp_path / "participants.csv", PARTICIPANTS)
    categories = write_text(tmp_path / "categories.csv", CATEGORIES)
    claims = write_text(tmp_path / "claims.csv", claims_text)
    return validate_claims(claims, participants, categories)


def test_team_reference_counts():
    report = validate_claims(
        DATA_DIR / "claims_team.csv",
        DATA_DIR / "participants.csv",
        DATA_DIR / "categories.csv",
    )
    assert report.total_count == 66
    assert report.accepted_count == 60
    assert report.rejected_count == 6


def test_solo_reference_counts():
    report = validate_claims(
        DATA_DIR / "claims_solo.csv",
        DATA_DIR / "participants.csv",
        DATA_DIR / "categories.csv",
    )
    assert report.total_count == 24
    assert report.accepted_count == 18
    assert report.rejected_count == 6


def test_team_rejected_rows_exact():
    report = validate_claims(
        DATA_DIR / "claims_team.csv",
        DATA_DIR / "participants.csv",
        DATA_DIR / "categories.csv",
    )
    assert [(r.source_row, r.record_id, r.reason_code) for r in report.rejected] == [
        (9, "", MISSING_ID),
        (21, "CL-7006", DUPLICATE_ID),
        (28, "CL-7063", UNKNOWN_REFERENCE),
        (40, "CL-7064", INVALID_DATE),
        (49, "CL-7065", INVALID_VALUE),
        (57, "CL-7066", INVALID_VALUE),
    ]


def test_team_reason_counts():
    report = validate_claims(
        DATA_DIR / "claims_team.csv",
        DATA_DIR / "participants.csv",
        DATA_DIR / "categories.csv",
    )
    assert report.reason_counts() == {
        MISSING_ID: 1,
        DUPLICATE_ID: 1,
        UNKNOWN_REFERENCE: 1,
        INVALID_DATE: 1,
        INVALID_VALUE: 2,
    }


def test_valid_row(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\nCL-1,MP01,TRAVEL,2026-06-30,2026-07-16,523.56,CHF,Flight ticket\n",
    )
    assert report.rejected == []
    assert report.accepted_count == 1
    claim = report.accepted[0]
    assert claim.source_row == 2
    assert claim.claim_id == "CL-1"
    assert claim.amount == Decimal("523.56")
    assert claim.currency == "CHF"


def test_missing_id_wins_over_invalid_date(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\n,MP01,TRAVEL,2026-02-30,2026-07-16,10,EUR,note\n",
    )
    assert [(r.source_row, r.record_id, r.reason_code) for r in report.rejected] == [
        (2, "", MISSING_ID)
    ]


def test_duplicate_after_accepted_row(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER
        + "\nCL-1,MP01,TRAVEL,2026-06-30,2026-07-16,10,EUR,first\n"
        + "CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,20,EUR,second\n",
    )
    assert report.accepted_count == 1
    assert [(r.source_row, r.record_id, r.reason_code) for r in report.rejected] == [
        (3, "CL-1", DUPLICATE_ID)
    ]


def test_duplicate_after_rejected_row(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER
        + "\nCL-1,MP01,TRAVEL,2026-02-30,2026-07-16,10,EUR,first\n"
        + "CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,20,EUR,second\n",
    )
    assert report.accepted_count == 0
    assert [(r.source_row, r.record_id, r.reason_code) for r in report.rejected] == [
        (2, "CL-1", INVALID_DATE),
        (3, "CL-1", DUPLICATE_ID),
    ]


@pytest.mark.parametrize(
    "row, reason",
    [
        ("CL-1,MP99,TRAVEL,2026-06-30,2026-07-16,10,EUR,note", UNKNOWN_REFERENCE),
        ("CL-1,,TRAVEL,2026-06-30,2026-07-16,10,EUR,note", UNKNOWN_REFERENCE),
        ("CL-1,MP01,ACCOM,2026-06-30,2026-07-16,10,EUR,note", UNKNOWN_REFERENCE),
        ("CL-1,MP01,,2026-06-30,2026-07-16,10,EUR,note", UNKNOWN_REFERENCE),
    ],
)
def test_unknown_references(tmp_path, row, reason):
    report = run_claims(tmp_path, HEADER + "\n" + row + "\n")
    assert report.rejected[0].reason_code == reason


@pytest.mark.parametrize(
    "date_value",
    ["2026-02-30", "2026-2-3", "", "30-06-2026"],
)
def test_invalid_expense_dates(tmp_path, date_value):
    report = run_claims(
        tmp_path,
        HEADER + f"\nCL-1,MP01,TRAVEL,{date_value},2026-07-16,10,EUR,note\n",
    )
    assert report.rejected[0].reason_code == INVALID_DATE


def test_invalid_submitted_date(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\nCL-1,MP01,TRAVEL,2026-06-30,2026-13-01,10,EUR,note\n",
    )
    assert report.rejected[0].reason_code == INVALID_DATE


@pytest.mark.parametrize(
    "row",
    [
        ('CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,"111,71",EUR,note'),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,0.00,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,10000000.01,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,-1,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,1e3,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,0,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,0.001,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,abc,EUR,note"),
        ("CL-1,MP01,TRAVEL,2026-06-30,2026-07-16,,EUR,note"),
    ],
)
def test_invalid_amounts(tmp_path, row):
    report = run_claims(tmp_path, HEADER + "\n" + row + "\n")
    assert report.rejected[0].reason_code == INVALID_VALUE


@pytest.mark.parametrize("currency", ["EURs", "eur", "USD", ""])
def test_invalid_currency_case_sensitive(tmp_path, currency):
    report = run_claims(
        tmp_path,
        HEADER + f"\nCL-1,MP01,TRAVEL,2026-06-30,2026-07-16,10,{currency},note\n",
    )
    assert report.rejected[0].reason_code == INVALID_VALUE


def test_future_date_is_not_rejected(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\nCL-1,MP01,TRAVEL,2030-01-01,2030-01-02,10,EUR,note\n",
    )
    assert report.rejected == []
    assert report.accepted[0].expense_date.isoformat() == "2030-01-01"


def test_first_failed_check_decides_reason(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\nCL-1,MP99,TRAVEL,bad,2026-07-16,-1,EUR,note\n",
    )
    assert report.rejected[0].reason_code == UNKNOWN_REFERENCE


def test_amount_boundaries_are_valid(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER
        + "\nCL-1,MP01,TRAVEL,2026-06-30,2026-07-16,0.01,EUR,note\n"
        + "CL-2,MP01,TRAVEL,2026-06-30,2026-07-16,10000000,EUR,note\n",
    )
    assert report.accepted_count == 2


def test_whitespace_is_stripped(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER + "\n CL-1 , MP01 , TRAVEL , 2026-06-30 , 2026-07-16 , 10.5 , EUR , note \n",
    )
    assert report.rejected == []
    claim = report.accepted[0]
    assert claim.claim_id == "CL-1"
    assert claim.participant_id == "MP01"
    assert claim.category_code == "TRAVEL"
    assert claim.currency == "EUR"


def test_write_rejected_rows(tmp_path):
    report = run_claims(
        tmp_path,
        HEADER
        + "\n,MP01,TRAVEL,2026-06-30,2026-07-16,10,EUR,note\n"
        + "CL-1,MP99,TRAVEL,2026-06-30,2026-07-16,10,EUR,note\n",
    )
    out = tmp_path / "rejected_rows.csv"
    write_rejected_rows(report.rejected, out)
    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows == [
        ["SourceRow", "RecordID", "ReasonCode"],
        ["2", "", MISSING_ID],
        ["3", "CL-1", UNKNOWN_REFERENCE],
    ]
