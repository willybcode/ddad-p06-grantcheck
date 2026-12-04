"""SQLite schema and loaders for output/project.sqlite."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from src.api_client import Rate
from src.models import CaseRecord, ClaimRecord, ExtractionRecord, FlagRecord, ReviewRecord

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE participants (
    ParticipantID TEXT PRIMARY KEY,
    ParticipantAlias TEXT NOT NULL,
    Department TEXT NOT NULL,
    Role TEXT NOT NULL CHECK (Role IN ('Student', 'Staff')),
    MobilityBudgetHUF INTEGER NOT NULL CHECK (MobilityBudgetHUF >= 0)
);

CREATE TABLE categories (
    CategoryCode TEXT PRIMARY KEY,
    CategoryName TEXT NOT NULL,
    CapHUF INTEGER NOT NULL CHECK (CapHUF >= 0)
);

CREATE TABLE claims (
    ClaimID TEXT PRIMARY KEY,
    ParticipantID TEXT NOT NULL REFERENCES participants(ParticipantID),
    CategoryCode TEXT NOT NULL REFERENCES categories(CategoryCode),
    ExpenseDate TEXT NOT NULL,
    SubmittedDate TEXT NOT NULL,
    Amount REAL NOT NULL,
    Currency TEXT NOT NULL,
    ClaimNote TEXT NOT NULL,
    AmountHUF INTEGER NOT NULL,
    DaysToSubmit INTEGER NOT NULL
);

CREATE TABLE api_rates (
    Currency TEXT NOT NULL,
    RequestDate TEXT NOT NULL,
    RateDate TEXT NOT NULL,
    RateToHUF REAL NOT NULL CHECK (RateToHUF > 0),
    PRIMARY KEY (Currency, RequestDate)
);

CREATE TABLE extractions (
    ClaimID TEXT PRIMARY KEY REFERENCES claims(ClaimID),
    receipt_status TEXT,
    personal_items_included INTEGER,
    shared_with_others INTEGER,
    ExtractionStatus TEXT NOT NULL CHECK (ExtractionStatus IN ('ok', 'failed'))
);

CREATE TABLE flags (
    ClaimID TEXT NOT NULL REFERENCES claims(ClaimID),
    RuleID TEXT NOT NULL,
    ReasonCode TEXT NOT NULL,
    Severity TEXT NOT NULL CHECK (Severity IN ('High', 'Medium')),
    RiskScore REAL NOT NULL CHECK (RiskScore >= 0 AND RiskScore <= 1),
    PRIMARY KEY (ClaimID, RuleID)
);

CREATE TABLE cases (
    CaseID TEXT PRIMARY KEY REFERENCES claims(ClaimID),
    Severity TEXT NOT NULL CHECK (Severity IN ('High', 'Medium')),
    RiskScore REAL NOT NULL CHECK (RiskScore >= 0 AND RiskScore <= 1),
    ReasonCodes TEXT NOT NULL,
    Status TEXT NOT NULL,
    ParticipantAlias TEXT NOT NULL,
    CategoryName TEXT NOT NULL,
    Amount REAL NOT NULL,
    Currency TEXT NOT NULL,
    AmountHUF INTEGER NOT NULL,
    receipt_status TEXT
);

CREATE TABLE reviews (
    CaseID TEXT PRIMARY KEY REFERENCES cases(CaseID),
    ReviewDecision TEXT NOT NULL CHECK (
        ReviewDecision IN ('Confirmed', 'FalsePositive', 'NeedsMoreInfo')
    ),
    ReviewerNotes TEXT NOT NULL
);

CREATE TABLE review_codes (
    CaseID TEXT NOT NULL REFERENCES cases(CaseID),
    ReasonCode TEXT NOT NULL,
    PRIMARY KEY (CaseID, ReasonCode)
);

CREATE INDEX idx_claims_participant ON claims(ParticipantID);
CREATE INDEX idx_claims_category ON claims(CategoryCode);
CREATE INDEX idx_flags_claim ON flags(ClaimID);
CREATE INDEX idx_cases_severity ON cases(Severity);
CREATE INDEX idx_cases_status ON cases(Status);
"""


def connect(path: Path) -> sqlite3.Connection:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA_SQL)


def load_participants(connection: sqlite3.Connection, rows: list[dict]) -> None:
    connection.executemany(
        """
        INSERT INTO participants
            (ParticipantID, ParticipantAlias, Department, Role, MobilityBudgetHUF)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                row["ParticipantID"],
                row["ParticipantAlias"],
                row["Department"],
                row["Role"],
                int(row["MobilityBudgetHUF"]),
            )
            for row in rows
        ],
    )


def load_categories(connection: sqlite3.Connection, rows: list[dict]) -> None:
    connection.executemany(
        "INSERT INTO categories (CategoryCode, CategoryName, CapHUF) VALUES (?, ?, ?)",
        [(row["CategoryCode"], row["CategoryName"], int(row["CapHUF"])) for row in rows],
    )


def load_claims(connection: sqlite3.Connection, claims: list[ClaimRecord]) -> None:
    connection.executemany(
        """
        INSERT INTO claims
            (ClaimID, ParticipantID, CategoryCode, ExpenseDate, SubmittedDate,
             Amount, Currency, ClaimNote, AmountHUF, DaysToSubmit)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                claim.claim_id,
                claim.participant_id,
                claim.category_code,
                claim.expense_date.isoformat(),
                claim.submitted_date.isoformat(),
                float(claim.amount),
                claim.currency,
                claim.claim_note,
                claim.amount_huf,
                claim.days_to_submit,
            )
            for claim in claims
        ],
    )


def load_api_rates(connection: sqlite3.Connection, rates: list[Rate]) -> None:
    connection.executemany(
        """
        INSERT INTO api_rates (Currency, RequestDate, RateDate, RateToHUF)
        VALUES (?, ?, ?, ?)
        """,
        [
            (
                rate.currency,
                rate.request_date.isoformat(),
                rate.rate_date.isoformat(),
                float(rate.rate_to_huf),
            )
            for rate in rates
            if rate.currency != "HUF"
        ],
    )


def load_extractions(connection: sqlite3.Connection, rows: list[ExtractionRecord]) -> None:
    connection.executemany(
        """
        INSERT INTO extractions
            (ClaimID, receipt_status, personal_items_included,
             shared_with_others, ExtractionStatus)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                row.claim_id,
                row.receipt_status,
                None if row.personal_items_included is None else int(row.personal_items_included),
                None if row.shared_with_others is None else int(row.shared_with_others),
                row.extraction_status,
            )
            for row in rows
        ],
    )


def load_flags(connection: sqlite3.Connection, flags: list[FlagRecord]) -> None:
    connection.executemany(
        """
        INSERT INTO flags (ClaimID, RuleID, ReasonCode, Severity, RiskScore)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (
                flag.claim_id,
                flag.rule_id,
                flag.reason_code,
                flag.severity,
                flag.risk_score,
            )
            for flag in flags
        ],
    )


def load_cases(connection: sqlite3.Connection, cases: list[CaseRecord]) -> None:
    connection.executemany(
        """
        INSERT INTO cases
            (CaseID, Severity, RiskScore, ReasonCodes, Status, ParticipantAlias,
             CategoryName, Amount, Currency, AmountHUF, receipt_status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                case.case_id,
                case.severity,
                case.risk_score,
                case.reason_codes,
                case.status,
                case.participant_alias,
                case.category_name,
                float(case.amount),
                case.currency,
                case.amount_huf,
                case.receipt_status,
            )
            for case in cases
        ],
    )


def load_reviews(connection: sqlite3.Connection, reviews: list[ReviewRecord]) -> None:
    connection.executemany(
        "INSERT INTO reviews (CaseID, ReviewDecision, ReviewerNotes) VALUES (?, ?, ?)",
        [(review.case_id, review.review_decision, review.reviewer_notes) for review in reviews],
    )
    connection.executemany(
        "INSERT INTO review_codes (CaseID, ReasonCode) VALUES (?, ?)",
        [(review.case_id, code) for review in reviews for code in review.confirmed_codes],
    )


def create_database(
    path: Path,
    *,
    participants: list[dict],
    categories: list[dict],
    claims: list[ClaimRecord],
    rates: list[Rate],
    extractions: list[ExtractionRecord],
    flags: list[FlagRecord],
    cases: list[CaseRecord],
    reviews: list[ReviewRecord] | None = None,
) -> None:
    """Rebuild the database from scratch so a rerun cannot duplicate rows."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()

    connection = connect(path)
    try:
        create_schema(connection)
        load_participants(connection, participants)
        load_categories(connection, categories)
        load_claims(connection, claims)
        load_api_rates(connection, rates)
        load_extractions(connection, extractions)
        load_flags(connection, flags)
        load_cases(connection, cases)
        if reviews:
            load_reviews(connection, reviews)
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
