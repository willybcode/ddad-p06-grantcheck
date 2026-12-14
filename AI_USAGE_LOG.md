# AI usage log

Project: `P06` · Version: team · Members: Bill Tucker, **Maleki Mohammadali**

## Tools used

| Tool | Used for |
|---|---|
| AI coding assistant | validation structure, SQL drafts, Power Fx/flow drafts, README wording |
| Gemini API (`gemini-3.1-flash-lite`) | the application's own ClaimNote extraction (part of the project, not a coding assistant) |

## Checked or corrected AI answers (at least 3)

### 1. Gemini bulk run was rate-limited

- **Component:** Python / Gemini.
- **What we asked:** how to process 60 ClaimNotes reliably with the free Gemini tier.
- **What the AI suggested:** retry the API call a few times on errors.
- **What was wrong or missing:** the first bulk run produced 23/60 `failed`
  extractions because the requests arrived faster than the free-tier limit;
  three quick retries did not cross the rate-limit window.
- **How we checked it:** inspected `output/extractions.csv`, saw that the
  failures started after the first batch, and reran only the uncached claims.
- **What we used in the end:** a 4-second minimum interval between real API
  calls plus the existing one-validation-retry/three-API-attempt policy. The
  rerun had **0 failures**.

### 2. Amount formatting in `cases.csv`

- **Component:** Python / CSV output.
- **What we asked:** how to write the claim amount to `cases.csv`.
- **What the AI suggested:** `format(amount, "f")`.
- **What was wrong or missing:** on a `float` this writes six decimal places
  (`523.560000`), which is not the clean numeric value in the brief and makes
  the output harder to compare.
- **How we checked it:** the first `cases.csv` showed the extra decimals; a
  unit test now checks the written amount.
- **What we used in the end:** `CaseRecord.amount` is a `Decimal`, and the CSV
  writer uses `str(case.amount)`.

### 3. Receipt prompt was under-specified

- **Component:** Gemini prompt.
- **What we asked:** draft the ClaimNote extraction prompt.
- **What the AI suggested:** list the three fields and the allowed values.
- **What was wrong or missing:** the dev set contains “photo”, “scan”, “PDF
  copy” and “original invoice”; without an explicit rule the model wavered
  between `copy` and `original`.
- **How we checked it:** ran the prompt on `data/llm_dev_set.csv` and compared
  with the `gold_` columns.
- **What we used in the end:** added the explicit hint “photo/scan/PDF counts
  as copy”, the private-item examples and the no-extra-keys rule. Dev-set
  accuracy is now 100% per field.

### 4. rclone was not usable on the university tenant

- **Component:** Power Automate / F1 integration.
- **What we asked:** how to upload the run report to OneDrive from Python.
- **What the AI suggested:** rclone with a OneDrive remote.
- **What was wrong or missing:** the university blocks the rclone enterprise app
  (`AADSTS50105`), and Microsoft Graph Command Line Tools also needs admin
  approval. The suggestion was technically correct but not deployable here.
- **How we checked it:** the browser showed the exact AADSTS50105 and
  “Need admin approval” pages; no token was obtained.
- **What we used in the end:** a standard OneDrive `When a file is created` flow
  with a manual/Graph token bridge, documented in the README. The F1 contract
  remains the same.

## Parts written without AI

- The final choice of validation order, the boundary tests, the R3 business
  tolerance (45 days) and the manual F1 bridge were decided by the team after
  checking the brief and the tenant limitations.
