"""Import reviewer decisions exported from the SharePoint list."""

from __future__ import annotations

import csv
from pathlib import Path

from src.models import CaseRecord, ReviewRecord
from src.rules import RULE_META, RULE_ORDER

ALLOWED_DECISIONS = ("Confirmed", "FalsePositive", "NeedsMoreInfo")
REASON_ORDER = {RULE_META[rule_id][0]: index for index, rule_id in enumerate(RULE_ORDER)}


def _pick(row: dict, *names: str) -> str:
    for name in names:
        if name in row and row[name] is not None:
            return str(row[name]).strip()
    lowered = {str(key).strip().lower(): value for key, value in row.items()}
    for name in names:
        if name.lower() in lowered and lowered[name.lower()] is not None:
            return str(lowered[name.lower()]).strip()
    return ""


def parse_codes(value: str) -> list[str]:
    codes: list[str] = []
    for part in value.replace(",", ";").split(";"):
        code = part.strip()
        if code and code not in codes:
            codes.append(code)
    return codes


def order_codes(codes: list[str]) -> list[str]:
    return sorted(
        codes,
        key=lambda code: (REASON_ORDER.get(code, len(RULE_ORDER)), code),
    )


def _case_reason_codes(cases: list[CaseRecord]) -> dict[str, set[str]]:
    return {case.case_id: set(case.reason_codes.split(";")) for case in cases}


def import_reviews(
    export_path: Path,
    cases: list[CaseRecord],
    output_path: Path,
) -> tuple[list[ReviewRecord], list[str]]:
    case_by_id = {case.case_id: case for case in cases}
    reason_codes = _case_reason_codes(cases)
    reviews: list[ReviewRecord] = []
    problems: list[str] = []
    seen: set[str] = set()

    with Path(export_path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            source_row = reader.line_num
            case_id = _pick(row, "CaseID", "Title")
            if not case_id:
                problems.append(f"row {source_row}: missing CaseID")
                continue
            if case_id not in case_by_id:
                problems.append(f"row {source_row}: CaseID {case_id!r} is not in cases.csv")
                continue
            if case_id in seen:
                problems.append(f"row {source_row}: duplicate CaseID {case_id!r}")
                continue
            seen.add(case_id)

            decision = _pick(row, "ReviewDecision")
            if not decision:
                problems.append(f"{case_id}: no ReviewDecision")
                continue
            if decision not in ALLOWED_DECISIONS:
                problems.append(f"{case_id}: invalid ReviewDecision {decision!r}")
                continue

            codes = parse_codes(_pick(row, "ConfirmedCodes"))
            invalid_codes = [code for code in codes if code not in reason_codes[case_id]]
            for code in invalid_codes:
                problems.append(
                    f"{case_id}: confirmed code {code!r} is not a reason code of the case"
                )
            valid_codes = [code for code in codes if code in reason_codes[case_id]]

            if decision == "Confirmed" and not valid_codes:
                problems.append(f"{case_id}: Confirmed needs at least one confirmed code")
            if decision == "FalsePositive" and valid_codes:
                problems.append(f"{case_id}: FalsePositive must not have confirmed codes")
                valid_codes = []

            reviews.append(
                ReviewRecord(
                    case_id=case_id,
                    review_decision=decision,
                    reviewer_notes=_pick(row, "ReviewerNotes"),
                    confirmed_codes=tuple(order_codes(valid_codes)),
                )
            )

    write_reviews(reviews, output_path)
    return reviews, problems


def write_reviews(reviews: list[ReviewRecord], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["CaseID", "ReviewDecision", "ConfirmedCodes", "ReviewerNotes"])
        for review in reviews:
            writer.writerow(
                [
                    review.case_id,
                    review.review_decision,
                    ";".join(review.confirmed_codes),
                    review.reviewer_notes,
                ]
            )


def load_reviews(path: Path, cases: list[CaseRecord]) -> tuple[list[ReviewRecord], list[str]]:
    """Load output/reviews.csv for every pipeline run.

    A case that disappeared from cases.csv is skipped with a warning.
    """
    case_by_id = {case.case_id: case for case in cases}
    reason_codes = _case_reason_codes(cases)
    reviews: list[ReviewRecord] = []
    warnings: list[str] = []

    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            case_id = _pick(row, "CaseID")
            if case_id not in case_by_id:
                warnings.append(f"review for missing case {case_id!r} skipped")
                continue
            decision = _pick(row, "ReviewDecision")
            if decision not in ALLOWED_DECISIONS:
                warnings.append(
                    f"review for {case_id!r} has invalid decision {decision!r}; skipped"
                )
                continue
            codes = parse_codes(_pick(row, "ConfirmedCodes"))
            invalid = [code for code in codes if code not in reason_codes[case_id]]
            for code in invalid:
                warnings.append(f"review for {case_id!r}: code {code!r} is not a case reason code")
            valid = [code for code in codes if code in reason_codes[case_id]]
            if decision == "Confirmed" and not valid:
                warnings.append(f"review for {case_id!r}: Confirmed has no valid confirmed code")
            if decision == "FalsePositive" and valid:
                warnings.append(f"review for {case_id!r}: FalsePositive codes ignored")
                valid = []
            reviews.append(
                ReviewRecord(
                    case_id=case_id,
                    review_decision=decision,
                    reviewer_notes=_pick(row, "ReviewerNotes"),
                    confirmed_codes=tuple(order_codes(valid)),
                )
            )
    return reviews, warnings
