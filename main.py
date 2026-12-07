"""Command-line entry point for the P06 GrantCheck pipeline."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from src.api_client import ApiError
from src.config import DATA_DIR, OUTPUT_DIR, ROOT, get_scope
from src.data_quality import write_data_quality_report
from src.flow_client import (
    FlowError,
    build_report,
    check_receipt_file,
    send_http,
    send_via_folder,
    store_receipt,
    write_request,
)
from src.pipeline import run_pipeline
from src.validate import validate_claims, write_rejected_rows


def run_validation(
    scope: str,
    data_dir: Path = DATA_DIR,
    output_dir: Path = OUTPUT_DIR,
):
    config = get_scope(scope)
    report = validate_claims(
        records_path=data_dir / config.records_file,
        participants_path=data_dir / "participants.csv",
        categories_path=data_dir / "categories.csv",
    )
    write_rejected_rows(report.rejected, output_dir / "rejected_rows.csv")
    print(
        f"Validation [{config.name}]: {report.total_count} rows, "
        f"{report.accepted_count} accepted, {report.rejected_count} rejected"
    )
    reason_counts = report.reason_counts()
    if reason_counts:
        print(
            "Rejected by reason: " + ", ".join(f"{k}={v}" for k, v in sorted(reason_counts.items()))
        )
    print(f"Wrote {output_dir / 'rejected_rows.csv'}")
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="P06 GrantCheck data pipeline")
    parser.add_argument("--scope", choices=["team", "solo"], default="team")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only run validation and write rejected_rows.csv.",
    )
    parser.add_argument(
        "--skip-dev-eval",
        action="store_true",
        help="Skip the Gemini dev-set evaluation.",
    )
    parser.add_argument(
        "--import-reviews",
        type=Path,
        default=None,
        metavar="EXPORTED_CSV",
        help="Import a SharePoint list export and write output/reviews.csv.",
    )
    parser.add_argument(
        "--late-days",
        type=int,
        default=30,
        help="R3 late-submission threshold (default: 30).",
    )
    parser.add_argument(
        "--tuned-late-days",
        type=int,
        default=None,
        help="Also write output/tuned/ and tuning_before_after.csv with this R3 threshold.",
    )
    parser.add_argument(
        "--data-quality",
        action="store_true",
        help="Write output/data_quality.html (X4) and exit.",
    )
    parser.add_argument(
        "--send-report",
        action="store_true",
        help="Build the F1 run report and send it, or write it for the manual OneDrive bridge.",
    )
    parser.add_argument(
        "--check-receipt",
        type=Path,
        default=None,
        metavar="RECEIPT_JSON",
        help="Validate a downloaded F1 receipt and save output/flow_receipt.json.",
    )
    parser.add_argument(
        "--outbox",
        type=Path,
        default=None,
        help="Locally synced OneDrive outbox folder for the automatic folder-sync F1 mode.",
    )
    parser.add_argument(
        "--receipts",
        type=Path,
        default=None,
        help="Locally synced OneDrive receipts folder for the automatic folder-sync F1 mode.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv(ROOT / ".env")
    args = build_parser().parse_args(argv)

    if args.data_quality:
        path = write_data_quality_report(
            scope=args.scope,
            data_dir=args.data_dir,
            output_dir=args.output_dir,
        )
        print(f"Wrote {path}")
        return 0

    if args.check_receipt is not None:
        try:
            receipt = check_receipt_file(
                args.check_receipt,
                args.output_dir / "flow_request.json",
            )
            stored = store_receipt(receipt, args.output_dir)
        except FlowError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        alert = receipt.get("alert")
        suffix = "" if alert is None else f", alert={alert}"
        print(f"Receipt accepted: status={receipt['status']}{suffix}")
        print(f"Wrote {stored}")
        return 0

    if args.validate_only:
        run_validation(args.scope, args.data_dir, args.output_dir)
        return 0

    try:
        summary = run_pipeline(
            args.scope,
            data_dir=args.data_dir,
            output_dir=args.output_dir,
            run_dev_eval=not args.skip_dev_eval,
            late_days=args.late_days,
            import_reviews_path=args.import_reviews,
            tuned_late_days=args.tuned_late_days,
        )
        if args.send_report:
            report = build_report(summary)
            run_path, request_path = write_request(report, args.output_dir)
            outbox = args.outbox or (
                Path(os.environ["ONEDRIVE_OUTBOX"]) if os.environ.get("ONEDRIVE_OUTBOX") else None
            )
            receipts = args.receipts or (
                Path(os.environ["ONEDRIVE_RECEIPTS"])
                if os.environ.get("ONEDRIVE_RECEIPTS")
                else None
            )
            flow_url = os.environ.get("FLOW_URL")

            if outbox is not None or receipts is not None:
                if outbox is None or receipts is None:
                    print("ERROR: provide both --outbox and --receipts (or both env vars).")
                    return 1
                receipt = send_via_folder(report, outbox, receipts)
                stored = store_receipt(receipt, args.output_dir)
                print(f"Folder-sync receipt: status={receipt['status']}, alert={receipt['alert']}")
                print(f"Wrote {stored}")
            elif flow_url:
                receipt = send_http(report, flow_url)
                stored = store_receipt(receipt, args.output_dir)
                print(f"Flow receipt: status={receipt['status']}, alert={receipt['alert']}")
                print(f"Wrote {stored}")
            else:
                print(f"Report written for the manual OneDrive bridge: {run_path}")
                print(f"Also written as: {request_path}")
                print("Upload the report to OneDrive P06/outbox, then download the receipt")
                print("to output/flow_receipt.json and run --check-receipt that file.")
    except (ApiError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    validation = summary.validation
    print(
        f"Pipeline [{summary.scope}]: {validation.total_count} rows, "
        f"{validation.accepted_count} accepted, {validation.rejected_count} rejected"
    )
    print(f"API rates stored: {summary.rate_count}")
    print(f"Gemini extraction failures: {summary.extraction_failed}")
    print(
        "Flags: "
        + ", ".join(f"{rule}={count}" for rule, count in sorted(summary.flags_per_rule().items()))
    )
    print(
        f"Cases: {summary.case_count} total, "
        f"{summary.high_case_count} High, {summary.case_count - summary.high_case_count} Medium"
    )
    if summary.dev_accuracy:
        print(
            "Gemini dev accuracy: "
            + ", ".join(
                f"{field}={value:.0%}" for field, value in sorted(summary.dev_accuracy.items())
            )
        )
    print(f"Wrote {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
