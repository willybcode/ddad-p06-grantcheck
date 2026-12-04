"""F1 report/receipt contract for the OneDrive file-drop flow.

The course account has no Power Automate Premium, so the default transport is a
manual OneDrive drop: Python writes ``report_<run_id>.json``, the flow writes
``receipt_<run_id>.json``, and Python validates the downloaded receipt.  The
same contract can be sent to an HTTP-triggered flow when ``FLOW_URL`` exists.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

import requests

PROJECT_ID = "P06"
KNOWN_STATUSES = {"recorded", "duplicate", "error"}


class FlowError(RuntimeError):
    pass


def build_report(summary, *, run_id: str | None = None, generated_at: str | None = None) -> dict:
    validation = summary.validation
    return {
        "run_id": run_id or str(uuid.uuid4()),
        "project_id": PROJECT_ID,
        "scope": summary.scope,
        "generated_at": generated_at or datetime.now().astimezone().isoformat(timespec="seconds"),
        "record_count": validation.total_count,
        "accepted_count": validation.accepted_count,
        "rejected_count": validation.rejected_count,
        "case_count": summary.case_count,
        "high_case_count": summary.high_case_count,
    }


def write_request(report: dict, output_dir: Path) -> tuple[Path, Path]:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    run_path = output_dir / f"report_{report['run_id']}.json"
    request_path = output_dir / "flow_request.json"
    payload = json.dumps(report, indent=2)
    run_path.write_text(payload, encoding="utf-8")
    request_path.write_text(payload, encoding="utf-8")
    return run_path, request_path


def validate_receipt(receipt: dict, expected_run_id: str | None = None) -> dict:
    if not isinstance(receipt, dict):
        raise FlowError("Flow receipt is not a JSON object.")
    missing = [key for key in ("run_id", "status", "alert") if key not in receipt]
    if missing:
        raise FlowError(f"Flow receipt is missing keys: {missing}")
    if expected_run_id is not None and receipt["run_id"] != expected_run_id:
        raise FlowError(
            f"Flow receipt run_id {receipt['run_id']!r} does not match {expected_run_id!r}."
        )
    if receipt["status"] not in KNOWN_STATUSES:
        raise FlowError(f"Flow receipt has unknown status {receipt['status']!r}.")
    if not isinstance(receipt["alert"], bool):
        raise FlowError("Flow receipt field 'alert' must be a JSON Boolean.")
    return receipt


def send_http(
    report: dict,
    flow_url: str,
    *,
    timeout: float = 15.0,
    session: requests.Session | None = None,
) -> dict:
    client = session or requests.Session()
    try:
        response = client.post(flow_url, json=report, timeout=timeout)
    except requests.RequestException as exc:
        raise FlowError(f"Flow request failed: {exc}") from exc
    if not 200 <= response.status_code < 300:
        raise FlowError(f"Flow returned HTTP {response.status_code}: {response.text[:300]}")
    try:
        receipt = response.json()
    except ValueError as exc:
        raise FlowError("Flow returned invalid JSON.") from exc
    return validate_receipt(receipt, report["run_id"])


def read_receipt(path: Path) -> dict:
    try:
        receipt = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FlowError(f"Unreadable flow receipt: {path}") from exc
    return validate_receipt(receipt)


def check_receipt_file(path: Path, request_path: Path | None = None) -> dict:
    receipt = read_receipt(path)
    if request_path is not None and Path(request_path).exists():
        request = json.loads(Path(request_path).read_text(encoding="utf-8"))
        validate_receipt(receipt, request.get("run_id"))
    return receipt


def store_receipt(receipt: dict, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "flow_receipt.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return path
