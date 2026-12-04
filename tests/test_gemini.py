from __future__ import annotations

import csv
from pathlib import Path

from src.gemini_extract import (
    Extraction,
    GeminiExtractor,
    build_prompt,
    cache_key,
    evaluate_dev_set,
    write_dev_eval,
    write_extractions,
)
from src.models import ExtractionRecord

VALID = '{"receipt_status":"copy","personal_items_included":true,"shared_with_others":false}'


class FakeResponse:
    def __init__(self, text: str):
        self.text = text


class FakeModels:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        item = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(item, Exception):
            raise item
        return FakeResponse(item)


class FakeClient:
    def __init__(self, responses):
        self.models = FakeModels(responses)


def extractor(tmp_path: Path, responses) -> tuple[GeminiExtractor, FakeClient]:
    client = FakeClient(responses)
    return (
        GeminiExtractor(
            tmp_path / "llm_cache.json",
            client=client,
            sleep_fn=lambda _seconds: None,
            api_retry_delay=0,
        ),
        client,
    )


def test_prompt_contains_role_values_and_note():
    prompt = build_prompt("Only a photo of the receipt, original lost.")
    assert "data-quality analyst" in prompt
    assert "original" in prompt and "copy" in prompt and "missing" in prompt
    assert "Do not invent" in prompt
    assert "Only a photo of the receipt" in prompt


def test_cache_key_changes_with_prompt():
    assert cache_key("a") != cache_key("b")


def test_valid_answer_is_cached(tmp_path):
    gemini, client = extractor(tmp_path, [VALID])
    result, status, error = gemini.extract_text("Receipt copy attached.")
    assert status == "ok"
    assert error is None
    assert result == Extraction(
        receipt_status="copy",
        personal_items_included=True,
        shared_with_others=False,
    )
    assert len(client.models.calls) == 1
    assert (tmp_path / "llm_cache.json").exists()

    second, status2, _ = gemini.extract_text("Receipt copy attached.")
    assert status2 == "ok"
    assert second == result
    assert len(client.models.calls) == 1


def test_invalid_json_is_retried_once(tmp_path):
    gemini, client = extractor(tmp_path, ["not json", VALID])
    result, status, error = gemini.extract_text("note")
    assert status == "ok" and result is not None
    assert error is None
    assert len(client.models.calls) == 2


def test_invalid_json_twice_fails(tmp_path):
    gemini, client = extractor(tmp_path, ["not json", "not json"])
    result, status, error = gemini.extract_text("note")
    assert result is None
    assert status == "failed"
    assert "invalid JSON" in (error or "")
    assert len(client.models.calls) == 2


def test_schema_invalid_twice_fails(tmp_path):
    bad = '{"receipt_status":"nonsense","personal_items_included":true,"shared_with_others":false}'
    gemini, client = extractor(tmp_path, [bad, bad])
    result, status, error = gemini.extract_text("note")
    assert result is None
    assert status == "failed"
    assert "schema validation" in (error or "")
    assert len(client.models.calls) == 2


def test_api_error_is_retried_three_times(tmp_path):
    gemini, client = extractor(tmp_path, [RuntimeError("429")])
    result, status, error = gemini.extract_text("note")
    assert result is None
    assert status == "failed"
    assert "3 attempts" in (error or "")
    assert len(client.models.calls) == 3


def test_api_error_then_success(tmp_path):
    gemini, client = extractor(tmp_path, [RuntimeError("429"), VALID])
    result, status, _ = gemini.extract_text("note")
    assert status == "ok"
    assert result is not None
    assert len(client.models.calls) == 2


def test_failed_claim_has_empty_fields(tmp_path):
    gemini, _ = extractor(tmp_path, ["not json", "not json"])
    record = gemini.extract_claim("CL-1", "note")
    assert record == ExtractionRecord(
        claim_id="CL-1",
        receipt_status=None,
        personal_items_included=None,
        shared_with_others=None,
        extraction_status="failed",
    )


def test_dev_set_evaluation_and_csv(tmp_path):
    dev = tmp_path / "llm_dev_set.csv"
    dev.write_text(
        "DevID,Text,gold_receipt_status,gold_personal_items_included,gold_shared_with_others\n"
        "DEV-01,text one,copy,true,false\n"
        "DEV-02,text two,original,false,false\n",
        encoding="utf-8",
    )
    first = '{"receipt_status":"copy","personal_items_included":true,"shared_with_others":false}'
    second = '{"receipt_status":"copy","personal_items_included":true,"shared_with_others":false}'
    gemini, _ = extractor(tmp_path, [first, second])

    rows, accuracy = evaluate_dev_set(dev, gemini)

    assert len(rows) == 6
    assert accuracy["receipt_status"] == 0.5
    assert accuracy["personal_items_included"] == 0.5
    assert accuracy["shared_with_others"] == 1.0

    out = tmp_path / "llm_dev_eval.csv"
    write_dev_eval(rows, out)
    with out.open(newline="", encoding="utf-8") as handle:
        written = list(csv.DictReader(handle))
    assert written[0] == {
        "DevID": "DEV-01",
        "Field": "receipt_status",
        "Gold": "copy",
        "Predicted": "copy",
        "Correct": "true",
    }
    assert written[1]["Correct"] == "true"


def test_write_extractions_boolean_format(tmp_path):
    rows = [
        ExtractionRecord("CL-1", "copy", True, False, "ok"),
        ExtractionRecord("CL-2", None, None, None, "failed"),
    ]
    out = tmp_path / "extractions.csv"
    write_extractions(rows, out)
    with out.open(newline="", encoding="utf-8") as handle:
        written = list(csv.reader(handle))
    assert written == [
        [
            "ClaimID",
            "receipt_status",
            "personal_items_included",
            "shared_with_others",
            "ExtractionStatus",
        ],
        ["CL-1", "copy", "true", "false", "ok"],
        ["CL-2", "", "", "", "failed"],
    ]
