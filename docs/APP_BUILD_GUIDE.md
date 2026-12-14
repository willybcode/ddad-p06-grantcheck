# P06 Review App — build guide

The blank tablet app **`P06 Review App`** already exists and is connected to the
SharePoint list **`P06 Review Queue`** (31 rows, review columns included).
This guide adds the three required screens and their logic.

> Power Fx separators: the examples use commas. If your Studio language uses a
> decimal comma, replace `,` with `;` and `;` chains with `;;`. Field names are
> **case-sensitive**; if `Title` is not accepted, use `CaseID` (and vice versa),
> and if a Choice column is exposed as plain text, drop `.Value`.

## 1. Browse screen (`BrowseScreen`)

Rename `Screen1` to `BrowseScreen` (Tree view → right-click → Rename), or keep
`Screen1` and use it as the browse screen.

Add these controls on the screen, not inside the gallery:

| Control | Type | Properties |
|---|---|---|
| `lblTitle` | Label | `Text = "P06 GrantCheck — Review Queue"` |
| `txtSearch` | Text input | `Default = ""`; Hint/Placeholder = `"Search CaseID or participant..."` |
| `ddSeverity` | Dropdown | `Items = ["All", "High", "Medium"]`; `Default = "All"` |
| `ddStatus` | Dropdown | `Items = ["All", "New", "InReview", "Resolved"]`; `Default = "All"` |
| `galCases` | Vertical gallery | see `Items` below |
| `btnDashboard` | Button | `Text = "Dashboard"`; `OnSelect = Navigate(DashboardScreen, ScreenTransition.Fade)` |

`galCases.Items`:

```powerfx
SortByColumns(
    Filter(
        'P06 Review Queue',
        (ddSeverity.Selected.Value = "All" || Severity.Value = ddSeverity.Selected.Value) &&
        (ddStatus.Selected.Value = "All" || Status.Value = ddStatus.Selected.Value) &&
        (
            IsBlank(txtSearch.Text) ||
            StartsWith(Title, txtSearch.Text) ||
            StartsWith(ParticipantAlias, txtSearch.Text)
        )
    ),
    "RiskScore",
    Descending
)
```

Inside the gallery template, add three labels:

| Label | `Text` |
|---|---|
| `lblCaseID` | `ThisItem.Title` |
| `lblSub` | `ThisItem.ParticipantAlias & " • " & ThisItem.CategoryName` |
| `lblMeta` | `ThisItem.Severity.Value & " • Risk " & Text(ThisItem.RiskScore, "0.0") & " • " & ThisItem.Status.Value & " • " & ThisItem.ReasonCodes` |

Set `galCases.OnSelect`:

```powerfx
Set(varCase, galCases.Selected);
Navigate(ReviewScreen, ScreenTransition.Fade)
```

If clicking the labels does not select the row, set each label’s `OnSelect` to
`Select(Parent)`.

## 2. Review screen (`ReviewScreen`)

Add a new blank screen and rename it `ReviewScreen`. If `varCase` is blank when
the screen opens, go back to the browse screen and select a case.

Add labels bound to `varCase`:

| Label | `Text` |
|---|---|
| `lblReviewCaseID` | `varCase.Title` |
| `lblReviewParticipant` | `varCase.ParticipantAlias` |
| `lblReviewCategory` | `varCase.CategoryName` |
| `lblReviewAmount` | `Text(varCase.Amount) & " " & varCase.Currency` |
| `lblReviewAmountHUF` | `Text(varCase.AmountHUF) & " HUF"` |
| `lblReviewReceipt` | `varCase.receipt_status` |
| `lblReviewSeverity` | `varCase.Severity.Value` |
| `lblReviewRisk` | `Text(varCase.RiskScore, "0.0")` |
| `lblReviewCodes` | `varCase.ReasonCodes` |
| `lblReviewStatus` | `varCase.Status.Value` |
| `lblApproval` | `"Approval: " & varCase.ApprovalStatus` |
| `lblApprovalComment` | `varCase.ApprovalComment` |

Add the review controls:

| Control | Type | Properties |
|---|---|---|
| `ddDecision` | Dropdown | `Items = ["Confirmed", "FalsePositive", "NeedsMoreInfo"]`; `Default = If(IsBlank(varCase.ReviewDecision.Value), "Confirmed", varCase.ReviewDecision.Value)` |
| `txtNotes` | Text input (multiline) | `Default = varCase.ReviewerNotes` |
| `cmbCodes` | Combo box (multi-select) | `Items = Split(varCase.ReasonCodes, ";")`; `SelectMultiple = true`; `DefaultSelectedItems = Filter(Split(varCase.ConfirmedCodes, ";"), !IsBlank(Value))` |

### Buttons

`btnStartReview.OnSelect`:

```powerfx
Patch(
    'P06 Review Queue',
    LookUp('P06 Review Queue', Title = varCase.Title),
    {Status: {Value: "InReview"}}
);
Set(varCase, LookUp('P06 Review Queue', Title = varCase.Title));
Notify("Status set to InReview.", NotificationType.Success)
```

`btnSave.OnSelect`:

```powerfx
If(
    IsBlank(txtNotes.Text),
    Notify("Reviewer notes are required.", NotificationType.Error),
    If(
        ddDecision.Selected.Value = "Confirmed" && CountRows(cmbCodes.SelectedItems) = 0,
        Notify("Confirmed needs at least one confirmed code.", NotificationType.Error),
        If(
            ddDecision.Selected.Value = "FalsePositive" && CountRows(cmbCodes.SelectedItems) > 0,
            Notify("FalsePositive must not have confirmed codes.", NotificationType.Error),
            Patch(
                'P06 Review Queue',
                LookUp('P06 Review Queue', Title = varCase.Title),
                {
                    ReviewDecision: {Value: ddDecision.Selected.Value},
                    ReviewerNotes: txtNotes.Text,
                    ConfirmedCodes: Concat(cmbCodes.SelectedItems, Value, ";")
                }
            );
            Set(varCase, LookUp('P06 Review Queue', Title = varCase.Title));
            Notify("Review saved.", NotificationType.Success)
        )
    )
)
```

`btnResolve.OnSelect`:

```powerfx
If(
    varCase.Status.Value <> "InReview",
    Notify("Start the review first.", NotificationType.Error),
    If(
        ddDecision.Selected.Value = "NeedsMoreInfo" || IsBlank(txtNotes.Text),
        Notify("A decision other than NeedsMoreInfo and notes are required.", NotificationType.Error),
        If(
            varCase.Severity.Value = "High" && varCase.ApprovalStatus <> "Approved",
            Notify("A High case needs approval before it can be resolved.", NotificationType.Error),
            Patch(
                'P06 Review Queue',
                LookUp('P06 Review Queue', Title = varCase.Title),
                {Status: {Value: "Resolved"}, ResolvedDate: Today()}
            );
            Set(varCase, LookUp('P06 Review Queue', Title = varCase.Title));
            Notify("Case resolved.", NotificationType.Success)
        )
    )
)
```

`btnRefresh.OnSelect`:

```powerfx
Refresh('P06 Review Queue');
Set(varCase, LookUp('P06 Review Queue', Title = varCase.Title));
Notify("Approval state refreshed.", NotificationType.Success)
```

`btnBack.OnSelect`:

```powerfx
Navigate(BrowseScreen, ScreenTransition.Fade)
```

Add a **Request approval** button (`btnRequestApproval`, text `"Request approval"`,
X=380, Y=550, Width=160, Height=40) after F2 exists:

```powerfx
Set(
    varApproval,
    'PowerAppV2->Getitem,Condition'.Run(varCase.ID)
);
Refresh('P06 Review Queue');
Set(varCase, LookUp('P06 Review Queue', Title = varCase.Title));
Notify(varApproval.message, NotificationType.Success)
```

Notes:

- Power Fx strips spaces from flow names, so the flow displayed as
  `PowerAppV2 -> Get item,Condition` is referenced as
  `'PowerAppV2->Getitem,Condition'`. Verify the exact identifier in the
  **Power Automate** pane: the row under *In your app* shows both the display
  name and the formula name.
- The flow has since been renamed to **`P06_F2_Request_Approval`**. Renaming a
  flow in Power Automate updates its display name but **not** the identifier the
  app was built against: the formula above keeps working and the app must keep
  using `'PowerAppV2->Getitem,Condition'` unless the flow is removed from the
  app and re-added.
- The response fields of F2 are `accepted`, `message`, `approvalStatus`.
- Add the flow via the left rail **More → Power Automate → Add flow**; flows do
  not appear in the *Add data* connector dialog.

## 3. Dashboard screen (`DashboardScreen`)

Add a new blank screen and rename it `DashboardScreen`. Add five labels:

| Label | `Text` |
|---|---|
| `lblDashTotal` | `"Total cases: " & CountRows('P06 Review Queue')` |
| `lblDashHigh` | `"High: " & CountRows(Filter('P06 Review Queue', Severity.Value = "High"))` |
| `lblDashNew` | `"New: " & CountRows(Filter('P06 Review Queue', Status.Value = "New"))` |
| `lblDashInReview` | `"In review: " & CountRows(Filter('P06 Review Queue', Status.Value = "InReview"))` |
| `lblDashResolved` | `"Resolved: " & CountRows(Filter('P06 Review Queue', Status.Value = "Resolved"))` |

Add `btnDashBack` with `OnSelect = Navigate(BrowseScreen, ScreenTransition.Fade)`.
Three or more numbers satisfy the dashboard requirement.

## 4. Test checklist

1. The gallery shows 31 cases, sorted by `RiskScore` descending.
2. `ddSeverity = High` and `ddStatus = New` narrow the gallery.
3. Searching `DQ` / a CaseID / a participant alias filters the gallery.
4. Selecting a row opens `ReviewScreen` with that case.
5. Saving with empty notes shows an error.
6. `Confirmed` with no confirmed code shows an error.
7. `FalsePositive` with a confirmed code shows an error.
8. Start review → status `InReview`.
9. Resolve a Medium case with notes → status `Resolved`, `ResolvedDate` set.
10. Resolve a High case without `ApprovalStatus = Approved` → error; after approval → success.
11. The dashboard counts match the list.

## 5. Save and export

- **Save** (Ctrl+S), then **Publish**.
- Export the app: **File → Save as → Export package** or the format requested
  by the instructor; submit as `p06_review_app.msapp`.
- Keep the app in the environment until grading.

## 6. Common field-name fixes

| Symptom | Fix |
|---|---|
| `Title` not recognized | Use `CaseID` (the display name of the renamed Title field) |
| `Severity.Value` errors | If the connector exposes it as text, use `Severity` |
| `Patch` rejects a Choice value | Try `{Status: "InReview"}` instead of `{Status: {Value: "InReview"}}` |
| `cmbCodes.SelectedItems` empty | Confirm `Items = Split(varCase.ReasonCodes, ";")` and `SelectMultiple = true` |
| Gallery empty | Check that `Items` uses the data source name `'P06 Review Queue'`, not the test list |
