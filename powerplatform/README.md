# Power Platform artifacts

## SharePoint list

- Name: **`P06 Review Queue`**
- Site: `https://unidebhu-my.sharepoint.com/personal/bcodjia_mailbox_unideb_hu`
- URL:
  `https://unidebhu-my.sharepoint.com/personal/bcodjia_mailbox_unideb_hu/Lists/P06%20Review%20Queue/AllItems.aspx`
- 31 review cases.
- `CaseID` is the Title column; `Severity`, `Status` and `ReviewDecision` are
  Choice columns. The context, review and approval columns are present.

## Canvas app

- Name: **`P06 Review App`**
- App ID: `894dbb56-16d9-416f-8f4f-bf46d2b72996`
- Environment: `Debreceni Egyetem (default)`
- Status: saved and **published**.
- Screens: browse, review, dashboard.
- Data source: `P06 Review Queue` (the old test source `P06 Connector Test` can
  be ignored/removed in the Data pane).

Export it from the maker portal:

1. `https://make.powerapps.com` → Apps → `P06 Review App` → **Details**.
2. **Export package** (or the `.msapp` option required by the instructor).
3. Save as `<student_id>_review_app.msapp` in this folder.

## F1 OneDrive bridge

- Flow to build: **`P06 F1 Run Report`** (see `docs/FLOW_BUILD_GUIDE.md`).
- Trigger: OneDrive `When a file is created (properties only)` on `/P06/outbox`.
- Excel: upload `templates/project_runs_template.xlsx` as
  `P06/project_runs.xlsx` (table `tblProjectRuns`).
- Receipts: `/P06/receipts/receipt_<run_id>.json`.
- **Automatic folder-sync mode** (preferred; the instructor’s suggestion):

```bash
.venv/bin/python main.py --scope team --send-report \
  --outbox /path/to/OneDrive/P06/outbox \
  --receipts /path/to/OneDrive/P06/receipts
```

  Python writes into the locally synced outbox; OneDrive uploads; the flow
  writes the receipt; OneDrive downloads it; Python polls and validates it.
- **Manual bridge** (current Linux fallback): run
  `.venv/bin/python main.py --scope team --send-report`, upload
  `output/report_<run_id>.json` to `P06/outbox`, download the receipt to
  `output/flow_receipt.json`, then run
  `.venv/bin/python main.py --scope team --check-receipt output/flow_receipt.json`.

The instructor confirmed that the OneDrive solution is different from the
shared Lists API workaround and can qualify for additional credit if it is
implemented and demonstrated. A fully automated folder-sync run is preferred;
the manual bridge is acceptable if clearly documented.

The existing flow `When a file is created (properties only) -> Compose`
(flow id `4a2ffac9-4153-4b6d-be72-1f1aff718891`) was only a trigger test; build
the final `P06 F1 Run Report` and export it as `p06_f1_run_report.zip`.

## F2 and F3

Build them using `docs/FLOW_BUILD_GUIDE.md`:

- `P06 F2 Request Approval` → `p06_f2_request_approval.zip`
- `P06 F3 Monthly Summary` → `p06_f3_monthly_summary.zip`

Take a screenshot of a successful run for each flow and put it in this folder.
The instructor may inspect the flows in the environment; do not delete them
until grading is complete.
