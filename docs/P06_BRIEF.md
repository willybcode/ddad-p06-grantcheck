# P06 — GrantCheck: mobility expense claims

> This file describes **both versions** of the project: the **team** version (full-time students, 3 per team) and the **solo** version (part-time students, one person). Read `../PROJECT_RULES.md` first: it defines what every project must contain, the output files and the grading. This brief adds only what is specific to this project.
>
> **No rule of this project depends on today's date.** Do not reject or flag a row because a date lies in the future or in the past; check dates only as Section 3 and `PROJECT_RULES.md` say.

## 1. Scenario

The university's international office pays back travel costs of students and staff who visited partner universities. Participants submit expense claims in the currency they paid in, with a short note about the receipt. The programme officer wants a review queue of claims above the category cap in forints, claims without a proper receipt or with personal items, late submissions, and participants who exceed their total mobility budget.

A programme officer confirms the issue, marks it as a false positive or asks for more information. No real reimbursement is approved or refused by the application.

## 2. Team and solo version at a glance

| | Team (3 students) | Solo (1 student) |
|---|---|---|
| Records file | `data/claims_team.csv` (66 rows) | `data/claims_solo.csv` (24 rows) |
| Review rules (Section 6) | R1, R2, R3, R4, R5 | R1, R2, R3 |
| SQL reports (Section 7) | Q1, Q2, Q3, Q4, Q5 | Q1, Q2 |
| App (Section 8) | browse + review (with confirmed codes) + dashboard, approval gate on Resolve | browse + review, approval state shown |
| Flows (Section 9) | F1 with duplicate check and error path, F2, F3 (own idea) | F1, F2 |
| Feedback loop (Section 10) | review of every case, precision per rule, tuning of R3 | — |
| Extensions | two from the menu in `PROJECT_RULES.md`, Section 3.10 | — |

Both records files contain some **invalid rows** on purpose. Your validation must find them (`PROJECT_RULES.md`, Section 3.1).

## 3. Data files (`data/`)

All files are UTF-8 CSV with a header row, comma separator and a decimal **point**. The data is synthetic.

### `participants.csv` — master data, 10 rows

| Column | Type | Meaning |
|---|---|---|
| `ParticipantID` | text | primary key |
| `ParticipantAlias` | text | synthetic display name |
| `Department` | text | home department |
| `Role` | text | Student or Staff |
| `MobilityBudgetHUF` | integer | total amount the participant may claim for the trip, HUF |

### `categories.csv` — master data, 5 rows

| Column | Type | Meaning |
|---|---|---|
| `CategoryCode` | text | primary key |
| `CategoryName` | text | category name |
| `CapHUF` | integer | largest amount accepted for one claim of this category, HUF |

### `claims_team.csv` and `claims_solo.csv` — the records to check (one row = one expense claim)

| Column | Allowed format | Meaning |
|---|---|---|
| `ClaimID` | text, unique | unique claim ID, e.g. CL-7001 |
| `ParticipantID` | must exist in `participants.csv` (`ParticipantID`) | reference to participants.csv |
| `CategoryCode` | must exist in `categories.csv` (`CategoryCode`) | reference to categories.csv |
| `ExpenseDate` | date `YYYY-MM-DD` | YYYY-MM-DD, the day the cost was paid |
| `SubmittedDate` | date `YYYY-MM-DD` | YYYY-MM-DD, the day the claim was submitted |
| `Amount` | number, 0.01–10000000; decimal point optional (`12` or `12.5`), comma not allowed | amount in the original currency (decimal point) |
| `Currency` | one of: `EUR`, `GBP`, `CZK`, `PLN`, `CHF`, `HUF` | ISO currency code |
| `ClaimNote` | free text | free-text note written by the participant (input for Gemini) |

The solo file contains the first 18 valid records of the team file plus the same 6 invalid rows.

### `llm_dev_set.csv` — labelled texts for testing your Gemini prompt

10 texts in the style of `ClaimNote`, with the correct answers in the `gold_…` columns (lists are written as JSON, Booleans as `true`/`false`). Use it to measure the accuracy of your extraction (`PROJECT_RULES.md`, Section 3.3).

## 4. Public API

- **API:** Frankfurter exchange rates (European Central Bank reference rates). Documentation: <https://frankfurter.dev/>
- **Example request:** `GET https://api.frankfurter.dev/v1/2026-07-14?base=EUR&symbols=HUF`
- **What you need from it:** The HUF rate of the claim currency on ExpenseDate (base = the claim currency, symbols = HUF). For a weekend or holiday the API returns the last available rate and its actual date. HUF needs no conversion.
- **Store it in SQLite as:** `api_rates (Currency, RequestDate, RateDate, RateToHUF)`
- Ask for the claim/order currency directly: `/v1/{date}?base={Currency}&symbols=HUF` (or one time-series request per currency). Use the returned rate as it is; do not compute cross rates yourself.
- Round only the final forint amount, half up (in Python use `decimal` or `int(x + 0.5)`; Python's `round()` rounds halves to even). SQLite's `ROUND()` already rounds halves up.
- HUF amounts need no API call: their rate is 1 by definition. Do not store HUF rows in the API table; in SQL use a `LEFT JOIN` and `COALESCE(RateToHUF, 1)`.
- No API key is needed. Call it politely: cache the responses, so that a rerun does not call the API again.
- Check the documentation yourself; the example shows the idea, not necessarily every parameter you need.

## 5. Gemini extraction

From the free-text column **`ClaimNote`** of every accepted record, extract a JSON object with exactly these fields:

| Field | JSON type | Allowed values / meaning |
|---|---|---|
| `receipt_status` | string | one of: original, copy, missing |
| `personal_items_included` | boolean | true if the amount also contains private items (alcohol, minibar, souvenirs, private nights) |
| `shared_with_others` | boolean | true if the cost was paid for or shared with other people |

Hint for the prompt: A photo, scan or PDF of a receipt counts as copy.

## 6. Review rules

A record that matches a rule gets a **flag**. One record can match several rules. RiskScore of a flag: High = 0.9, Medium = 0.6.

| Rule | ReasonCode | Severity | Input | Condition | Version |
|---|---|---|---|---|---|
| R1 | `OVER_CATEGORY_CAP` | High | API | AmountHUF = Amount × (rate to HUF on ExpenseDate), rounded half up to whole forints. Flag if AmountHUF is strictly greater than the category's CapHUF. | team and solo |
| R2 | `RECEIPT_PROBLEM` | Medium | Gemini | Gemini extracted receipt_status = missing, or personal_items_included = true. | team and solo |
| R3 | `LATE_SUBMISSION` | Medium | data | SubmittedDate is more than 30 days after ExpenseDate (difference in days > 30). Exactly 30 days is still on time. | team and solo |
| R4 | `BUDGET_EXCEEDED` | High | API, several rows together | The sum of AmountHUF of all accepted claims of a participant is strictly greater than the participant's MobilityBudgetHUF. Flag every claim of that participant. | team only |
| R5 | `SHARED_MEAL_OR_TRANSPORT` | Medium | Gemini + data | Gemini extracted shared_with_others = true and CategoryCode is `MEALS` or `LOCAL` (a shared meal or taxi needs the names of the other people). | team only |

**Boundary cases.** Your code must handle these exactly as stated, and your tests must cover them:

- A HUF claim exactly equal to the category cap is not flagged by R1.
- A claim submitted exactly 30 days after ExpenseDate is not late (R3).
- A weekend ExpenseDate gets the rate of the previous working day (check RateDate).

## 7. SQL reports

Write each report as one SQL query in `sql/queries.sql` and save its result as `output/sql/Qn.csv`. The result must have exactly these columns, in this order.

| Report | Title | Result columns | Rows and sort order | Version |
|---|---|---|---|---|
| Q1 | Late claims | ClaimID, ParticipantAlias, CategoryName, ExpenseDate, SubmittedDate, DaysToSubmit | Claims with DaysToSubmit (SubmittedDate minus ExpenseDate in days) greater than 30. Sort by DaysToSubmit descending, then ClaimID. | team and solo |
| Q2 | Claims by category in HUF | CategoryName, ClaimCount, TotalHUF, MaxClaimHUF | AmountHUF of each claim as in R1 (HUF claims unchanged); TotalHUF is the sum, MaxClaimHUF the largest value. Sort by TotalHUF descending. | team and solo |
| Q3 | Participants over budget | ParticipantAlias, Role, ClaimCount, TotalHUF, MobilityBudgetHUF | Participants whose TotalHUF is greater than MobilityBudgetHUF (R4). Sort by ParticipantAlias. | team only |
| Q4 | Review cases by department | Department, ClaimCount, CaseCount, HighCaseCount | A claim counts once, even with several flags. Sort by Department. | team only |
| Q5 | Participants ranked by submission speed | ParticipantAlias, ClaimCount, AvgDaysToSubmit, SlowRank | One row per participant with claims. AvgDaysToSubmit = average of (SubmittedDate − ExpenseDate) in days, rounded to 1 decimal. SlowRank = rank by the unrounded average, slowest = 1; equal averages share a rank (`RANK()`). Sort by SlowRank, then ParticipantAlias. | team only |

If a report needs a value computed in Python (for example a converted amount or a number of working days), store that value in SQLite as well, so the query can use it. Q5 (team) must use a window function (`... OVER (...)`) or a CTE (`WITH ...`), as its description says.

## 8. App

Import `output/cases.csv` into a SharePoint list named **`P06 Review Queue`** (`PROJECT_RULES.md`, Section 3.6). Besides the common case columns, `cases.csv` and the list must contain these context columns, so the reviewer can decide without opening other files:

`ParticipantAlias`, `CategoryName`, `Amount`, `Currency`, `AmountHUF`, `receipt_status`

(Columns from master files, the API or the Gemini extraction are looked up in Python before export.)

## 9. Flows

- **F1 (team and solo):** the Python pipeline sends the run report to your HTTP flow; the flow writes it into the Excel table and answers with a receipt (`PROJECT_RULES.md`, Section 3.7).
- **F2 (team and solo):** the reviewer requests approval from the app; a High case goes to the approver (yourself), a Medium case gets `NotRequired`; the decision is written back to the list (`PROJECT_RULES.md`, Section 3.7).
- **F3 (team only):** your own flow. An idea that fits this project: a monthly PDF summary of the participants over budget, generated from a Word template and saved to OneDrive. You may choose another idea, but it must use at least one Power Automate feature that was not covered in class. Send messages only to your own university address or your own Teams chat.

## 10. Review guideline and feedback loop (team only)

The members of a team act as the reviewers described in Section 1. They review **every case** in the app and record which reason codes of the case they confirm. Then the team measures how precise each rule is and tunes one rule (`PROJECT_RULES.md`, Section 3.9).

**Guideline for the reviewers**

1. Check every reason code of the case: is its condition really true? Use the record, the master data and the API values, and **read the original `ClaimNote` yourself** instead of trusting the Gemini extraction. A code whose condition is not true (for example because Gemini misread the text) is not confirmed.
2. **Business tolerance for R3 `LATE_SUBMISSION`.** The grant office accepts claims submitted **up to 45 days** after the expense; the 30-day limit is only a reminder. A claim submitted 31–45 days after the expense is tolerated: its LATE_SUBMISSION flag is a false positive.
3. `ConfirmedCodes` = the confirmed codes of the case. `ReviewDecision` = `Confirmed` if at least one code is confirmed, `FalsePositive` if none is. Use `NeedsMoreInfo` only if the text really does not allow a decision.
4. `ReviewerNotes`: one sentence; for a code you do not confirm, say why (e.g. *tolerated: within the business tolerance* or *the text does not say this*).

**Rule to tune: R3 `LATE_SUBMISSION`.** The rule in Section 6 is stricter than the business tolerance above, so some of its flags will not be confirmed. After the review, measure the precision of every rule, analyse the reviewed R3 flags, and choose a new threshold for R3 from the data: it must remove the flags the reviewers did not confirm and keep every confirmed one. The threshold of Section 6 stays the default of your pipeline (so that `output/` can be compared with the reference); the tuned value is a parameter that writes `output/tuned/`.

## 11. Checklist for this project

- [ ] Rejected rows found with the right reason codes (team: 6 of 66, solo: 6 of 24).
- [ ] API data stored, R1 computed from it.
- [ ] Gemini extraction with JSON schema; accuracy on `llm_dev_set.csv` reported.
- [ ] Rules R1, R2, R3, R4, R5 (team) / R1, R2, R3 (solo), boundary cases tested.
- [ ] SQL reports Q1, Q2, Q3, Q4, Q5 (team) / Q1, Q2 (solo).
- [ ] `P06 Review Queue` list and the review app.
- [ ] Flows F1 and F2 (team: also F3).
- [ ] Team: every case reviewed by the guideline of Section 10; `reviews.csv`, rule precision, R3 tuned with a before/after comparison.
- [ ] Team: two extensions from `PROJECT_RULES.md`, Section 3.10.

The full grading checklist is in `../GRADING_CHECKLIST.md`.
