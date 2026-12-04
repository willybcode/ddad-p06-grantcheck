from __future__ import annotations

import csv
from datetime import date, timedelta
from decimal import Decimal

from src.models import ClaimRecord, ExtractionRecord, ReviewRecord
from src.tuning import rule_precision, write_tuned_outputs


def claim(claim_id: str, days: int) -> ClaimRecord:
    return ClaimRecord(
        claim_id=claim_id,
        participant_id="MP01",
        category_code="TRAVEL",
        expense_date=date(2026, 6, 1),
        submitted_date=date(2026, 6, 1) + timedelta(days=days),
        amount=Decimal("100"),
        currency="HUF",
        claim_note="note",
        amount_huf=1000,
        days_to_submit=days,
    )


PARTICIPANTS = {
    "MP01": {
        "ParticipantID": "MP01",
        "ParticipantAlias": "Alice",
        "Department": "Informatics",
        "Role": "Staff",
        "MobilityBudgetHUF": "100000",
    }
}
CATEGORIES = {"TRAVEL": {"CategoryCode": "TRAVEL", "CategoryName": "Travel", "CapHUF": "5000"}}
EXTRACTIONS = [
    ExtractionRecord("CL-1", "original", False, False, "ok"),
    ExtractionRecord("CL-2", "original", False, False, "ok"),
]
REVIEWS = [
    ReviewRecord("CL-1", "FalsePositive", "tolerated", ()),
    ReviewRecord("CL-2", "Confirmed", "late", ("LATE_SUBMISSION",)),
]


def test_rule_precision_counts():
    from src.rules import R3, evaluate_rules

    flags, _ = evaluate_rules(
        [claim("CL-1", 35), claim("CL-2", 50)],
        EXTRACTIONS,
        PARTICIPANTS,
        CATEGORIES,
        late_days=30,
    )
    assert rule_precision(flags, REVIEWS, R3) == (2, 1, 1, 0.5)


def test_write_tuned_outputs(tmp_path):
    result = write_tuned_outputs(
        claims=[claim("CL-1", 35), claim("CL-2", 50)],
        extractions=EXTRACTIONS,
        participants=PARTICIPANTS,
        categories=CATEGORIES,
        reviews=REVIEWS,
        output_dir=tmp_path,
        late_days=45,
    )
    assert result == {
        "before_flags": 2,
        "after_flags": 1,
        "before_cases": 2,
        "after_cases": 1,
    }

    with (tmp_path / "tuned" / "flags.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["RecordID"] for row in rows] == ["CL-2"]

    with (tmp_path / "tuning_before_after.csv").open(newline="", encoding="utf-8") as handle:
        table = list(csv.DictReader(handle))
    assert table[0] == {
        "Version": "before",
        "RuleID": "R3",
        "Setting": "late_days = 30",
        "RuleFlags": "2",
        "ConfirmedFlags": "1",
        "NotConfirmedFlags": "1",
        "Precision": "0.50",
        "TotalCases": "2",
    }
    assert table[1] == {
        "Version": "after",
        "RuleID": "R3",
        "Setting": "late_days = 45",
        "RuleFlags": "1",
        "ConfirmedFlags": "1",
        "NotConfirmedFlags": "0",
        "Precision": "1.00",
        "TotalCases": "1",
    }
