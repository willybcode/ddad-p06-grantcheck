"""Review rules R1-R5, flags and review cases for P06 GrantCheck."""

from __future__ import annotations

import csv
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from src.api_client import Rate
from src.models import CaseRecord, ClaimRecord, ExtractionRecord, FlagRecord
from src.validate import AcceptedClaim

RULE_ORDER = ("R1", "R2", "R3", "R4", "R5")

R1 = "R1"
R2 = "R2"
R3 = "R3"
R4 = "R4"
R5 = "R5"

OVER_CATEGORY_CAP = "OVER_CATEGORY_CAP"
RECEIPT_PROBLEM = "RECEIPT_PROBLEM"
LATE_SUBMISSION = "LATE_SUBMISSION"
BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
SHARED_MEAL_OR_TRANSPORT = "SHARED_MEAL_OR_TRANSPORT"

HIGH = "High"
MEDIUM = "Medium"
HIGH_SCORE = 0.9
MEDIUM_SCORE = 0.6

RULE_META = {
    R1: (OVER_CATEGORY_CAP, HIGH, HIGH_SCORE),
    R2: (RECEIPT_PROBLEM, MEDIUM, MEDIUM_SCORE),
    R3: (LATE_SUBMISSION, MEDIUM, MEDIUM_SCORE),
    R4: (BUDGET_EXCEEDED, HIGH, HIGH_SCORE),
    R5: (SHARED_MEAL_OR_TRANSPORT, MEDIUM, MEDIUM_SCORE),
}


def amount_huf(amount: Decimal, rate: Decimal) -> int:
    """Convert to whole forints with half-up rounding."""
    return int((amount * rate).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def build_claim_records(
    accepted: list[AcceptedClaim],
    rates: dict[tuple[str, date], Rate],
) -> list[ClaimRecord]:
    records: list[ClaimRecord] = []
    for claim in accepted:
        key = (claim.currency, claim.expense_date)
        rate = rates.get(key)
        if rate is None:
            raise RuntimeError(f"Missing API rate for {claim.currency} on {claim.expense_date}")
        records.append(
            ClaimRecord(
                claim_id=claim.claim_id,
                participant_id=claim.participant_id,
                category_code=claim.category_code,
                expense_date=claim.expense_date,
                submitted_date=claim.submitted_date,
                amount=claim.amount,
                currency=claim.currency,
                claim_note=claim.claim_note,
                amount_huf=amount_huf(claim.amount, rate.rate_to_huf),
                days_to_submit=(claim.submitted_date - claim.expense_date).days,
            )
        )
    return records


def _flag(claim_id: str, rule_id: str) -> FlagRecord:
    reason_code, severity, risk_score = RULE_META[rule_id]
    return FlagRecord(
        claim_id=claim_id,
        rule_id=rule_id,
        reason_code=reason_code,
        severity=severity,
        risk_score=risk_score,
    )


def evaluate_rules(
    claims: list[ClaimRecord],
    extractions: list[ExtractionRecord],
    participants: dict[str, dict],
    categories: dict[str, dict],
    *,
    late_days: int = 30,
) -> tuple[list[FlagRecord], list[CaseRecord]]:
    extraction_by_claim = {row.claim_id: row for row in extractions}

    participant_totals: dict[str, int] = defaultdict(int)
    for claim in claims:
        participant_totals[claim.participant_id] += claim.amount_huf

    flags: list[FlagRecord] = []
    for claim in claims:
        category = categories[claim.category_code]
        participant = participants[claim.participant_id]

        # R1: amount above category cap.
        if claim.amount_huf > int(category["CapHUF"]):
            flags.append(_flag(claim.claim_id, R1))

        extraction = extraction_by_claim.get(claim.claim_id)
        extraction_ok = extraction is not None and extraction.extraction_status == "ok"

        # R2: missing receipt or personal items.
        if extraction_ok and (
            extraction.receipt_status == "missing" or extraction.personal_items_included is True
        ):
            flags.append(_flag(claim.claim_id, R2))

        # R3: more than 30 days late (exactly 30 is on time).
        if claim.days_to_submit > late_days:
            flags.append(_flag(claim.claim_id, R3))

        # R4: participant over total budget; flag every claim of that participant.
        if participant_totals[claim.participant_id] > int(participant["MobilityBudgetHUF"]):
            flags.append(_flag(claim.claim_id, R4))

        # R5: shared meal or local transport.
        if (
            extraction_ok
            and extraction.shared_with_others is True
            and claim.category_code in {"MEALS", "LOCAL"}
        ):
            flags.append(_flag(claim.claim_id, R5))

    flags.sort(key=lambda flag: (flag.claim_id, flag.rule_id))

    flags_by_claim: dict[str, list[FlagRecord]] = defaultdict(list)
    for flag in flags:
        flags_by_claim[flag.claim_id].append(flag)

    claim_by_id = {claim.claim_id: claim for claim in claims}
    cases: list[CaseRecord] = []
    for claim_id, claim_flags in flags_by_claim.items():
        claim = claim_by_id[claim_id]
        participant = participants[claim.participant_id]
        category = categories[claim.category_code]
        extraction = extraction_by_claim.get(claim_id)
        severity = HIGH if any(flag.severity == HIGH for flag in claim_flags) else MEDIUM
        risk_score = max(flag.risk_score for flag in claim_flags)
        codes = [
            RULE_META[rule_id][0]
            for rule_id in RULE_ORDER
            if any(flag.rule_id == rule_id for flag in claim_flags)
        ]
        cases.append(
            CaseRecord(
                case_id=claim_id,
                severity=severity,
                risk_score=risk_score,
                reason_codes=";".join(codes),
                status="New",
                participant_alias=participant["ParticipantAlias"],
                category_name=category["CategoryName"],
                amount=claim.amount,
                currency=claim.currency,
                amount_huf=claim.amount_huf,
                receipt_status=(
                    extraction.receipt_status
                    if extraction is not None and extraction.extraction_status == "ok"
                    else None
                ),
            )
        )

    cases.sort(key=lambda case: (-case.risk_score, case.case_id))
    return flags, cases


def write_flags(flags: list[FlagRecord], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["RecordID", "RuleID", "ReasonCode", "Severity", "RiskScore"])
        for flag in flags:
            writer.writerow(
                [flag.claim_id, flag.rule_id, flag.reason_code, flag.severity, flag.risk_score]
            )


def write_cases(cases: list[CaseRecord], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = [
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
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for case in cases:
            writer.writerow(
                {
                    "CaseID": case.case_id,
                    "Severity": case.severity,
                    "RiskScore": case.risk_score,
                    "ReasonCodes": case.reason_codes,
                    "Status": case.status,
                    "ParticipantAlias": case.participant_alias,
                    "CategoryName": case.category_name,
                    "Amount": str(case.amount),
                    "Currency": case.currency,
                    "AmountHUF": case.amount_huf,
                    "receipt_status": case.receipt_status or "",
                }
            )
