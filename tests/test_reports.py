from __future__ import annotations

import csv
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from src.db import connect, create_database
from src.models import CaseRecord, ClaimRecord
from src.reports import export_reports, load_queries, run_query

QUERIES = Path(__file__).resolve().parent.parent / "sql" / "queries.sql"


def claim(
    claim_id: str,
    participant_id: str,
    category_code: str,
    amount_huf: int,
    days: int,
    amount: str = "100",
) -> ClaimRecord:
    return ClaimRecord(
        claim_id=claim_id,
        participant_id=participant_id,
        category_code=category_code,
        expense_date=date(2026, 6, 1),
        submitted_date=date(2026, 6, 1) + timedelta(days=days),
        amount=Decimal(amount),
        currency="HUF",
        claim_note="note",
        amount_huf=amount_huf,
        days_to_submit=days,
    )


def sample_db(tmp_path: Path) -> Path:
    path = tmp_path / "project.sqlite"
    participants = [
        {
            "ParticipantID": "MP01",
            "ParticipantAlias": "Alice",
            "Department": "Informatics",
            "Role": "Staff",
            "MobilityBudgetHUF": "1000",
        },
        {
            "ParticipantID": "MP02",
            "ParticipantAlias": "Bob",
            "Department": "Economics",
            "Role": "Student",
            "MobilityBudgetHUF": "10000",
        },
    ]
    categories = [
        {"CategoryCode": "TRAVEL", "CategoryName": "Travel", "CapHUF": "500"},
        {"CategoryCode": "MEALS", "CategoryName": "Meals", "CapHUF": "250"},
    ]
    claims = [
        claim("CL-1", "MP01", "TRAVEL", 600, 31),
        claim("CL-2", "MP01", "TRAVEL", 500, 10),
        claim("CL-3", "MP02", "MEALS", 200, 40),
    ]
    cases = [
        CaseRecord(
            "CL-1",
            "High",
            0.9,
            "OVER_CATEGORY_CAP",
            "New",
            "Alice",
            "Travel",
            Decimal("100"),
            "HUF",
            600,
            "original",
        ),
        CaseRecord(
            "CL-3",
            "Medium",
            0.6,
            "LATE_SUBMISSION",
            "New",
            "Bob",
            "Meals",
            Decimal("100"),
            "HUF",
            200,
            "original",
        ),
    ]
    create_database(
        path,
        participants=participants,
        categories=categories,
        claims=claims,
        rates=[],
        extractions=[],
        flags=[],
        cases=cases,
    )
    return path


def test_load_queries_has_all_markers():
    queries = load_queries(QUERIES)
    assert set(queries) == {"Q1", "Q2", "Q3", "Q4", "Q5", "PRECISION"}
    assert "DaysToSubmit > 30" in queries["Q1"]
    assert "RANK() OVER" in queries["Q5"]


def test_q1_q5_results(tmp_path):
    path = sample_db(tmp_path)
    connection = connect(path)
    try:
        queries = load_queries(QUERIES)

        columns, rows = run_query(connection, queries["Q1"])
        assert columns == [
            "ClaimID",
            "ParticipantAlias",
            "CategoryName",
            "ExpenseDate",
            "SubmittedDate",
            "DaysToSubmit",
        ]
        assert [row["ClaimID"] for row in rows] == ["CL-3", "CL-1"]

        columns, rows = run_query(connection, queries["Q2"])
        assert columns == ["CategoryName", "ClaimCount", "TotalHUF", "MaxClaimHUF"]
        assert [(row["CategoryName"], row["TotalHUF"]) for row in rows] == [
            ("Travel", 1100),
            ("Meals", 200),
        ]

        columns, rows = run_query(connection, queries["Q3"])
        assert columns == [
            "ParticipantAlias",
            "Role",
            "ClaimCount",
            "TotalHUF",
            "MobilityBudgetHUF",
        ]
        assert [(row["ParticipantAlias"], row["TotalHUF"]) for row in rows] == [("Alice", 1100)]

        columns, rows = run_query(connection, queries["Q4"])
        assert columns == ["Department", "ClaimCount", "CaseCount", "HighCaseCount"]
        assert [tuple(row) for row in rows] == [
            ("Economics", 1, 1, 0),
            ("Informatics", 2, 1, 1),
        ]

        columns, rows = run_query(connection, queries["Q5"])
        assert columns == ["ParticipantAlias", "ClaimCount", "AvgDaysToSubmit", "SlowRank"]
        assert [tuple(row) for row in rows] == [
            ("Bob", 1, 40.0, 1),
            ("Alice", 2, 20.5, 2),
        ]
    finally:
        connection.close()


def test_export_reports_writes_csv_files(tmp_path):
    path = sample_db(tmp_path)
    connection = connect(path)
    out = tmp_path / "sql"
    try:
        counts = export_reports(connection, QUERIES, out)
    finally:
        connection.close()
    assert counts == {"Q1": 2, "Q2": 2, "Q3": 1, "Q4": 2, "Q5": 2}
    for query_id in ("Q1", "Q2", "Q3", "Q4", "Q5"):
        assert (out / f"{query_id}.csv").exists()
    with (out / "Q1.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == [
        "ClaimID",
        "ParticipantAlias",
        "CategoryName",
        "ExpenseDate",
        "SubmittedDate",
        "DaysToSubmit",
    ]
    assert rows[1][0] == "CL-3"
