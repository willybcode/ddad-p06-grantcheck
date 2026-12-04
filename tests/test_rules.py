from __future__ import annotations

import csv
from datetime import date, timedelta
from decimal import Decimal

from src.api_client import Rate
from src.models import ClaimRecord, ExtractionRecord
from src.rules import (
    BUDGET_EXCEEDED,
    LATE_SUBMISSION,
    OVER_CATEGORY_CAP,
    RECEIPT_PROBLEM,
    SHARED_MEAL_OR_TRANSPORT,
    amount_huf,
    build_claim_records,
    evaluate_rules,
    write_cases,
    write_flags,
)
from src.validate import AcceptedClaim


def claim(
    claim_id: str = "CL-1",
    *,
    participant_id: str = "MP01",
    category_code: str = "TRAVEL",
    amount: str = "1000",
    amount_huf_value: int = 1000,
    days: int = 10,
    currency: str = "HUF",
) -> ClaimRecord:
    return ClaimRecord(
        claim_id=claim_id,
        participant_id=participant_id,
        category_code=category_code,
        expense_date=date(2026, 6, 1),
        submitted_date=date(2026, 6, 1) + timedelta(days=days),
        amount=Decimal(amount),
        currency=currency,
        claim_note="note",
        amount_huf=amount_huf_value,
        days_to_submit=days,
    )


def extraction(
    claim_id: str = "CL-1",
    *,
    receipt_status: str = "copy",
    personal: bool = False,
    shared: bool = False,
    status: str = "ok",
) -> ExtractionRecord:
    if status == "failed":
        return ExtractionRecord(claim_id, None, None, None, "failed")
    return ExtractionRecord(claim_id, receipt_status, personal, shared, "ok")


PARTICIPANTS = {
    "MP01": {
        "ParticipantID": "MP01",
        "ParticipantAlias": "Alice",
        "Department": "Informatics",
        "Role": "Staff",
        "MobilityBudgetHUF": "100000",
    },
    "MP02": {
        "ParticipantID": "MP02",
        "ParticipantAlias": "Bob",
        "Department": "Economics",
        "Role": "Student",
        "MobilityBudgetHUF": "100000",
    },
}
CATEGORIES = {
    "TRAVEL": {"CategoryCode": "TRAVEL", "CategoryName": "Travel", "CapHUF": "50000"},
    "MEALS": {"CategoryCode": "MEALS", "CategoryName": "Meals", "CapHUF": "25000"},
    "LOCAL": {"CategoryCode": "LOCAL", "CategoryName": "Local transport", "CapHUF": "15000"},
}


def test_amount_huf_rounds_half_up():
    assert amount_huf(Decimal("10.5"), Decimal("1")) == 11
    assert amount_huf(Decimal("10.4"), Decimal("1")) == 10
    assert amount_huf(Decimal("523.56"), Decimal("400")) == 209424


def test_build_claim_records_uses_rate_and_days():
    accepted = [
        AcceptedClaim(
            source_row=2,
            claim_id="CL-1",
            participant_id="MP01",
            category_code="TRAVEL",
            expense_date=date(2026, 6, 30),
            submitted_date=date(2026, 7, 16),
            amount=Decimal("523.56"),
            currency="CHF",
            claim_note="Flight",
        )
    ]
    rates = {
        ("CHF", date(2026, 6, 30)): Rate(
            "CHF", date(2026, 6, 30), date(2026, 6, 30), Decimal("400")
        )
    }
    [record] = build_claim_records(accepted, rates)
    assert record.amount_huf == 209424
    assert record.days_to_submit == 16


def test_r1_boundary_exact_cap_is_not_flagged():
    flags, cases = evaluate_rules(
        [claim(amount_huf_value=50000)], [extraction()], PARTICIPANTS, CATEGORIES
    )
    assert flags == []
    assert cases == []


def test_r1_above_cap_is_flagged():
    flags, _ = evaluate_rules(
        [claim(amount_huf_value=50001)], [extraction()], PARTICIPANTS, CATEGORIES
    )
    assert [f.rule_id for f in flags] == ["R1"]
    assert flags[0].reason_code == OVER_CATEGORY_CAP
    assert flags[0].severity == "High"


def test_r3_boundary_exactly_30_days_is_not_late():
    flags, _ = evaluate_rules([claim(days=30)], [extraction()], PARTICIPANTS, CATEGORIES)
    assert flags == []


def test_r3_31_days_is_late():
    flags, _ = evaluate_rules([claim(days=31)], [extraction()], PARTICIPANTS, CATEGORIES)
    assert [f.rule_id for f in flags] == ["R3"]
    assert flags[0].reason_code == LATE_SUBMISSION


def test_r2_missing_receipt():
    flags, _ = evaluate_rules(
        [claim()], [extraction(receipt_status="missing")], PARTICIPANTS, CATEGORIES
    )
    assert [f.rule_id for f in flags] == ["R2"]
    assert flags[0].reason_code == RECEIPT_PROBLEM


def test_r2_personal_items():
    flags, _ = evaluate_rules([claim()], [extraction(personal=True)], PARTICIPANTS, CATEGORIES)
    assert [f.rule_id for f in flags] == ["R2"]


def test_r2_clean_receipt_is_not_flagged():
    flags, _ = evaluate_rules(
        [claim()], [extraction(receipt_status="original", personal=False)], PARTICIPANTS, CATEGORIES
    )
    assert flags == []


def test_r2_and_r5_skipped_when_extraction_failed():
    flags, _ = evaluate_rules([claim()], [extraction(status="failed")], PARTICIPANTS, CATEGORIES)
    assert flags == []


def test_r5_shared_meal_is_flagged():
    flags, _ = evaluate_rules(
        [claim(category_code="MEALS")],
        [extraction(shared=True)],
        PARTICIPANTS,
        CATEGORIES,
    )
    assert [f.rule_id for f in flags] == ["R5"]
    assert flags[0].reason_code == SHARED_MEAL_OR_TRANSPORT


def test_r5_shared_travel_is_not_flagged():
    flags, _ = evaluate_rules(
        [claim(category_code="TRAVEL")],
        [extraction(shared=True)],
        PARTICIPANTS,
        CATEGORIES,
    )
    assert flags == []


def test_r4_flags_every_claim_of_over_budget_participant():
    claims = [
        claim("CL-1", amount_huf_value=40000),
        claim("CL-2", amount_huf_value=40000),
        claim("CL-3", amount_huf_value=40000),
    ]
    flags, _ = evaluate_rules(
        claims,
        [extraction("CL-1"), extraction("CL-2"), extraction("CL-3")],
        PARTICIPANTS,
        CATEGORIES,
    )
    assert sorted((f.claim_id, f.rule_id) for f in flags) == [
        ("CL-1", "R4"),
        ("CL-2", "R4"),
        ("CL-3", "R4"),
    ]
    assert all(f.reason_code == BUDGET_EXCEEDED for f in flags)


def test_r4_exact_budget_is_not_flagged():
    claims = [
        claim("CL-1", amount_huf_value=50000),
        claim("CL-2", amount_huf_value=50000),
    ]
    flags, _ = evaluate_rules(
        claims, [extraction("CL-1"), extraction("CL-2")], PARTICIPANTS, CATEGORIES
    )
    assert flags == []


def test_cases_combine_flags_and_keep_rule_order():
    claims = [claim(amount_huf_value=60000, days=31)]
    flags, cases = evaluate_rules(
        claims,
        [extraction(receipt_status="missing")],
        PARTICIPANTS,
        CATEGORIES,
    )
    assert [f.rule_id for f in flags] == ["R1", "R2", "R3"]
    assert len(cases) == 1
    case = cases[0]
    assert case.severity == "High"
    assert case.risk_score == 0.9
    assert case.reason_codes == "OVER_CATEGORY_CAP;RECEIPT_PROBLEM;LATE_SUBMISSION"
    assert case.status == "New"
    assert case.participant_alias == "Alice"
    assert case.category_name == "Travel"
    assert case.amount == Decimal("1000")
    assert case.amount_huf == 60000
    assert case.receipt_status == "missing"


def test_cases_sort_by_risk_then_case_id():
    claims = [
        claim("CL-2", amount_huf_value=1000, days=31),
        claim("CL-1", amount_huf_value=60000),
    ]
    _, cases = evaluate_rules(
        claims,
        [extraction("CL-2"), extraction("CL-1")],
        PARTICIPANTS,
        CATEGORIES,
    )
    assert [c.case_id for c in cases] == ["CL-1", "CL-2"]


def test_write_flags_and_cases(tmp_path):
    flags, cases = evaluate_rules(
        [claim(amount_huf_value=60000, days=31)],
        [extraction(receipt_status="missing")],
        PARTICIPANTS,
        CATEGORIES,
    )
    flags_path = tmp_path / "flags.csv"
    cases_path = tmp_path / "cases.csv"
    write_flags(flags, flags_path)
    write_cases(cases, cases_path)

    with flags_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["RecordID", "RuleID", "ReasonCode", "Severity", "RiskScore"]
    assert rows[1] == ["CL-1", "R1", OVER_CATEGORY_CAP, "High", "0.9"]

    with cases_path.open(newline="", encoding="utf-8") as handle:
        case_rows = list(csv.reader(handle))
    assert case_rows[0] == [
        "CaseID",
        "Severity",
        "RiskScore",
        "ReasonCodes",
        "Status",
        "ParticipantAlias",
        "CategoryName",
        "Amount",
        "Currency",
        "AmountHUF",
        "receipt_status",
    ]
    assert case_rows[1][0] == "CL-1"
    assert case_rows[1][2] == "0.9"
    assert case_rows[1][3] == "OVER_CATEGORY_CAP;RECEIPT_PROBLEM;LATE_SUBMISSION"
    assert case_rows[1][7] == "1000"
