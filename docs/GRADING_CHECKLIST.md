# Grading checklist

The instructor grades with exactly this list (in an Excel copy). Each item is **met** (full points), **partly met** (half points) or **not met** (0). The points of an item depend on the version (team or solo); where the expectations differ, the expectation of your version applies. Components J and K are part of the team version only.

Your results are compared with the reference results computed from the same data, the same API and correct extractions. Differences in the Gemini part are acceptable if you can explain them.

## A. Python pipeline and validation (team 10 points, solo 12 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| A1 | 2 | 3 | One documented command runs the whole local pipeline from `data/` into `output/`; a rerun gives the same results without duplicates. | as stated | as stated |
| A2 | 4 | 5 | Accepted/rejected counts and `output/rejected_rows.csv` (SourceRow, RecordID, ReasonCode) match the reference. | 66 rows: 60 accepted, 6 rejected | 24 rows: 18 accepted, 6 rejected |
| A3 | 4 | 4 | `pytest` passes; tests cover every reason code, every rule and every boundary case of the brief; no test calls the real API, Gemini or a flow. | at least 25 tests, also for the review import, the precision and the tuned threshold | at least 8 tests |

## B. Public API (team 8 points, solo 10 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| B1 | 3 | 4 | Real HTTP calls to the API of the brief, with a timeout; a failed call stops the run with a clear message (no invented default values). | as stated | as stated |
| B2 | 2 | 3 | API responses are cached (a rerun makes no new calls) and the used values are stored in the API table named in the brief. | as stated | as stated |
| B3 | 3 | 3 | R1 flags match the reference result. | as stated | as stated |

## C. Gemini extraction (team 10 points, solo 14 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| C1 | 4 | 5 | Structured output: the JSON schema is sent with the Gemini request; every answer is validated in Python; an invalid answer is retried once, then reported; the key comes from `GEMINI_API_KEY`. | as stated | as stated |
| C2 | 2 | 4 | Extractions are cached and stored: `extractions` table and `output/extractions.csv`, one row per accepted record, all fields of the brief. | as stated | as stated |
| C3 | 4 | 5 | Evaluation on `llm_dev_set.csv`: `output/llm_dev_eval.csv` and per-field accuracy in the README; at least 80 % per field, or a documented error analysis with the prompt changes. | as stated | as stated |

## D. Review rules and cases (team 10 points, solo 10 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| D1 | 5 | 5 | `output/flags.csv` as specified; the flags of the non-API rules match the reference (the Gemini rules are checked against the submitted extractions; R1 is graded in B3). | R2–R5 | R2–R3 |
| D2 | 3 | 3 | `output/cases.csv` as specified: one row per flagged record, Severity, RiskScore, ReasonCodes, the context columns of the brief, correct sort order. | as stated | as stated |
| D3 | 2 | 2 | The boundary cases of the brief behave as stated (in the tests and explained in the demo). | as stated | as stated |

## E. SQLite and SQL reports (team 10 points, solo 12 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| E1 | 3 | 4 | `output/project.sqlite` is rebuilt in every run with the specified tables, primary and foreign keys, accepted records only; schema diagram in the README. | plus the tables `reviews` and `review_codes` | as stated |
| E2 | 5 | 6 | All reports of the version are in `sql/queries.sql`; `output/sql/Qn.csv` match the reference (columns, rows, sort order). | Q1–Q5; Q5 with a window function or a CTE | Q1–Q2 |
| E3 | 2 | 2 | In the demo: explains one join and what one aggregate counts. | as stated | as stated |

## F. App (team 12 points, solo 16 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| F1 | 2 | 3 | SharePoint list `<Pxx> Review Queue` imported from `cases.csv` (CaseID in Title) with the review and approval columns and the column types of PROJECT_RULES Section 3.6. | plus the column `ConfirmedCodes` | as stated |
| F2 | 3 | 4 | Blank canvas app (not generated); browse screen: gallery sorted by RiskScore, Severity and Status filters, CaseID search. | as stated | as stated |
| F3 | 4 | 5 | Review screen: context columns, decision and notes saved to the list; notes required; Start review / Resolve rules as in Week 7; success and error messages. | plus the confirmed codes picked from the case's reason codes, and the decision checked against them | as stated |
| F4 | 3 | 4 | Approval features of the app, and the dashboard for teams (PROJECT_RULES Section 3.6). | dashboard screen with at least 3 numbers or charts, and the approval gate (a High case can be resolved only when Approved) | approval state (ApprovalStatus, comment) on the review screen, with a Refresh button |

## G. Flows (team 10 points, solo 12 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| G1 | 4 | 5 | F1: Python sends the run report (separate command/option); the flow adds one row to `tblProjectRuns` and answers the receipt; Python sends exactly one request with a timeout, checks and saves the receipt; alert email when `alert` is true. | plus: same `run_id` again → `duplicate` without a new row; Try/Catch error path with HTTP 500 | receipt `recorded` |
| G2 | 3 | 4 | F2: approval requested from the app for a High case; `Pending`, then `Approved`/`Rejected` with comment and date in the list; the app gets its answer at once. | as stated | as stated |
| G3 | 3 | 3 | Third flow requirement of the version. | F3: own flow with at least one feature not covered in class, documented with a successful run | F1 client errors: a timeout, a non-2xx answer and an invalid receipt each give a clear message (shown in tests or in the demo) |

## H. Documentation and demo (team 2 points, solo 4 points)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| H1 | 1 | 2 | README with architecture diagram, setup, environment variable names, commands and known limitations; no secrets anywhere in the submission. | as stated | as stated |
| H2 | 1 | 2 | `AI_USAGE_LOG.md` with at least 3 checked or corrected AI answers; the live demo follows the demo script within the time limit. | plus `CONTRIBUTIONS.md`; demo 20 minutes | demo 10 minutes |

## J. Feedback loop (team 12 points; team only)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| J1 | 3 | — | Every case reviewed in the app by the guideline of the brief (Section 10): decision, confirmed codes and notes; the decisions agree with the guideline for at least 90 % of the reviewed flags (checked with the reference). | as stated | — |
| J2 | 3 | — | Decisions back in the pipeline: separate import command, `output/reviews.csv`, tables `reviews` and `review_codes` with keys, loaded in every run; import problems are reported. | as stated | — |
| J3 | 3 | — | `output/rule_precision.csv` from one SQL query (`-- PRECISION`) with the definitions of PROJECT_RULES Section 3.9; consistent with `reviews.csv`. | as stated | — |
| J4 | 3 | — | Tuning of the rule named in the brief: analysis with a chart, threshold chosen from the data and made a parameter (default = brief), `output/tuned/`, `output/tuning_before_after.csv`, no confirmed flag lost; README section *Feedback loop*. | as stated | — |

## K. Extensions (team 6 points; team only)

| ID | Team | Solo | Requirement | Team expectation | Solo expectation |
|---|---:|---:|---|---|---|
| K1 | 3 | — | First extension from PROJECT_RULES Section 3.10: all acceptance criteria met and documented. | as stated | — |
| K2 | 3 | — | Second extension from PROJECT_RULES Section 3.10: all acceptance criteria met and documented. | as stated | — |

**Project total: 90 points in both versions** (the same for every member of a team).

## I. Individual defence (10 points per student)

| ID | Points | Requirement |
|---|---:|---|
| I1 | 4 | Explains a part they built, live in the code, the app or the flow. |
| I2 | 3 | Answers two questions about a part built by another member (solo: about a design decision). |
| I3 | 3 | Makes a small change on request and shows the effect (e.g. a rule threshold, a gallery column). |

**Final score of a student = project total (max 90) + own individual score (max 10).**
