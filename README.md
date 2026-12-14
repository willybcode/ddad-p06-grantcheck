# P06 — GrantCheck: mobility expense claims (team)

[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)

> Replace `OWNER/REPO` after pushing the repository to GitHub.

Members: Bill Tucker, **[teammate name]** · Version: **team**

## Current status

| Component | Status |
|---|---|
| Local pipeline (validation, API, Gemini, rules, SQLite, Q1–Q5) | **Done** — 66/60/6, 0 Gemini failures, 100% dev accuracy |
| Review import, precision, R3 tuning | **Done** — verified with a synthetic review set (R3 0.43 → 1.00) |
| SharePoint list `P06 Review Queue` | **Done** — 31 cases, all review columns |
| Canvas app `P06 Review App` | **Done and published** — browse, review, dashboard, plus a working **Request approval** button that calls F2. Verified in the published app: CL-7020 → `Approval: Pending` in the app and in the list. |
| F1 Python report/receipt client | **Done** — manual OneDrive bridge, folder-sync mode + HTTP variant |
| F1 Power Automate flow | **Built and verified for a new run** — report → Excel row → `recorded` receipt → Python validated it. Known issues: (1) the Excel `tblProjectRuns` table has been cleaned (verified download: header + the single valid `a7bd91b5-…` row, table ref `A1:J2`); (2) OneDrive stores `.json` uploads as `application/octet-stream`, which Parse JSON rejects — the Python client therefore writes `report_<run_id>.txt` (JSON content), which parses correctly; (3) duplicate detection verified live: re-uploading the same `report_<run_id>.txt` returned a `duplicate` receipt and added no new row (Condition: `length(body('List_rows_present_in_a_table')?['value']) is greater than 0`, with both operands entered as fx tokens). The `tblProjectRuns` table now holds exactly one clean run row (`A1:J2`), verified by SHA-256 after the final upload. |
| F2 Power Automate flow (`P06_F2_Request_Approval`) | **Built and verified end-to-end** — Power Apps (V2) trigger (`itemId`, read as `triggerBody()?['text']`), `Get item`, guard `Condition` (blocks items already `Pending`/`Approved`), `Update item` (`Pending` for High / `NotRequired` for Medium + `ApprovalDate`), `Respond`, High-severity approval branch (`Start and wait for an approval`), and write-back of `Approved`/`Rejected`, approver comment and timestamp. Verified with CL-7010 (High): `Pending` → approval → `Approved` + `"comment test 3"`. Called from the app as `'PowerAppV2->Getitem,Condition'` (Power Fx keeps the original identifier after the rename). Caveat: the designer occasionally drops parameters on save — always reload and confirm. |
| F3 Power Automate flow | **Built and verified** — SharePoint trigger on `P06 Review Queue` with trigger condition `Status = Resolved`; sends a notification email. Live test run succeeded (email action `Succeeded`). |
| Human review of all 31 cases | **Done** — all 31 decided (`Confirmed` / `FalsePositive`) with confirmed codes and notes in `P06 Review Queue`; 3 Medium cases resolved (F3 notifications fired). Precision: R1 1.0, R2 1.0, **R3 0.43**, R4 1.0, R5 1.0 |
| X4 data-quality report | **Done** |
| X6 CI | Workflow ready; GitHub repo/badge/evidence pending |

Detailed build instructions:

- `docs/APP_BUILD_GUIDE.md` — screens, control names, Power Fx, choice-field fixes.
- `docs/FLOW_BUILD_GUIDE.md` — F1 manual/HTTP bridge, F2 approval, F3 monthly PDF.

## 1. Architecture

```mermaid
flowchart TD
    A[data/claims_team.csv + master files] --> B[Python validation]
    B -->|rejected_rows.csv| R[Rejected rows]
    B --> C[Frankfurter API client]
    C -->|api_cache + api_rates| D[(SQLite)]
    B --> E[Gemini ClaimNote extraction]
    E -->|extractions + llm_cache| D
    D --> F[Rules R1–R5]
    F --> G[flags.csv / cases.csv]
    G --> H[SharePoint list P06 Review Queue]
    H --> I[Canvas app: browse, review, dashboard]
    I --> J[F2 approval flow]
    G --> K[F1 run-report flow]
    K --> L[Excel tblProjectRuns + receipt]
    H --> M[Review export]
    M --> N[reviews.csv]
    N --> O[Precision + R3 tuning]
```

The local pipeline is one command and rebuilds every local output from `data/`.
The Power Platform side uses the university's default environment. The F1 HTTP
trigger is premium and is not available on the course account; the working
fallback is documented in section 7.

## 2. Setup

- Python 3.10+
- `python3 -m venv .venv`
- `.venv/bin/pip install -r requirements.txt`
- Create `.env` with the **names** below (never commit it):
  - `GEMINI_API_KEY`
  - `FLOW_URL` (only when using the HTTP variant of F1)
  - `GRAPH_TOKEN` (only for the Graph-based transport)

## 3. Commands

| Purpose | Command |
|---|---|
| Full local pipeline | `.venv/bin/python main.py --scope team` |
| Validation only | `.venv/bin/python main.py --scope team --validate-only` |
| Tests | `.venv/bin/pytest -q` |
| Lint | `.venv/bin/ruff check .` |
| Data-quality report (X4) | `.venv/bin/python main.py --scope team --data-quality` |
| Import the reviewers' export | `.venv/bin/python main.py --scope team --import-reviews <exported.csv>` |
| Write the tuned R3 outputs (45 days) | `.venv/bin/python main.py --scope team --tuned-late-days 45` |
| Send/write the run report (F1) | `.venv/bin/python main.py --scope team --send-report` |
| F1 automatic folder-sync mode | `.venv/bin/python main.py --scope team --send-report --outbox <sync>/P06/outbox --receipts <sync>/P06/receipts` |
| Validate a downloaded F1 receipt | `.venv/bin/python main.py --scope team --check-receipt output/flow_receipt.json` |

## 4. Results of the final run

| Item | Value |
|---|---|
| Records | 66 |
| Accepted | 60 |
| Rejected | 6 (`MISSING_ID`, `DUPLICATE_ID`, `UNKNOWN_REFERENCE`, `INVALID_DATE`, `INVALID_VALUE` ×2) |
| API rates stored | 51 (HUF uses rate 1 and is not stored) |
| Gemini extraction failures | 0 |
| Flags | R1=6, R2=12, R3=7, R4=6, R5=7 |
| Cases | 31 (12 High, 19 Medium) |
| Gemini dev-set accuracy | receipt_status 100%, personal_items_included 100%, shared_with_others 100% |

## 5. Database schema

```mermaid
erDiagram
    participants ||--o{ claims : ParticipantID
    categories ||--o{ claims : CategoryCode
    claims ||--o| extractions : ClaimID
    claims ||--o{ flags : ClaimID
    claims ||--o| cases : CaseID
    cases ||--o| reviews : CaseID
    cases ||--o{ review_codes : CaseID
    claims {
        text ClaimID PK
        text ParticipantID FK
        text CategoryCode FK
        text ExpenseDate
        text SubmittedDate
        real Amount
        text Currency
        text ClaimNote
        int AmountHUF
        int DaysToSubmit
    }
    api_rates {
        text Currency PK
        text RequestDate PK
        text RateDate
        real RateToHUF
    }
    flags {
        text ClaimID PK
        text RuleID PK
        text ReasonCode
        text Severity
        real RiskScore
    }
    cases {
        text CaseID PK
        text Severity
        real RiskScore
        text ReasonCodes
        text Status
        text ParticipantAlias
        text CategoryName
        real Amount
        text Currency
        int AmountHUF
        text receipt_status
    }
    reviews {
        text CaseID PK
        text ReviewDecision
        text ReviewerNotes
    }
    review_codes {
        text CaseID PK
        text ReasonCode PK
    }
```

## 6. Gemini extraction

- Model: `gemini-3.1-flash-lite`.
- Structured output: the request sends `response_mime_type="application/json"` and
  `response_json_schema=Extraction.model_json_schema()`.
- Validation: Pydantic, with `extra="forbid"`; an invalid answer is retried once.
  API errors are retried at most three times. Successful answers are cached in
  `output/llm_cache.json`.
- The prompt defines the role, the three fields, the allowed values, the exact
  JSON shape and the no-extra-categories rule. A photo/scan/PDF counts as a copy.
- Dev-set accuracy: **100% per field** (`output/llm_dev_eval.csv`).
- A first bulk run hit the free-tier request limit; adding a 4-second minimum
  interval removed the 429 failures (see `AI_USAGE_LOG.md`).

## 7. App and flows

- List: **`P06 Review Queue`** in the university personal SharePoint site,
  31 cases, `CaseID` as the Title column, with `Severity`, `Status`,
  `ReviewDecision` as Choice columns and the context/review/approval columns.
- App: **`P06 Review App`**, blank tablet canvas app, published. Screens:
  - `Screen1` — browse: gallery sorted by `RiskScore`, Severity and Status
    filters, CaseID/participant search, Dashboard button.
  - `Screen2` — review: all context columns, decision, notes, confirmed codes,
    Start review, Save review, Resolve, Back, Refresh approval, and
    **Request approval** (calls F2 with `varCase.ID` and shows the flow's
    `message`).
  - `Screen3` — dashboard: total, High, New, In review and Resolved counts.
- F1: **OneDrive file-drop fallback** — standard `When a file is created`
  trigger; Python writes `report_<run_id>.txt` to `P06/outbox`, the flow writes
  the Excel row and `receipt_<run_id>.json` to `P06/receipts`. The HTTP trigger
  is premium and unavailable. The Python client supports:
  - **automatic folder-sync mode** (preferred): write directly into a locally
    synced OneDrive outbox and poll the synced receipts folder;
  - **manual bridge**: upload the report and download the receipt;
  - **HTTP**: if a premium URL is available.
  The exact flow actions/expressions are in `docs/FLOW_BUILD_GUIDE.md`.
- F2: **built and verified** — Power Apps (V2) trigger (`itemId`), guard,
  status update (`Pending` / `NotRequired` + date), `Respond`, High-severity
  approval request, then write-back of outcome, approver comment and timestamp.
  Tested with CL-7010: `Pending` → approval → `Approved` + comment.
- F3: **built and verified** — SharePoint `When an item is created or modified`
  on `P06 Review Queue` with trigger condition `Status = Resolved`; sends the
  notification email (live run succeeded).

Flow packages and the app export are in `exports/`:

- `bcodjia_review_app.msapp` — the canvas app (18-entry package, validated)
- `P06_F1_RunReport.zip`, `P06_F2_RequestApproval.zip`,
  `P06_F3_ResolvedCaseNotification.zip` — Power Automate packages, each with a
  `definition.json` and connection references that are re-bound on import.

## 8. Feedback loop

- Every case is reviewed in the app. `ConfirmedCodes` and `ReviewerNotes` are
  recorded for each case. The per-case briefing, facts and rationale for the
  completed round are in `docs/REVIEW_PACK.md`.
- Export the list and run `--import-reviews`; the import writes
  `output/reviews.csv` and reports unknown cases, missing decisions, invalid
  codes and decision/code mismatches. The completed round was imported from the
  live list export (`output/reviews_export.csv`, 31 rows, no validation problems).
- `output/rule_precision.csv` comes from the `-- PRECISION` query. Measured after
  the review round: R1 1.00, R2 1.00, **R3 0.43**, R4 1.00, R5 1.00.
- R3 is tuned against the business tolerance: 31–45 days are tolerated, so the
  tuned threshold is **45 days**. The default remains 30 days.
- `--tuned-late-days 45` writes `output/tuned/flags.csv`,
  `output/tuned/cases.csv` and `output/tuning_before_after.csv`; the measured
  before/after is R3 precision **0.43 → 1.00** (7 flags / 3 confirmed →
  3 flags / 3 confirmed) with 31 → 30 cases.

The review round replaced the earlier synthetic review set, so the precision
table, R3 chart and before/after discussion now use real reviewer decisions.

## 9. Extensions

- **X4 — data-quality report:** `python main.py --data-quality` writes
  `output/data_quality.html` with per-column profiles, charts for numeric/date
  columns, rejected rows by reason and three observations. Implemented in
  `src/data_quality.py`.
- **X6 — continuous integration:** `.github/workflows/ci.yml` runs `ruff` and
  `pytest` on every push. The badge will be added after the GitHub repository is
  created; a failing run and its fix will be linked in the final README.

## 10. Known limitations

- The course account has no Power Automate Premium, so the F1 HTTP trigger is
  unavailable. The OneDrive/SharePoint workarounds are documented; the manual
  file-drop keeps the demo runnable without a paid licence.
- The university tenant blocks rclone and third-party Graph apps (`AADSTS50105`)
  and requires admin approval for Microsoft Graph Command Line Tools. The
  project therefore uses either a manually supplied token or the manual bridge.
- The SharePoint connector in Power Apps shows a “per user plan” warning; the
  app preview works, but data-bound playback must be verified before grading.
- The Power Automate designer intermittently drops actions or individual action
  parameters when saving (observed repeatedly in the F2 flow). After any edit,
  reload the flow and confirm the action/parameter is still present before
  testing.
- The Gemini free tier is rate-limited; a 4-second interval is used.
- Only synthetic course data is sent to Gemini.
- The local Linux environment has no official OneDrive sync client; the
  folder-sync mode is ready for a Windows/macOS/synced setup, and the manual
  bridge is the current demo fallback. The instructor approved this limitation.
- OneDrive stores browser-uploaded `.json` files as `application/octet-stream`,
  which `Parse JSON` rejects. Upload the run report as `.txt` (the content stays
  JSON) or set the file's content type to `application/json`.
- The F1 Excel row values must be inserted as dynamic-content tokens, not typed
  `@{...}` text; otherwise they are stored literally and the Excel duplicate
  filter never matches.
