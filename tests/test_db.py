from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal

import pytest

from src.api_client import Rate
from src.db import connect, create_database
from src.models import CaseRecord, ClaimRecord, ExtractionRecord, FlagRecord, ReviewRecord


def sample_data():
    participants = [
        {
            "ParticipantID": "MP01",
            "ParticipantAlias": "Alice",
            "Department": "Informatics",
            "Role": "Staff",
            "MobilityBudgetHUF": "900000",
        }
    ]
    categories = [
        {"CategoryCode": "TRAVEL", "CategoryName": "Long-distance travel", "CapHUF": "180000"}
    ]
    claims = [
        ClaimRecord(
            claim_id="CL-1",
            participant_id="MP01",
            category_code="TRAVEL",
            expense_date=date(2026, 6, 30),
            submitted_date=date(2026, 7, 16),
            amount=Decimal("523.56"),
            currency="CHF",
            claim_note="Flight",
            amount_huf=210_000,
            days_to_submit=16,
        )
    ]
    rates = [Rate("CHF", date(2026, 6, 30), date(2026, 6, 30), Decimal("400"))]
    extractions = [
        ExtractionRecord("CL-1", "original", False, False, "ok"),
    ]
    flags = [FlagRecord("CL-1", "R1", "OVER_CATEGORY_CAP", "High", 0.9)]
    cases = [
        CaseRecord(
            case_id="CL-1",
            severity="High",
            risk_score=0.9,
            reason_codes="OVER_CATEGORY_CAP",
            status="New",
            participant_alias="Alice",
            category_name="Long-distance travel",
            amount=Decimal("523.56"),
            currency="CHF",
            amount_huf=210_000,
            receipt_status="original",
        )
    ]
    return participants, categories, claims, rates, extractions, flags, cases


def build(path, **overrides):
    data = sample_data()
    kwargs = {
        "participants": data[0],
        "categories": data[1],
        "claims": data[2],
        "rates": data[3],
        "extractions": data[4],
        "flags": data[5],
        "cases": data[6],
    }
    kwargs.update(overrides)
    create_database(path, **kwargs)


def test_create_database_and_counts(tmp_path):
    path = tmp_path / "project.sqlite"
    build(path)
    connection = connect(path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM participants").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM api_rates").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM extractions").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM flags").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM cases").fetchone()[0] == 1
        claim = connection.execute("SELECT * FROM claims").fetchone()
        assert claim["AmountHUF"] == 210_000
        assert claim["DaysToSubmit"] == 16
    finally:
        connection.close()


def test_huf_rate_is_not_stored(tmp_path):
    path = tmp_path / "project.sqlite"
    data = sample_data()
    rates = data[3] + [Rate("HUF", date(2026, 6, 30), date(2026, 6, 30), Decimal("1"))]
    build(path, rates=rates)
    connection = connect(path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM api_rates").fetchone()[0] == 1
    finally:
        connection.close()


def test_foreign_key_is_enforced(tmp_path):
    path = tmp_path / "project.sqlite"
    build(path)
    connection = connect(path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO flags VALUES ('UNKNOWN', 'R1', 'X', 'High', 0.9)")
    finally:
        connection.close()


def test_flag_primary_key_is_enforced(tmp_path):
    path = tmp_path / "project.sqlite"
    build(path)
    connection = connect(path)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO flags VALUES ('CL-1', 'R1', 'X', 'High', 0.9)")
    finally:
        connection.close()


def test_rerun_rebuilds_without_duplicates(tmp_path):
    path = tmp_path / "project.sqlite"
    build(path)
    build(path)
    connection = connect(path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM flags").fetchone()[0] == 1
    finally:
        connection.close()


def test_reviews_and_codes_are_loaded(tmp_path):
    path = tmp_path / "project.sqlite"
    reviews = [
        ReviewRecord(
            case_id="CL-1",
            review_decision="Confirmed",
            reviewer_notes="Checked",
            confirmed_codes=("OVER_CATEGORY_CAP",),
        )
    ]
    build(path, reviews=reviews)
    connection = connect(path)
    try:
        assert connection.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 1
        assert connection.execute("SELECT COUNT(*) FROM review_codes").fetchone()[0] == 1
    finally:
        connection.close()
