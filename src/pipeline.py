"""End-to-end local pipeline for P06 GrantCheck."""

from __future__ import annotations

import csv
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from src.api_client import FrankfurterClient, Rate
from src.config import DATA_DIR, OUTPUT_DIR, ROOT, get_scope
from src.db import connect, create_database
from src.gemini_extract import (
    GeminiExtractor,
    evaluate_dev_set,
    extract_claims,
    write_dev_eval,
    write_extractions,
)
from src.models import CaseRecord, FlagRecord, ReviewRecord
from src.reports import export_query_csv, export_reports, load_queries
from src.reviews import import_reviews, load_reviews
from src.rules import build_claim_records, evaluate_rules, write_cases, write_flags
from src.validate import (
    AcceptedClaim,
    ValidationReport,
    validate_claims,
    write_rejected_rows,
)


@dataclass
class PipelineSummary:
    scope: str
    validation: ValidationReport
    rate_count: int
    extraction_failed: int
    flags: list[FlagRecord]
    cases: list[CaseRecord]
    dev_accuracy: dict[str, float]

    @property
    def flag_count(self) -> int:
        return len(self.flags)

    @property
    def case_count(self) -> int:
        return len(self.cases)

    @property
    def high_case_count(self) -> int:
        return sum(1 for case in self.cases if case.severity == "High")

    def flags_per_rule(self) -> dict[str, int]:
        return dict(Counter(flag.rule_id for flag in self.flags))


def read_csv_rows(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        return [
            {(key or "").strip(): (value or "").strip() for key, value in row.items()}
            for row in reader
        ]


def fetch_rates(
    accepted: list[AcceptedClaim],
    client: FrankfurterClient,
) -> tuple[dict[tuple[str, object], Rate], list[Rate]]:
    rates: dict[tuple[str, object], Rate] = {}
    for claim in accepted:
        key = (claim.currency, claim.expense_date)
        if key not in rates:
            rates[key] = client.get_rate(claim.currency, claim.expense_date)
    stored = [rate for rate in rates.values() if rate.currency != "HUF"]
    return rates, stored


def run_pipeline(
    scope: str = "team",
    *,
    data_dir: Path = DATA_DIR,
    output_dir: Path = OUTPUT_DIR,
    queries_path: Path = ROOT / "sql" / "queries.sql",
    api_client: FrankfurterClient | None = None,
    gemini_extractor: GeminiExtractor | None = None,
    run_dev_eval: bool = True,
    late_days: int = 30,
    reviews: list[ReviewRecord] | None = None,
    import_reviews_path: Path | None = None,
    tuned_late_days: int | None = None,
) -> PipelineSummary:
    config = get_scope(scope)
    output_dir.mkdir(parents=True, exist_ok=True)

    validation = validate_claims(
        records_path=data_dir / config.records_file,
        participants_path=data_dir / "participants.csv",
        categories_path=data_dir / "categories.csv",
    )
    write_rejected_rows(validation.rejected, output_dir / "rejected_rows.csv")

    participants = read_csv_rows(data_dir / "participants.csv")
    categories = read_csv_rows(data_dir / "categories.csv")
    participants_by_id = {row["ParticipantID"]: row for row in participants}
    categories_by_code = {row["CategoryCode"]: row for row in categories}

    client = api_client or FrankfurterClient(output_dir / "api_cache")
    rates, stored_rates = fetch_rates(validation.accepted, client)

    # The free Gemini tier enforces a per-minute request limit.  A small
    # interval keeps a 60-claim run below it; cached answers are instant.
    extractor = gemini_extractor or GeminiExtractor(
        output_dir / "llm_cache.json",
        min_interval=4.0,
    )
    extractions = extract_claims(validation.accepted, extractor)
    write_extractions(extractions, output_dir / "extractions.csv")

    claims = build_claim_records(validation.accepted, rates)
    flags, cases = evaluate_rules(
        claims,
        extractions,
        participants_by_id,
        categories_by_code,
        late_days=late_days,
    )
    write_flags(flags, output_dir / "flags.csv")
    write_cases(cases, output_dir / "cases.csv")

    if import_reviews_path is not None:
        reviews, problems = import_reviews(
            import_reviews_path,
            cases,
            output_dir / "reviews.csv",
        )
        for problem in problems:
            print(f"Review import: {problem}")
    elif reviews is None and (output_dir / "reviews.csv").exists():
        reviews, warnings = load_reviews(output_dir / "reviews.csv", cases)
        for warning in warnings:
            print(f"Review warning: {warning}")

    create_database(
        output_dir / "project.sqlite",
        participants=participants,
        categories=categories,
        claims=claims,
        rates=stored_rates,
        extractions=extractions,
        flags=flags,
        cases=cases,
        reviews=reviews,
    )

    connection = connect(output_dir / "project.sqlite")
    try:
        export_reports(
            connection,
            queries_path,
            output_dir / "sql",
            query_ids=config.reports,
        )
        queries = load_queries(queries_path)
        if "PRECISION" in queries:
            export_query_csv(
                connection,
                queries["PRECISION"],
                output_dir / "rule_precision.csv",
            )
    finally:
        connection.close()

    if tuned_late_days is not None:
        from src.tuning import write_tuned_outputs

        write_tuned_outputs(
            claims=claims,
            extractions=extractions,
            participants=participants_by_id,
            categories=categories_by_code,
            reviews=reviews or [],
            output_dir=output_dir,
            late_days=tuned_late_days,
        )

    accuracy: dict[str, float] = {}
    if run_dev_eval:
        eval_rows, accuracy = evaluate_dev_set(data_dir / "llm_dev_set.csv", extractor)
        write_dev_eval(eval_rows, output_dir / "llm_dev_eval.csv")

    return PipelineSummary(
        scope=config.name,
        validation=validation,
        rate_count=len(stored_rates),
        extraction_failed=sum(1 for row in extractions if row.extraction_status == "failed"),
        flags=flags,
        cases=cases,
        dev_accuracy=accuracy,
    )
