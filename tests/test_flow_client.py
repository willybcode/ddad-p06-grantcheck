from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from src.flow_client import (
    FlowError,
    build_report,
    check_receipt_file,
    parse_receipt,
    send_http,
    send_via_folder,
    store_receipt,
    validate_receipt,
    write_request,
)


def summary():
    return SimpleNamespace(
        scope="team",
        case_count=31,
        high_case_count=12,
        validation=SimpleNamespace(
            total_count=66,
            accepted_count=60,
            rejected_count=6,
        ),
    )


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response or FakeResponse(
            payload={"run_id": "r1", "status": "recorded", "alert": True}
        )
        self.error = error
        self.calls = []

    def post(self, url, json=None, timeout=None):
        self.calls.append((url, json, timeout))
        if self.error:
            raise self.error
        return self.response


def test_build_report():
    report = build_report(summary(), run_id="r1", generated_at="2026-12-04T10:00:00+01:00")
    assert report == {
        "run_id": "r1",
        "project_id": "P06",
        "scope": "team",
        "generated_at": "2026-12-04T10:00:00+01:00",
        "record_count": 66,
        "accepted_count": 60,
        "rejected_count": 6,
        "case_count": 31,
        "high_case_count": 12,
    }


def test_write_request_paths(tmp_path):
    report = build_report(summary(), run_id="r1")
    run_path, request_path = write_request(report, tmp_path)
    assert run_path == tmp_path / "report_r1.json"
    assert request_path == tmp_path / "flow_request.json"
    assert json.loads(run_path.read_text()) == report
    assert json.loads(request_path.read_text()) == report


def test_validate_receipt_good_and_bad():
    good = {"run_id": "r1", "status": "recorded", "alert": True}
    assert validate_receipt(good, "r1") == good
    with pytest.raises(FlowError, match="missing keys"):
        validate_receipt({"run_id": "r1"})
    with pytest.raises(FlowError, match="unknown status"):
        validate_receipt({"run_id": "r1", "status": "weird", "alert": True})
    with pytest.raises(FlowError, match="must be a JSON Boolean"):
        validate_receipt({"run_id": "r1", "status": "recorded", "alert": "true"})
    with pytest.raises(FlowError, match="does not match"):
        validate_receipt(good, "r2")


def test_parse_receipt_text_with_run_id_from_filename():
    assert parse_receipt("duplicate", filename="receipt_r1.json") == {
        "run_id": "r1",
        "status": "duplicate",
    }
    assert parse_receipt("recorded r2") == {"run_id": "r2", "status": "recorded"}


def test_parse_receipt_text_without_run_id_is_rejected():
    with pytest.raises(FlowError, match="no run_id"):
        parse_receipt("recorded")


def test_parse_receipt_json_and_unknown_status():
    assert parse_receipt('{"run_id": "r1", "status": "recorded", "alert": true}') == {
        "run_id": "r1",
        "status": "recorded",
        "alert": True,
    }
    with pytest.raises(FlowError, match="unknown status"):
        parse_receipt("nonsense r1")


def test_send_http_once_and_validate():
    session = FakeSession()
    report = build_report(summary(), run_id="r1")
    receipt = send_http(report, "https://example.test/flow", timeout=7, session=session)
    assert receipt["status"] == "recorded"
    assert len(session.calls) == 1
    assert session.calls[0][2] == 7


def test_send_http_non_2xx_is_clear():
    session = FakeSession(FakeResponse(status_code=500, text="boom"))
    with pytest.raises(FlowError, match="HTTP 500"):
        send_http(
            build_report(summary(), run_id="r1"), "https://example.test/flow", session=session
        )


def test_send_http_invalid_json_is_clear():
    session = FakeSession(FakeResponse(payload=None))
    with pytest.raises(FlowError, match="invalid JSON"):
        send_http(
            build_report(summary(), run_id="r1"), "https://example.test/flow", session=session
        )


def test_send_via_folder_reads_synced_receipt(tmp_path):
    report = build_report(summary(), run_id="r1")
    outbox = tmp_path / "outbox"
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    (receipts / "receipt_r1.json").write_text(
        json.dumps({"run_id": "r1", "status": "recorded", "alert": True}),
        encoding="utf-8",
    )
    receipt = send_via_folder(report, outbox, receipts, timeout=1, poll_interval=0.01)
    assert receipt["status"] == "recorded"
    assert (outbox / "report_r1.json").exists()


def test_send_via_folder_times_out(tmp_path):
    report = build_report(summary(), run_id="r1")
    with pytest.raises(FlowError, match="Timed out"):
        send_via_folder(
            report,
            tmp_path / "outbox",
            tmp_path / "receipts",
            timeout=0.02,
            poll_interval=0.005,
        )


def test_send_via_folder_rejects_bad_receipt(tmp_path):
    report = build_report(summary(), run_id="r1")
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    (receipts / "receipt_r1.json").write_text('{"run_id": "r1"}', encoding="utf-8")
    with pytest.raises(FlowError, match="missing keys"):
        send_via_folder(report, tmp_path / "outbox", receipts, timeout=1, poll_interval=0.01)


def test_check_receipt_file_and_store(tmp_path):
    request_path = tmp_path / "flow_request.json"
    request_path.write_text(json.dumps({"run_id": "r1"}), encoding="utf-8")
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_text(
        json.dumps({"run_id": "r1", "status": "duplicate", "alert": False}),
        encoding="utf-8",
    )
    receipt = check_receipt_file(receipt_path, request_path)
    assert receipt["status"] == "duplicate"
    stored = store_receipt(receipt, tmp_path)
    assert stored == tmp_path / "flow_receipt.json"
    assert json.loads(stored.read_text()) == receipt
