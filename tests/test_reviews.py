from __future__ import annotations

import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.db import connect, create_database
from src.models import CaseRecord, ClaimRecord, FlagRecord, ReviewRecord
from src.reports import load_queries, run_query
from src.reviews import import_reviews, load_reviews, parse_codes

QUERIES = Path(__file__).resolve().parent.parent / "sql" / "queries.sql"


def cases() -> list[CaseRecord]:
    def case(case_id: str, codes: str) -> CaseRecord:
        return CaseRecord(
            case_id=case_id,
            severity="High",
            risk_score=0.9,
            reason_codes=codes,
            status="New",
            participant_alias="Alice",
            category_name="Travel",
            amount=Decimal("100"),
            currency="HUF",
            amount_huf=100,
            receipt_status="original",
        )

    return [
        case("CL-1", "OVER_CATEGORY_CAP;LATE_SUBMISSION"),
        case("CL-2", "RECEIPT_PROBLEM"),
        case("CL-3", "OVER_CATEGORY_CAP"),
        case("CL-4", "RECEIPT_PROBLEM"),
        case("CL-5", "OVER_CATEGORY_CAP"),
    ]


def test_parse_codes_deduplicates_and_orders():
    assert parse_codes("LATE_SUBMISSION;OVER_CATEGORY_CAP; LATE_SUBMISSION") == [
        "LATE_SUBMISSION",
        "OVER_CATEGORY_CAP",
    ]


def test_import_reviews_normalises_and_reports_problems(tmp_path):
    export = tmp_path / "export.csv"
    export.write_text(
        "\ufeffTitle,ReviewDecision,ConfirmedCodes,ReviewerNotes,Extra\n"
        "CL-1,Confirmed,LATE_SUBMISSION;OVER_CATEGORY_CAP,Checked,ignored\n"
        "CL-2,FalsePositive,,No issue,ignored\n"
        "CL-3,NeedsMoreInfo,,Ask for receipt,ignored\n"
        "UNKNOWN-1,Confirmed,OVER_CATEGORY_CAP,Missing case,ignored\n"
        "CL-1,Confirmed,OVER_CATEGORY_CAP,Duplicate,ignored\n"
        "CL-4,Confirmed,BOGUS,Wrong code,ignored\n"
        "CL-5,FalsePositive,OVER_CATEGORY_CAP,Wrong decision,ignored\n",
        encoding="utf-8",
    )
    out = tmp_path / "reviews.csv"
    reviews, problems = import_reviews(export, cases(), out)

    assert [r.case_id for r in reviews] == ["CL-1", "CL-2", "CL-3", "CL-4", "CL-5"]
    assert reviews[0].confirmed_codes == ("OVER_CATEGORY_CAP", "LATE_SUBMISSION")
    assert reviews[1].confirmed_codes == ()
    assert reviews[3].confirmed_codes == ()
    assert reviews[4].confirmed_codes == ()
    assert any("not in cases.csv" in problem for problem in problems)
    assert any("duplicate CaseID" in problem for problem in problems)
    assert any("BOGUS" in problem for problem in problems)
    assert any("Confirmed needs at least one" in problem for problem in problems)
    assert any("FalsePositive must not" in problem for problem in problems)

    with out.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["CaseID", "ReviewDecision", "ConfirmedCodes", "ReviewerNotes"]
    assert rows[1] == [
        "CL-1",
        "Confirmed",
        "OVER_CATEGORY_CAP;LATE_SUBMISSION",
        "Checked",
    ]


def test_load_reviews_skips_missing_case(tmp_path):
    path = tmp_path / "reviews.csv"
    path.write_text(
        "CaseID,ReviewDecision,ConfirmedCodes,ReviewerNotes\n"
        "CL-1,Confirmed,OVER_CATEGORY_CAP,ok\n"
        "GONE-1,Confirmed,OVER_CATEGORY_CAP,gone\n"
        "CL-2,FalsePositive,RECEIPT_PROBLEM,bad code\n",
        encoding="utf-8",
    )
    reviews, warnings = load_reviews(path, cases())
    assert [r.case_id for r in reviews] == ["CL-1", "CL-2"]
    assert reviews[1].confirmed_codes == ()
    assert any("missing case" in warning for warning in warnings)
    assert any("FalsePositive codes ignored" in warning for warning in warnings)


def test_precision_query(tmp_path):
    path = tmp_path / "project.sqlite"
    claims = [
        # Reuse minimal claims only for the FK; values are not used by PRECISION.
        ClaimRecord(
            claim_id=f"CL-{i}",
            participant_id="MP01",
            category_code="TRAVEL",
            expense_date=date(2026, 6, 1),
            submitted_date=date(2026, 6, 2),
            amount=Decimal("100"),
            currency="HUF",
            claim_note="note",
            amount_huf=100,
            days_to_submit=1,
        )
        for i in range(1, 6)
    ]
    participants = [
        {
            "ParticipantID": "MP01",
            "ParticipantAlias": "Alice",
            "Department": "Informatics",
            "Role": "Staff",
            "MobilityBudgetHUF": "100000",
        }
    ]
    categories = [{"CategoryCode": "TRAVEL", "CategoryName": "Travel", "CapHUF": "1000"}]
    flags = [
        FlagRecord("CL-1", "R1", "OVER_CATEGORY_CAP", "High", 0.9),
        FlagRecord("CL-1", "R3", "LATE_SUBMISSION", "Medium", 0.6),
        FlagRecord("CL-2", "R2", "RECEIPT_PROBLEM", "Medium", 0.6),
        FlagRecord("CL-3", "R1", "OVER_CATEGORY_CAP", "High", 0.9),
    ]
    review_rows = [
        ReviewRecord(
            "CL-1",
            "Confirmed",
            "ok",
            ("OVER_CATEGORY_CAP", "LATE_SUBMISSION"),
        ),
        ReviewRecord("CL-2", "FalsePositive", "no", ()),
        ReviewRecord("CL-3", "NeedsMoreInfo", "ask", ()),
    ]
    create_database(
        path,
        participants=participants,
        categories=categories,
        claims=claims,
        rates=[],
        extractions=[],
        flags=flags,
        cases=cases(),
        reviews=review_rows,
    )
    connection = connect(path)
    try:
        query = load_queries(QUERIES)["PRECISION"]
        columns, rows = run_query(connection, query)
        assert columns == [
            "RuleID",
            "ReasonCode",
            "Flags",
            "Confirmed",
            "NotConfirmed",
            "Excluded",
            "Precision",
        ]
        by_rule = {row["RuleID"]: row for row in rows}
        assert by_rule["R1"]["Flags"] == 2
        assert by_rule["R1"]["Confirmed"] == 1
        assert by_rule["R1"]["NotConfirmed"] == 0
        assert by_rule["R1"]["Excluded"] == 1
        assert by_rule["R1"]["Precision"] == 1.0
        assert by_rule["R2"]["Precision"] == 0.0
        assert by_rule["R3"]["Precision"] == 1.0
    finally:
        connection.close()
