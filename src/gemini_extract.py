"""Gemini extraction for the P06 ClaimNote field.

The model is called with a JSON schema and every answer is validated with
Pydantic.  Successful answers are cached; invalid answers are retried once.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import time
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from src.models import ExtractionRecord

MODEL_NAME = "gemini-3.1-flash-lite"
FIELDS = ("receipt_status", "personal_items_included", "shared_with_others")


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    receipt_status: Literal["original", "copy", "missing"]
    personal_items_included: bool
    shared_with_others: bool


class GeminiApiError(RuntimeError):
    pass


class GeminiValidationError(RuntimeError):
    pass


def build_prompt(claim_note: str) -> str:
    return f"""
You are a data-quality analyst for a university mobility-expense team.
Read the ClaimNote and classify it.

Return exactly one JSON object with exactly these three fields and no others:
{{
  "receipt_status": "original" | "copy" | "missing",
  "personal_items_included": true | false,
  "shared_with_others": true | false
}}

Definitions:
- receipt_status:
  - "original": an original receipt or invoice is attached or handed in.
  - "copy": the note mentions a photo, scan, PDF, forwarded copy, or similar.
  - "missing": the receipt is missing, unavailable, or the note does not say one exists.
- personal_items_included: true if the amount also contains private items such as
  alcohol, minibar, souvenirs, private nights, or a private extra.
- shared_with_others: true if the cost was paid for or shared with other people.

Rules:
- Use only the allowed values. Do not invent categories or extra keys.
- Use lowercase strings exactly as shown.
- If a boolean is not supported by the text, use false.
- The output must be valid JSON, not Markdown.

ClaimNote:
{claim_note}
""".strip()


def cache_key(prompt: str, model: str = MODEL_NAME) -> str:
    payload = json.dumps({"model": model, "prompt": prompt}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def load_cache(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"Unreadable Gemini cache: {path}. Delete it and rerun.") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"Invalid Gemini cache format: {path}. Delete it and rerun.")
    return data


def save_cache(cache: dict[str, dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(cache, indent=2, sort_keys=True), encoding="utf-8")
    temp.replace(path)


class GeminiExtractor:
    def __init__(
        self,
        cache_path: Path,
        *,
        model: str = MODEL_NAME,
        client=None,
        sleep_fn: Callable[[float], None] = time.sleep,
        api_retry_delay: float = 1.0,
        min_interval: float = 0.0,
    ) -> None:
        self.cache_path = Path(cache_path)
        self.model = model
        self.sleep_fn = sleep_fn
        self.api_retry_delay = api_retry_delay
        self.min_interval = min_interval
        self._last_call_at = 0.0
        self.cache = load_cache(self.cache_path)

        if client is None:
            api_key = os.environ.get("GEMINI_API_KEY")
            if not api_key:
                raise RuntimeError("Set GEMINI_API_KEY before calling the real Gemini API.")
            from google import genai

            client = genai.Client(api_key=api_key)
        self.client = client

    def _generate(self, prompt: str) -> str:
        from google.genai import types

        if self.min_interval:
            elapsed = time.monotonic() - self._last_call_at
            if elapsed < self.min_interval:
                self.sleep_fn(self.min_interval - elapsed)
        self._last_call_at = time.monotonic()

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_json_schema=Extraction.model_json_schema(),
                temperature=0.0,
            ),
        )
        return response.text or ""

    def _call_with_api_retries(self, prompt: str) -> str:
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                return self._generate(prompt)
            except Exception as exc:  # SDK/network errors
                last_error = exc
                if attempt < 2:
                    self.sleep_fn(self.api_retry_delay * (attempt + 1))
        raise GeminiApiError(f"Gemini API failed after 3 attempts: {last_error}") from last_error

    @staticmethod
    def _parse(raw: str) -> Extraction:
        try:
            payload = json.loads(raw)
        except ValueError as exc:
            raise GeminiValidationError(f"Gemini returned invalid JSON: {raw[:200]!r}") from exc
        try:
            return Extraction.model_validate(payload)
        except ValidationError as exc:
            raise GeminiValidationError(f"Gemini answer failed schema validation: {exc}") from exc

    def extract_text(self, claim_note: str) -> tuple[Extraction | None, str, str | None]:
        """Return (extraction, status, error). status is 'ok' or 'failed'."""
        prompt = build_prompt(claim_note)
        key = cache_key(prompt, self.model)

        if key in self.cache:
            try:
                return Extraction.model_validate(self.cache[key]), "ok", None
            except ValidationError:
                del self.cache[key]

        last_error: Exception | None = None
        for _attempt in range(2):
            try:
                raw = self._call_with_api_retries(prompt)
            except GeminiApiError as exc:
                return None, "failed", str(exc)

            try:
                extraction = self._parse(raw)
            except GeminiValidationError as exc:
                last_error = exc
                continue

            self.cache[key] = extraction.model_dump()
            save_cache(self.cache, self.cache_path)
            return extraction, "ok", None

        return None, "failed", str(last_error) if last_error else "unknown Gemini error"

    def extract_claim(self, claim_id: str, claim_note: str) -> ExtractionRecord:
        extraction, status, error = self.extract_text(claim_note)
        if extraction is None:
            print(f"Gemini failed for {claim_id}: {error}")
            return ExtractionRecord(
                claim_id=claim_id,
                receipt_status=None,
                personal_items_included=None,
                shared_with_others=None,
                extraction_status=status,
            )
        return ExtractionRecord(
            claim_id=claim_id,
            receipt_status=extraction.receipt_status,
            personal_items_included=extraction.personal_items_included,
            shared_with_others=extraction.shared_with_others,
            extraction_status=status,
        )


def extract_claims(claims, extractor: GeminiExtractor) -> list[ExtractionRecord]:
    results: list[ExtractionRecord] = []
    for index, claim in enumerate(claims, start=1):
        results.append(extractor.extract_claim(claim.claim_id, claim.claim_note))
        if index % 10 == 0:
            print(f"Gemini: {index}/{len(claims)} claims processed")
    return results


def _normalise_bool(value: str) -> bool:
    return value.strip().lower() == "true"


def evaluate_dev_set(
    dev_path: Path, extractor: GeminiExtractor
) -> tuple[list[dict], dict[str, float]]:
    rows: list[dict] = []
    with dev_path.open("r", encoding="utf-8-sig", newline="") as handle:
        for record in csv.DictReader(handle):
            extraction, _status, _error = extractor.extract_text(record["Text"])
            for field in FIELDS:
                gold_raw = (record.get(f"gold_{field}") or "").strip()
                predicted_raw = getattr(extraction, field) if extraction is not None else ""
                if field == "receipt_status":
                    gold = gold_raw
                    predicted = predicted_raw or ""
                    correct = predicted == gold
                else:
                    gold = _normalise_bool(gold_raw)
                    predicted = bool(predicted_raw) if predicted_raw != "" else None
                    correct = predicted == gold
                rows.append(
                    {
                        "DevID": record["DevID"],
                        "Field": field,
                        "Gold": str(gold).lower() if isinstance(gold, bool) else gold,
                        "Predicted": str(predicted).lower()
                        if isinstance(predicted, bool)
                        else predicted,
                        "Correct": "true" if correct else "false",
                    }
                )

    by_field: dict[str, list[bool]] = defaultdict(list)
    for row in rows:
        by_field[row["Field"]].append(row["Correct"] == "true")
    accuracy = {field: sum(values) / len(values) for field, values in by_field.items()}
    return rows, accuracy


def write_dev_eval(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["DevID", "Field", "Gold", "Predicted", "Correct"],
        )
        writer.writeheader()
        writer.writerows(rows)


def write_extractions(rows: list[ExtractionRecord], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "ClaimID",
                "receipt_status",
                "personal_items_included",
                "shared_with_others",
                "ExtractionStatus",
            ]
        )
        for row in rows:
            writer.writerow(
                [
                    row.claim_id,
                    row.receipt_status or "",
                    ""
                    if row.personal_items_included is None
                    else str(row.personal_items_included).lower(),
                    "" if row.shared_with_others is None else str(row.shared_with_others).lower(),
                    row.extraction_status,
                ]
            )
