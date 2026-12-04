"""R3 tuning outputs: tuned flags/cases and the before/after table."""

from __future__ import annotations

import csv
from pathlib import Path

from src.models import ClaimRecord, ExtractionRecord, FlagRecord, ReviewRecord
from src.rules import R3, evaluate_rules, write_cases, write_flags


def rule_precision(
    flags: list[FlagRecord],
    reviews: list[ReviewRecord],
    rule_id: str,
) -> tuple[int, int, int, float | None]:
    """Return (rule_flags, confirmed, not_confirmed, precision)."""
    reviewed = {
        review.case_id: review
        for review in reviews
        if review.review_decision in {"Confirmed", "FalsePositive"}
    }
    confirmed_codes = {review.case_id: set(review.confirmed_codes) for review in reviews}
    rule_flags = [flag for flag in flags if flag.rule_id == rule_id]
    confirmed = 0
    not_confirmed = 0
    for flag in rule_flags:
        review = reviewed.get(flag.claim_id)
        if review is None:
            continue
        if flag.reason_code in confirmed_codes.get(flag.claim_id, set()):
            confirmed += 1
        else:
            not_confirmed += 1
    precision = confirmed / (confirmed + not_confirmed) if confirmed + not_confirmed else None
    return len(rule_flags), confirmed, not_confirmed, precision


def write_tuned_outputs(
    *,
    claims: list[ClaimRecord],
    extractions: list[ExtractionRecord],
    participants: dict[str, dict],
    categories: dict[str, dict],
    reviews: list[ReviewRecord],
    output_dir: Path,
    late_days: int,
    default_late_days: int = 30,
) -> dict[str, int]:
    tuned_dir = Path(output_dir) / "tuned"
    tuned_flags, tuned_cases = evaluate_rules(
        claims,
        extractions,
        participants,
        categories,
        late_days=late_days,
    )
    write_flags(tuned_flags, tuned_dir / "flags.csv")
    write_cases(tuned_cases, tuned_dir / "cases.csv")

    before_flags, before_cases = evaluate_rules(
        claims,
        extractions,
        participants,
        categories,
        late_days=default_late_days,
    )

    before = rule_precision(before_flags, reviews, R3)
    after = rule_precision(tuned_flags, reviews, R3)
    path = Path(output_dir) / "tuning_before_after.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "Version",
                "RuleID",
                "Setting",
                "RuleFlags",
                "ConfirmedFlags",
                "NotConfirmedFlags",
                "Precision",
                "TotalCases",
            ]
        )
        writer.writerow(
            [
                "before",
                R3,
                f"late_days = {default_late_days}",
                before[0],
                before[1],
                before[2],
                "" if before[3] is None else f"{before[3]:.2f}",
                len(before_cases),
            ]
        )
        writer.writerow(
            [
                "after",
                R3,
                f"late_days = {late_days}",
                after[0],
                after[1],
                after[2],
                "" if after[3] is None else f"{after[3]:.2f}",
                len(tuned_cases),
            ]
        )

    return {
        "before_flags": len(before_flags),
        "after_flags": len(tuned_flags),
        "before_cases": len(before_cases),
        "after_cases": len(tuned_cases),
    }
