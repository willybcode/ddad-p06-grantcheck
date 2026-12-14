# Power Automate build guide — F1, F2, F3

The environment has **no Power Automate Premium**, so F1 uses a standard
OneDrive **file-created** trigger instead of the premium HTTP trigger. The
Python/receipt contract is unchanged.

## 0. One-time OneDrive setup

1. Upload `templates/project_runs_template.xlsx` to OneDrive as
   **`P06/project_runs.xlsx`** (the table `tblProjectRuns` already exists).
2. The folders **`P06/outbox`** and **`P06/receipts`** already exist.
3. In Power Automate, create/keep a OneDrive for Business connection for
   `bcodjia@mailbox.unideb.hu`.

## 1. F1 — run report (13 points)

Create an **automated cloud flow** named **`P06 F1 Run Report`**.

### Trigger

- **OneDrive for Business → When a file is created (properties only)**
- Folder: **`/P06/outbox`**
- Optional trigger condition:
  `@startsWith(triggerOutputs()?['body/Name'], 'report_')`

### Actions

1. **OneDrive → Get file content**
   - File: `File identifier` from the trigger.

2. **Data Operation → Parse JSON**
   - Content: `File content` from step 1.
   - Schema:

```json
{
  "type": "object",
  "properties": {
    "run_id": {"type": "string"},
    "project_id": {"type": "string"},
    "scope": {"type": "string"},
    "generated_at": {"type": "string"},
    "record_count": {"type": "integer"},
    "accepted_count": {"type": "integer"},
    "rejected_count": {"type": "integer"},
    "case_count": {"type": "integer"},
    "high_case_count": {"type": "integer"}
  },
  "required": ["run_id", "project_id", "scope", "generated_at", "record_count",
               "accepted_count", "rejected_count", "case_count", "high_case_count"]
}
```

3. **Excel Online (Business) → List rows present in a table**
   - File: `P06/project_runs.xlsx`
   - Table: `tblProjectRuns`
   - Filter Query: *leave empty in the implemented flow* — the duplicate test is
     done in the Condition below over all rows (equivalent, and it avoids the
     OData string-quoting pitfalls). If you prefer server-side filtering, set
     `RunID eq '@{body('Parse_JSON')?['run_id']}'` and compare the row count to 0.

4. **Condition** — the left side must be a real **fx** expression (in the new
   designer: field → fx → paste → Add), not plain text:

   ```
   if(contains(string(body('List_rows_present_in_a_table')?['value']), body('Parse_JSON')?['run_id']), 'yes', 'no')
   ```

   `is equal to` `yes` (right side: plain `yes`, committed with Tab/blur).

   **If yes (duplicate):**
   - **SharePoint → Create file** (or OneDrive → Create file)
     - Site Address: `https://unidebhu-my.sharepoint.com/personal/bcodjia_mailbox_unideb_hu`
     - Folder Path: `/Documents/P06/receipts`
     - File name: `receipt_@{body('Parse_JSON')?['run_id']}.json`
     - Content: `duplicate`

   The run_id is carried by the file name. Python accepts either this short
   text receipt or a JSON receipt (`{"run_id": ..., "status": ...}`).

   **If no (new run):**
   - **Excel Online (Business) → Add a row into a table**
     - File: `P06/project_runs.xlsx`, table `tblProjectRuns`
     - `RunID`: `@{body('Parse_JSON')?['run_id']}`
     - `ProjectID`: `@{body('Parse_JSON')?['project_id']}`
     - `Scope`: `@{body('Parse_JSON')?['scope']}`
     - `ReceivedAt`: `@{convertFromUtc(utcNow(), 'Central Europe Standard Time', 'yyyy-MM-dd HH:mm:ss')}`
     - `RecordCount`: `@{body('Parse_JSON')?['record_count']}`
     - `AcceptedCount`: `@{body('Parse_JSON')?['accepted_count']}`
     - `RejectedCount`: `@{body('Parse_JSON')?['rejected_count']}`
     - `CaseCount`: `@{body('Parse_JSON')?['case_count']}`
     - `HighCaseCount`: `@{body('Parse_JSON')?['high_case_count']}`
     - `Alert`: `@{if(greater(body('Parse_JSON')?['high_case_count'], 0), 'Yes', 'No')}`
   - **SharePoint → Create file** (receipt)
     - Site Address: `https://unidebhu-my.sharepoint.com/personal/bcodjia_mailbox_unideb_hu`
     - Folder Path: `/Documents/P06/receipts`
     - File name: `receipt_@{body('Parse_JSON')?['run_id']}.json`
     - Content: `recorded`

   - **Condition** — `if(greater(body('Parse_JSON')?['high_case_count'], 0), 'yes', 'no')` is equal to `yes`
     - **Office 365 Outlook → Send an email (V2)** to your own university
       address: subject `P06 run report alert`, body with the run id and counts.

### Error path (team requirement)

Wrap the main actions in a **Scope** named `Try`:

- Add a second **Scope** after it, rename it `Catch`.
- On `Catch`, configure **Configure run after** → `has failed`, `is skipped`,
  `has timed out`.
- In `Catch`:
  - **Create file** `receipt_@{body('Parse_JSON')?['run_id']}.json` with the
    content `error` if the run id is available; otherwise use a timestamped
    name.
  - **Send an email** to yourself.
  - **Terminate** with status `Failed`.

### Option A — automatic local OneDrive folder (preferred)

This is the instructor’s suggested approach and the best extra-credit variant.

1. Let the OneDrive client sync `P06/outbox` and `P06/receipts` to local folders.
2. Run:

```bash
.venv/bin/python main.py --scope team --send-report \
  --outbox /path/to/OneDrive/P06/outbox \
  --receipts /path/to/OneDrive/P06/receipts
```

3. Python writes `report_<run_id>.txt` directly into the synced outbox.
4. OneDrive uploads it; the flow writes the Excel row and
   `receipt_<run_id>.json`; OneDrive downloads the receipt.
5. Python polls the local receipts folder, validates the receipt, and saves
   `output/flow_receipt.json`.

This is fully automated when sync is running. The code path is implemented in
`src/flow_client.py` and tested. The current Linux demo machine has no official
OneDrive sync client, so the manual bridge below is the fallback.

### Option B — manual bridge (current Linux fallback)

```bash
.venv/bin/python main.py --scope team --send-report
```

This writes `output/report_<run_id>.txt` and `output/flow_request.json`.

1. Upload `report_<run_id>.txt` to OneDrive **`P06/outbox`**.
2. Wait for the flow run to finish.
3. Download `P06/receipts/receipt_<run_id>.json` to
   `output/flow_receipt.json`.
4. Run:

```bash
.venv/bin/python main.py --scope team --check-receipt output/flow_receipt.json
```

A successful run prints `Receipt accepted: status=recorded, alert=True/False`.

If `FLOW_URL` is later available (premium HTTP trigger), the same Python
command sends the report to the HTTP flow and validates the response directly.

## 2. F2 — approval flow (team and solo)

Create a flow named **`P06 F2 Request Approval`** with the **Power Apps (V2)**
trigger.

### Trigger input

- Text input **`itemId`** (the SharePoint list item ID).

### Steps

1. **SharePoint → Get item**
   - Site: the personal site URL.
   - List: `P06 Review Queue`.
   - Id: `itemId`.

2. **Condition** — not accepted if
   `Status Value = Resolved` **or** `ApprovalStatus = Pending` **or**
   `ApprovalStatus = Approved`:
   - **Respond to a PowerApp or flow**
     - `accepted` = `false`
     - `message` = `"Case is already resolved or approval is pending/approved."`

3. **Condition** — `Severity Value = Medium`:
   - **SharePoint → Update item**
     - `ApprovalStatus` = `NotRequired`
     - `ApprovalDate` = `utcNow()`
   - **Respond** with `accepted = true`, `message = "No approval required."`,
     `approvalStatus = "NotRequired"`.

4. **High case**:
   - **SharePoint → Update item**: `ApprovalStatus = Pending`.
   - **Approvals → Create an approval**
     - Type: `Approve/Reject - First to respond`
     - Title: `P06 case @{items('Apply_to_each')?['Title']}`
     - Assigned to: your own university address
     - Details: CaseID, Severity, RiskScore, RecommendedAction, ReasonCodes.
   - **Respond to a PowerApp or flow** immediately:
     - `accepted = true`
     - `message = "Approval requested."`
     - `approvalStatus = "Pending"`
   - **Approvals → Wait for an approval** using the approval ID (or use a
     parallel branch with **Start and wait for an approval**; the important
     rule is that **Respond runs before the wait**).
   - **Condition** on the approval outcome:
     - Approved → **Update item**: `ApprovalStatus = Approved`,
       `ApprovalComment = <response comments>`, `ApprovalDate = utcNow()`.
     - Rejected → **Update item**: `ApprovalStatus = Rejected`,
       `ApprovalComment = <response comments>`, `ApprovalDate = utcNow()`.

The app’s Request approval button calls this flow with the list item ID and
shows the returned `message`.

Export the flow package as `p06_f2_request_approval.zip`.

## 3. F3 — own flow (team only, 3 points)

Suggested and easiest to evidence: **monthly PDF summary of participants over
budget**.

### Trigger

- **Recurrence** — monthly, day 1, 08:00 Budapest time.

### Steps

1. **Excel Online (Business) → List rows present in a table** from
   `P06/Q3_over_budget.xlsx` (upload `output/sql/Q3.csv` as an Excel table) or
   read the SharePoint list and group by participant.
2. **Word Online (Business) → Populate a Microsoft Word template**
   - Template: `P06/monthly_summary_template.docx` with content controls for
     month, participant, total, budget.
3. **OneDrive → Convert file to PDF** (or the Word “Convert to PDF” action).
4. **OneDrive → Create file** in `P06/reports/` with a monthly name.
5. **Office 365 Outlook → Send an email** to your own university address with
   the PDF attached.

The **new feature not covered in class** is the Word template / PDF conversion
(or use **trigger condition**, **parallel branches**, or a **child flow** if the
Word connector is unavailable). Take a screenshot of a successful run and add
it to `powerplatform/`.

Export the flow package as `p06_f3_monthly_summary.zip`.

## 4. Submission checklist

- [ ] `P06 F1 Run Report` saved and a successful run screenshot.
- [ ] F1 duplicate run tested: same `run_id` → receipt `duplicate`, no new row.
- [ ] F1 error path tested (temporarily break the Excel table or use a bad JSON).
- [ ] `P06 F2 Request Approval` saved; Medium and High cases tested.
- [ ] F3 saved; successful run screenshot.
- [ ] Flow packages exported as `.zip`.
- [ ] App `P06 Review App` saved and published.
- [ ] `P06 Review Queue` list remains in the environment.
