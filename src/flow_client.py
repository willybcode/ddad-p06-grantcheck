"""F1 report/receipt contract for the OneDrive file-drop flow.

The course account has no Power Automate Premium, so the default transport is a
manual OneDrive drop: Python writes ``report_<run_id>.txt`` (JSON content; the
``.txt`` extension is deliberate — OneDrive/SharePoint uploads ``.json`` files
as ``application/octet-stream``, which the flow's Parse JSON action rejects,
while ``.txt`` arrives as text and parses fine), the flow writes
``receipt_<run_id>.json``, and Python validates the downloaded receipt.  The
same contract can be sent to an HTTP-triggered flow when ``FLOW_URL`` exists.
"""

from __future__ import annotations

import json
import re
import time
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
    run_path = output_dir / f"report_{report['run_id']}.txt"
    request_path = output_dir / "flow_request.json"
    payload = json.dumps(report, indent=2)
    run_path.write_text(payload, encoding="utf-8")
    request_path.write_text(payload, encoding="utf-8")
    return run_path, request_path


def send_via_folder(
    report: dict,
    outbox_dir: Path,
    receipts_dir: Path,
    *,
    timeout: float = 120.0,
    poll_interval: float = 2.0,
    sleep_fn=time.sleep,
) -> dict:
    """Write the report into a locally synced OneDrive folder and poll for the receipt.

    This is fully automated when the OneDrive client is synchronising the two
    folders.  If no sync client is available (for example on Linux), use the
    manual bridge documented in the README instead.
    """
    outbox = Path(outbox_dir)
    receipts = Path(receipts_dir)
    outbox.mkdir(parents=True, exist_ok=True)
    receipts.mkdir(parents=True, exist_ok=True)

    report_path = outbox / f"report_{report['run_id']}.txt"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    receipt_path = receipts / f"receipt_{report['run_id']}.json"

    deadline = time.monotonic() + timeout
    while True:
        if receipt_path.exists():
            return validate_receipt(read_receipt(receipt_path), report["run_id"])
        if time.monotonic() >= deadline:
            raise FlowError(
                f"Timed out after {timeout:.0f}s waiting for {receipt_path}. "
                "Check that OneDrive sync is running and the flow is enabled."
            )
        sleep_fn(poll_interval)


def run_id_from_filename(filename: str) -> str | None:
    match = re.match(r"^receipt_(.+)$", Path(filename).stem)
    return match.group(1) if match else None


def parse_receipt(
    text: str,
    *,
    filename: str | None = None,
    fallback_run_id: str | None = None,
) -> dict:
    """Accept a JSON receipt or the simple text form ``<status> [<run_id>]``.

    The Power Automate file-drop flow writes either a JSON receipt or a short
    text receipt.  In the text form the run_id may be omitted; it is then taken
    from the file name ``receipt_<run_id>.json`` or from ``fallback_run_id``
    (the run id of the report that was sent).
    """
    text = (text or "").strip()
    if not text:
        raise FlowError("Flow receipt is empty.")
    if text.startswith("{"):
        try:
            receipt = json.loads(text)
        except ValueError as exc:
            raise FlowError("Flow receipt is not valid JSON.") from exc
        if not isinstance(receipt, dict):
            raise FlowError("Flow receipt is not a JSON object.")
        return validate_receipt(receipt)

    parts = text.split()
    if len(parts) == 1:
        status = parts[0]
        run_id = (run_id_from_filename(filename) if filename else None) or fallback_run_id
    elif len(parts) == 2:
        status, run_id = parts
    else:
        raise FlowError(f"Unrecognised flow receipt: {text[:80]!r}")
    if not run_id:
        raise FlowError("Text receipt has no run_id and the file name does not contain one.")
    return validate_receipt({"run_id": run_id, "status": status})


def validate_receipt(receipt: dict, expected_run_id: str | None = None) -> dict:
    if not isinstance(receipt, dict):
        raise FlowError("Flow receipt is not a JSON object.")
    missing = [key for key in ("run_id", "status") if key not in receipt]
    if missing:
        raise FlowError(f"Flow receipt is missing keys: {missing}")
    if expected_run_id is not None and receipt["run_id"] != expected_run_id:
        raise FlowError(
            f"Flow receipt run_id {receipt['run_id']!r} does not match {expected_run_id!r}."
        )
    if receipt["status"] not in KNOWN_STATUSES:
        raise FlowError(f"Flow receipt has unknown status {receipt['status']!r}.")
    if "alert" in receipt and not isinstance(receipt["alert"], bool):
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


def read_receipt(path: Path, fallback_run_id: str | None = None) -> dict:
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise FlowError(f"Unreadable flow receipt: {path}") from exc
    return parse_receipt(text, filename=path.name, fallback_run_id=fallback_run_id)


def check_receipt_file(path: Path, request_path: Path | None = None) -> dict:
    request = None
    if request_path is not None and Path(request_path).exists():
        request = json.loads(Path(request_path).read_text(encoding="utf-8"))
    receipt = read_receipt(path, fallback_run_id=(request or {}).get("run_id"))
    if request is not None:
        validate_receipt(receipt, request.get("run_id"))
    return receipt


def store_receipt(receipt: dict, output_dir: Path) -> Path:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / "flow_receipt.json"
    path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return path
