# Demo guide — presenting GrantCheck from zero

**Who this is for:** a presenter who has never seen this project before.
Follow it literally, in order. Everything you click, type, and say is written
down. Total time: **about 20 minutes**, plus 15 minutes of preparation.

**The one-sentence story:**

> "Universities receive travel-expense claims — flights, hotels, meals,
> taxis. Checking every claim by hand is slow. We built GrantCheck: a Python
> program checks all claims against five rules, puts only the suspicious ones
> into a review queue, a person judges them in an app, risky cases get an
> extra approval, and the human decisions are fed back to make the rules
> better."

---

## Part 0 — Before the audience arrives (15 minutes)

Do all of this first. If anything here fails, fix it now, not in front of
everyone.

### 0.1 Sign in everywhere (same account every time)

Use the university account `bcodjia@mailbox.unideb.hu` in every Microsoft tab.
Sessions expire — if a tab shows a sign-in or a password prompt, sign in
**before** the demo.

Open these tabs, in this order:

| # | Tab | How to get there | What you should see |
|---|---|---|---|
| 1 | **Terminal** | Open the project folder (below) | a shell prompt |
| 2 | **Power Apps (published app)** | make.powerapps.com → **Apps** → **P06 Review App** → **Play** (or its "More commands" menu → Play) | "P06 GrantCheck — Review Queue" with a case list |
| 3 | **SharePoint list** | OneDrive/SharePoint personal site → **P06 Review Queue** list | a table of 31 cases |
| 4 | **Power Automate → Approvals · Received** | make.powerautomate.com → left menu **Approvals** | "P06 case approval request" items, or "no pending approvals" |
| 5 | **Outlook inbox** | outlook.cloud.microsoft | your inbox (for the F3 email later) |
| 6 | **OneDrive → P06 folder** | OneDrive → **P06** | subfolders `outbox` and `receipts`, plus `project_runs.xlsx` |
| 7 | **GitHub repo** | github.com/willybcode/ddad-p06-grantcheck | README + a green CI badge |

If the app tab shows **"Allow P06 Review App to access your data?"**, click
**Allow**. If it shows a sign-in screen, sign in, then come back.

### 0.2 Prepare the terminal

```bash
cd /home/codewilly/coder/doc-work/unideb-ds-msc/semester-1/data-driven-application-development/with-ai/project-work/wokr/p06-grantcheck
ls
```

You should see `main.py`, `src/`, `data/`, `output/`, `docs/`, `exports/`.
That folder is the whole project.

### 0.3 Pre-run the pipeline (so the demo cannot hang)

```bash
.venv/bin/python main.py --scope team
```

Expected lines near the end (exact wording may vary slightly):

```
Pipeline [team]: 66 rows, 60 accepted, 6 rejected
Gemini extraction failures: 0
Flags: R1=6, R2=12, R3=7, R4=6, R5=7
Cases: 31 total, 12 High, 19 Medium
```

- If it takes more than ~3 minutes (Gemini rate limit), let it finish during
  prep — results are cached, so later runs are fast.
- During the demo you will *show* this command and its output; you do not
  have to wait for a fresh run live (see Step 1 fallback).

### 0.4 Prepare the F1 report file (important — the flow is slow to notice uploads)

The F1 flow notices new files in OneDrive only every few minutes, so create
the demo file **early**:

```bash
.venv/bin/python main.py --scope team --send-report
cp output/report_*.txt /tmp/demo_report_copy.txt   # keep a second copy for the duplicate test
```

The terminal prints something like
`Report written for the manual OneDrive bridge: output/report_<id>.txt`.
**Use that `.txt` file** (not the old `.json` files in `output/`).
Remember the `<id>` — you will need it to recognise the receipt file later:
`receipt_<id>.json`.

Then, in the OneDrive tab: open **P06 → outbox**, click **+ Create or upload →
Files upload**, choose the `report_<id>.txt` from your `output/` folder.
By demo time its receipt should already be waiting in **P06 → receipts**.

### 0.5 Pick your demo cases (do this check in the app)

- **Approval demo case (High):** try **CL-7025** first (conference fee,
  over budget). Open it in the app: the **Approval** line must be **empty**.
  If it already says Pending/Approved, use **CL-7039**, then **CL-7045**,
  then **CL-7052**. Never use CL-7010, CL-7020, or CL-7024 — those were used
  in testing and the flow will (correctly) refuse them.
- **Resolve demo case (Medium):** open **CL-7013** (shared meal) and confirm
  its Status is **InReview** (its review is already saved, so Resolve will
  work immediately). If it already says Resolved — from a rehearsal — use
  **CL-7015** instead, and check that one the same way.

### 0.6 Close everything else

Close Excel if `project_runs.xlsx` is open anywhere (it blocks other tools).
Close unrelated tabs. Put the terminal and browser side by side if your
screen allows it.

---

## Part 1 — The demo script (20 minutes)

For every step: **Say** (words you can copy), **Do** (exact clicks/commands),
**See** (expected result), **If stuck** (fallback that still convinces).

### Step 1 — The problem and the pipeline · 0:00–3:00

**Say:**
> "This is GrantCheck. Universities pay travel expenses — flights, hotels,
> meals, taxis. Somebody has to check every claim against the rules. We
> automated that checking, and this is the data it starts from: 66 claims."

**Do:** in the terminal, run (or point at the pre-run):

```bash
.venv/bin/python main.py --scope team
```

**See:** `66 rows, 60 accepted, 6 rejected` … `Cases: 31 total, 12 High,
19 Medium`.

**Say:**
> "Six claims were already invalid — missing IDs, duplicates, bad dates.
> The other sixty were converted to forints using real exchange rates, and
> an AI model read each claim note to extract facts that are not in the
> spreadsheet, like 'receipt missing' or 'includes a minibar charge'.
> Zero extraction failures. Then five rules flagged problems: over the
> category cap, receipt problems, late submission, over the person's total
> budget, and shared costs. Thirty-one claims — three cases out of every
> ten — need a human look."

**If stuck:** if the live run is slow, say "this ran before the demo; the
files are identical" and show `output/cases.csv` and `output/flags.csv`
in your editor instead. Never debug Gemini live.

### Step 2 — The data-quality report (extension X4) · 3:00–4:00

**Say:**
> "Before analysing anything, we profiled the raw data. This is the
> data-quality report: column profiles, rejected rows by reason, and three
> observations about the dataset."

**Do:** open `output/data_quality.html` in the browser (double-click it in
your file manager, or run `xdg-open output/data_quality.html`).

**See:** an HTML page with tables/charts for the columns.

**If stuck:** skip to Step 3 — this is an extension, not the core story.

### Step 3 — The database and the five queries · 4:00–6:00

**Say:**
> "Everything lands in a SQLite database. These are the five standard
> reports the brief asks for, already computed:"

**Do:** open `output/sql/` in your editor and show `Q1.csv` … `Q5.csv`
one after another. Optionally, in the terminal:

```bash
sqlite3 output/project.sqlite "select RuleID, count(*) from flags group by RuleID;"
```

**See:** `R1|6`, `R2|12`, `R3|7`, `R4|6`, `R5|7`.

**Say:**
> "Thirty-eight flags, grouped into thirty-one cases. Twelve are High
> severity, nineteen Medium. Now the part a human actually touches."

### Step 4 — The review app: browse and review · 6:00–9:00

**Say:**
> "This is the published Power Apps application. Reviewers see every case
> sorted by risk. They can filter by severity and status, or search by
> case number or participant."

**Do:** in the app tab, click in the search box, type `CL-7013`, press Enter.

**See:** the list narrows to that case (a Medium case: shared meal,
Bálint Takács, Prague).

**Do:** click the case to open the review screen.

**Say:**
> "Everything the Python pipeline found is on this screen: amount in
> forints, why it was flagged, receipt status. The reviewer confirms which
> reason codes are real, writes a note — notes are mandatory — and saves."

**Do:** leave the existing decision and note as they are, click
**Save review**.

**See:** a "Review saved" notification.

**If stuck:** if the search finds nothing, clear it and scroll the list —
CL-7013 is in the Medium group. If buttons look different, the labels are:
Start review · Save review · Resolve · Back · Refresh approval ·
**Request approval**.

### Step 5 — Resolve a Medium case (flow F3) · 9:00–10:30

**Say:**
> "Resolving notifies people outside the app. Watch — this triggers our
> third flow."

**Do:** still on CL-7013 in the app, click **Resolve**.

**See:** status becomes Resolved; in the Power Automate tab the flow
**P06 F3 Resolved Case Notification** gets a fresh *Succeeded* run
(refresh the run history), and an email arrives in Outlook
(**1–2 minutes** — switch to Outlook and refresh; don't wait silently,
go to Step 6 and check again after).

**If stuck:** if Resolve refuses, it tells you why (notes missing, or
status not InReview). Press **Start review** first, then Save review,
then Resolve. If no email appears, show the Succeeded F3 run in Power
Automate Flow history — that is the evidence.

### Step 6 — Approval for a High case (flow F2) · 10:30–14:00

**Say:**
> "High-risk cases get a second human check. This button calls a Power
> Automate flow from inside the app."

**Do:** back in the app, search your prepared High case (**CL-7025** —
see prep step 0.5), open it, click **Request approval**.

**See:** after a few seconds the screen shows `Approval: Pending`, and
in the SharePoint list tab (refresh it) the same case has
`ApprovalStatus = Pending` with a date.

**Do:** switch to the **Power Automate → Approvals → Received** tab,
open **P06 case approval request**, choose **Approve**, type a comment
like `Demo approval`, click **Confirm**.

**See:** back in the app press **Refresh approval** → `Approval: Approved`.
In the list, the approval comment and date are filled in.

**Say:**
> "The flow waited for a human, then wrote the decision, the comment, and
> the timestamp back to the exact case. Notice the guard: if I pressed
> this button again on a case that is already Pending or Approved, the
> flow refuses — that prevents double approvals."

**If stuck:** if no approval request appears in Received after a minute,
check the F2 flow's run history (**P06_F2_Request_Approval**): a *Failed*
run usually means you picked a case that already had an approval status —
pick the next candidate from step 0.5. The approval also arrives as an
email in Outlook if you prefer to approve from there.

### Step 7 — Recording the run in Excel (flow F1) · 14:00–17:00

**Say:**
> "Every pipeline run is recorded in Excel, so there is an audit trail.
> This is the file-drop version — the university account has no premium
> licence for the direct HTTP trigger, which the instructor approved as a
> fallback."

**Do:** OneDrive tab → open **P06 → receipts** folder.

**See:** `receipt_<id>.json` (the id from prep 0.4). Open it — it contains
just the word `recorded`.

**Do:** open **P06 → project_runs.xlsx**, show the last row: run id,
`P06`, `team`, timestamp, 66 / 60 / 6 / 31 / 12.

**Say:**
> "One row per run. Now the duplicate protection: I upload the *same*
> report a second time — different filename, same run id inside."

**Do:** upload `/tmp/demo_report_copy.txt` (rename it to
`report_<id>_copy.txt` first if you like) into **P06 → outbox**.
Wait — the trigger polls, this takes **2–5 minutes**. Talk through
Step 8 while waiting, then come back.

**See:** the receipt file now contains `duplicate`, and the Excel table
has **not** gained a row. (The Python client would also validate this
receipt with `--check-receipt`; optionally show
`output/flow_receipt.json` from prep.)

**If stuck:** if no receipt appears after 5 minutes, show the F1 flow
history (**When a file is created (properties only) -> Compose**):
the latest run should be Succeeded. Common cause: the file was uploaded
to the wrong folder — it must be `P06/outbox`, and must be the `.txt`
file, not a `.json` (OneDrive mangles `.json` uploads so the flow cannot
parse them — that is in the known-limitations list, say so proudly).

### Step 8 — Feedback loop: precision and tuning · 17:00–19:00

**Say:**
> "Finally, the human decisions improve the rules. We exported all
> thirty-one reviews from the list and measured each rule."

**Do:** in the terminal:

```bash
.venv/bin/python main.py --scope team --import-reviews output/reviews_export.csv
cat output/rule_precision.csv
```

**See:** R1 1.00, R2 1.00, **R3 0.43**, R4 1.00, R5 1.00.

**Say:**
> "Four rules are perfect. The late-submission rule is not: only three of
> its seven flags were real problems, because the business actually
> tolerates up to forty-five days. So we retuned it:"

```bash
.venv/bin/python main.py --scope team --tuned-late-days 45
cat output/tuning_before_after.csv
```

**See:** R3 precision **0.43 → 1.00**, cases 31 → 30.

**Say:**
> "Same data, same reviewers — just a threshold that matches the real
> business rule."

### Step 9 — Close · 19:00–20:00

**Say:**
> "To summarise: Python finds the problems, SharePoint organises them, the
> app lets people judge them, flows record, approve, and notify — and the
> reviewers' decisions measurably improved the rules. Everything —
> 99 automated tests, the app package, and all three flow packages — is
> in the GitHub repository, with CI green."

Show, in order: the **GitHub repo** page (green CI badge), the
**exports/** folder, then take questions.

---

## Troubleshooting cheat sheet

| Symptom | Cause | Fix |
|---|---|---|
| App tab shows sign-in or blank | Session expired | Sign in with `bcodjia@mailbox.unideb.hu`; if the app asks "Allow … to access your data?", click **Allow** |
| Approval request never appears | Case already Pending/Approved (guard), or wrong case | Pick another High case from prep 0.5; check F2 run history |
| "Request approval" does nothing visible | Flow still running | Wait 10 s, then **Refresh approval** |
| Resolve refuses | Notes blank, or High case not Approved | Add a note → Save review; High cases must be Approved first (only demo Medium resolves directly) |
| No F3 email yet | Mail + trigger take 1–2 min | Show the Succeeded run in the F3 flow history instead |
| F1 receipt never arrives | Wrong folder, `.json` instead of `.txt`, or trigger polling | Re-upload `report_<id>.txt` into **P06/outbox**; wait up to 5 min; check F1 run history |
| Excel file won't open / is locked | Someone (you) still has it open | Close all Excel windows for `project_runs.xlsx` |
| Pipeline hangs on Gemini | Free-tier rate limit | It retries; results are cached — alternatively skip the live run and show the existing `output/` files (prep 0.3) |
| Terminal command not found | Wrong folder | `cd` to the project folder from prep 0.2; the venv is `.venv/` inside it |

## Likely questions, short answers

- **Why AI at all?** The claim *notes* are free text ("includes a minibar
  charge"). Structured fields alone cannot tell a missing receipt from a
  copy. Gemini extracts three fields with a strict schema; it scored 100%
  on the development set, answers are validated and cached, and failures
  are retried — the human reviewer still makes the final call.
- **Why not just reject bad claims automatically?** Because rules flag
  *possible* problems. A claim over a cap may have a legitimate reason.
  The system prepares evidence; people decide.
- **Why SharePoint list + Power Apps?** They are available on the
  university's standard licences — no premium features anywhere in this
  project. The F1 HTTP trigger would be premium, hence the file-drop.
- **Is personal data sent to Gemini?** No — the dataset is synthetic
  course data, and that limitation is documented in the README.
- **What if the late rule is tuned wrong?** Precision is measured from
  real reviewer decisions, and the before/after table is part of the
  submission (`output/tuning_before_after.csv`), so the change is auditable.
- **How do you know the flows work?** Each flow was run live during
  development: F1 recorded + duplicate, F2 pending → approved → written
  back, F3 notification on resolve. Run histories are the evidence.
