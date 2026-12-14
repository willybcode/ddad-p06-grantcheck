# P06 review pack — 31 cases

Proposed decisions for the human review round. **These are recommendations**; the reviewer must confirm or change each one in the app/list.

Rules: R1 cap (arithmetic) · R2 receipt (missing or private items) · R3 late (>30d, business tolerance 45d) · R4 participant over budget · R5 shared meal/transport.

| Case | Severity | Codes | Days | Decision | Confirmed | Note |
|---|---|---|---|---|---|---|
| CL-7001 | High | OVER_CATEGORY_CAP | 16 | **Confirmed** | OVER_CATEGORY_CAP | 202,236 HUF is 22,236 HUF above the 180,000 HUF cap for this category. |
| CL-7010 | High | OVER_CATEGORY_CAP | 24 | **Confirmed** | OVER_CATEGORY_CAP | 205,292 HUF is 65,292 HUF above the 140,000 HUF cap for this category. |
| CL-7020 | High | BUDGET_EXCEEDED | 6 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7024 | High | OVER_CATEGORY_CAP;RECEIPT_PROBLEM | 23 | **Confirmed** | OVER_CATEGORY_CAP;RECEIPT_PROBLEM | 27,922 HUF is 2,922 HUF above the 25,000 HUF cap for this category. No receipt was provided. |
| CL-7025 | High | BUDGET_EXCEEDED | 4 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7032 | High | BUDGET_EXCEEDED | 8 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7035 | High | OVER_CATEGORY_CAP;SHARED_MEAL_OR_TRANSPORT | 19 | **Confirmed** | OVER_CATEGORY_CAP;SHARED_MEAL_OR_TRANSPORT | 35,910 HUF is 10,910 HUF above the 25,000 HUF cap for this category. Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7037 | High | OVER_CATEGORY_CAP;LATE_SUBMISSION | 31 | **Confirmed** | OVER_CATEGORY_CAP | 178,770 HUF is 38,770 HUF above the 140,000 HUF cap for this category. Submitted 31 days after the expense, within the 45-day tolerance (business rule). |
| CL-7039 | High | BUDGET_EXCEEDED | 19 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7045 | High | BUDGET_EXCEEDED | 18 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7052 | High | OVER_CATEGORY_CAP | 19 | **Confirmed** | OVER_CATEGORY_CAP | 204,295 HUF is 64,295 HUF above the 140,000 HUF cap for this category. |
| CL-7053 | High | BUDGET_EXCEEDED | 22 | **Confirmed** | BUDGET_EXCEEDED | Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget. |
| CL-7003 | Medium | LATE_SUBMISSION | 59 | **Confirmed** | LATE_SUBMISSION | Submitted 59 days after the expense; beyond the 45-day tolerance. |
| CL-7005 | Medium | RECEIPT_PROBLEM | 21 | **Confirmed** | RECEIPT_PROBLEM | Claim includes non-reimbursable private items (personal items on the receipt). |
| CL-7012 | Medium | RECEIPT_PROBLEM | 14 | **Confirmed** | RECEIPT_PROBLEM | No receipt was provided. |
| CL-7013 | Medium | SHARED_MEAL_OR_TRANSPORT | 10 | **Confirmed** | SHARED_MEAL_OR_TRANSPORT | Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7015 | Medium | SHARED_MEAL_OR_TRANSPORT | 13 | **Confirmed** | SHARED_MEAL_OR_TRANSPORT | Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7016 | Medium | LATE_SUBMISSION | 58 | **Confirmed** | LATE_SUBMISSION | Submitted 58 days after the expense; beyond the 45-day tolerance. |
| CL-7017 | Medium | RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT | 17 | **Confirmed** | RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT | No receipt was provided. Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7022 | Medium | RECEIPT_PROBLEM;LATE_SUBMISSION | 45 | **Confirmed** | RECEIPT_PROBLEM | No receipt was provided. Submitted 45 days after the expense, within the 45-day tolerance (business rule). |
| CL-7023 | Medium | RECEIPT_PROBLEM | 10 | **Confirmed** | RECEIPT_PROBLEM | No receipt was provided. |
| CL-7026 | Medium | RECEIPT_PROBLEM | 4 | **Confirmed** | RECEIPT_PROBLEM | Claim includes non-reimbursable private items (personal items on the receipt). |
| CL-7029 | Medium | LATE_SUBMISSION | 58 | **Confirmed** | LATE_SUBMISSION | Submitted 58 days after the expense; beyond the 45-day tolerance. |
| CL-7031 | Medium | RECEIPT_PROBLEM | 21 | **Confirmed** | RECEIPT_PROBLEM | Claim includes non-reimbursable private items (personal items on the receipt). |
| CL-7038 | Medium | RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT | 3 | **Confirmed** | RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT | No receipt was provided. Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7040 | Medium | SHARED_MEAL_OR_TRANSPORT | 19 | **Confirmed** | SHARED_MEAL_OR_TRANSPORT | Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7048 | Medium | RECEIPT_PROBLEM;LATE_SUBMISSION | 40 | **Confirmed** | RECEIPT_PROBLEM | No receipt was provided. Submitted 40 days after the expense, within the 45-day tolerance (business rule). |
| CL-7056 | Medium | LATE_SUBMISSION | 34 | **FalsePositive** | — | Submitted 34 days after the expense, within the 45-day tolerance (business rule). |
| CL-7057 | Medium | SHARED_MEAL_OR_TRANSPORT | 20 | **Confirmed** | SHARED_MEAL_OR_TRANSPORT | Receipt covers meals/transport shared with other people, which is not reimbursable. |
| CL-7058 | Medium | RECEIPT_PROBLEM | 11 | **Confirmed** | RECEIPT_PROBLEM | No receipt was provided. |
| CL-7059 | Medium | RECEIPT_PROBLEM | 10 | **Confirmed** | RECEIPT_PROBLEM | Claim includes non-reimbursable private items (personal items on the receipt). |

## Facts per case

### CL-7001 — Nóra Balogh

- Category: Long-distance travel (flight, train, bus) · 523.56 CHF = 202,236 HUF (cap 180,000)
- Submitted 16 days after the expense · receipt: copy · private items: no · shared: yes
- Participant total: 294,882 / 900,000 HUF
- Claim note: Flight to Geneva for the partner-university visit. Receipt forwarded by email as a PDF copy. Split with another participant, I paid the full amount.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP — 202,236 HUF is 22,236 HUF above the 180,000 HUF cap for this category.

### CL-7010 — Bálint Takács

- Category: Accommodation · 529.02 CHF = 205,292 HUF (cap 140,000)
- Submitted 24 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 453,608 / 800,000 HUF
- Claim note: Student hostel in Zürich for 2 nights. Invoice issued to the university, original attached.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP — 205,292 HUF is 65,292 HUF above the 140,000 HUF cap for this category.

### CL-7020 — Máté Kiss

- Category: Long-distance travel (flight, train, bus) · 404.47 EUR = 146,248 HUF (cap 180,000)
- Submitted 6 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Return train ticket to Graz. Paper receipt handed in at the office.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7024 — Zsófia Varga

- Category: Meals · 331.65 PLN = 27,922 HUF (cap 25,000)
- Submitted 23 days after the expense · receipt: missing · private items: no · shared: no
- Participant total: 551,444 / 950,000 HUF
- Claim note: Dinner after the workshop day in Kraków. Receipt missing, sorry.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP;RECEIPT_PROBLEM — 27,922 HUF is 2,922 HUF above the 25,000 HUF cap for this category. No receipt was provided.

### CL-7025 — Máté Kiss

- Category: Conference or course fee · 150517.0 HUF = 150,517 HUF (cap 160,000)
- Submitted 4 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Registration fee for the summer school in Szeged. Paper receipt handed in at the office.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7032 — Máté Kiss

- Category: Accommodation · 127213.0 HUF = 127,213 HUF (cap 140,000)
- Submitted 8 days after the expense · receipt: copy · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Student hostel in Budapest for 2 nights. Scanned copy attached; original stayed with the hotel.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7035 — Kata Szabó

- Category: Meals · 101.82 EUR = 35,910 HUF (cap 25,000)
- Submitted 19 days after the expense · receipt: original · private items: no · shared: yes
- Participant total: 181,773 / 900,000 HUF
- Claim note: Lunch at the conference venue in Graz. Original invoice attached. Paid for three people.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP;SHARED_MEAL_OR_TRANSPORT — 35,910 HUF is 10,910 HUF above the 25,000 HUF cap for this category. Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7037 — Levente Horváth

- Category: Accommodation · 490.79 EUR = 178,770 HUF (cap 140,000)
- Submitted 31 days after the expense · receipt: copy · private items: no · shared: no
- Participant total: 444,073 / 600,000 HUF
- Claim note: Guesthouse near the campus in Ljubljana, 4 nights. Receipt forwarded by email as a PDF copy.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP — 178,770 HUF is 38,770 HUF above the 140,000 HUF cap for this category. Submitted 31 days after the expense, within the 45-day tolerance (business rule).

### CL-7039 — Máté Kiss

- Category: Accommodation · 319.83 EUR = 115,644 HUF (cap 140,000)
- Submitted 19 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Student hostel in Bratislava for 3 nights. Paper receipt handed in at the office.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7045 — Máté Kiss

- Category: Conference or course fee · 1649.35 PLN = 139,271 HUF (cap 160,000)
- Submitted 18 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Workshop participation fee in Wrocław. Original invoice attached.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7052 — Zsófia Varga

- Category: Accommodation · 13603.0 CZK = 204,295 HUF (cap 140,000)
- Submitted 19 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 551,444 / 950,000 HUF
- Claim note: Guesthouse near the campus in Brno, 4 nights. Invoice issued to the university, original attached.
- **Proposed:** Confirmed — OVER_CATEGORY_CAP — 204,295 HUF is 64,295 HUF above the 140,000 HUF cap for this category.

### CL-7053 — Máté Kiss

- Category: Accommodation · 342.36 EUR = 124,458 HUF (cap 140,000)
- Submitted 22 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 803,351 / 550,000 HUF
- Claim note: Guesthouse near the campus in Graz, 3 nights. Invoice issued to the university, original attached.
- **Proposed:** Confirmed — BUDGET_EXCEEDED — Participant total 803,351 HUF exceeds the 550,000 HUF mobility budget.

### CL-7003 — Bálint Takács

- Category: Local transport (taxi, metro, bus) · 620.0 CZK = 9,272 HUF (cap 15,000)
- Submitted 59 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 453,608 / 800,000 HUF
- Claim note: Taxi to the partner institute in Prague. Original invoice attached.
- **Proposed:** Confirmed — LATE_SUBMISSION — Submitted 59 days after the expense; beyond the 45-day tolerance.

### CL-7005 — Ádám Farkas

- Category: Accommodation · 5351.0 CZK = 78,159 HUF (cap 140,000)
- Submitted 21 days after the expense · receipt: original · private items: yes · shared: no
- Participant total: 368,203 / 550,000 HUF
- Claim note: Hotel in Prague, 5 nights. Original invoice attached. Includes a minibar charge.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — Claim includes non-reimbursable private items (personal items on the receipt).

### CL-7012 — Ádám Farkas

- Category: Accommodation · 217.41 EUR = 76,991 HUF (cap 140,000)
- Submitted 14 days after the expense · receipt: missing · private items: no · shared: no
- Participant total: 368,203 / 550,000 HUF
- Claim note: Student hostel in Bratislava for 3 nights. I could not get an invoice for this.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — No receipt was provided.

### CL-7013 — Bálint Takács

- Category: Meals · 980.0 CZK = 14,737 HUF (cap 25,000)
- Submitted 10 days after the expense · receipt: original · private items: no · shared: yes
- Participant total: 453,608 / 800,000 HUF
- Claim note: Meals during the field visit in Prague. Paper receipt handed in at the office. Shared with a colleague from the same project.
- **Proposed:** Confirmed — SHARED_MEAL_OR_TRANSPORT — Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7015 — Ádám Farkas

- Category: Meals · 19758.0 HUF = 19,758 HUF (cap 25,000)
- Submitted 13 days after the expense · receipt: original · private items: no · shared: yes
- Participant total: 368,203 / 550,000 HUF
- Claim note: Lunch at the conference venue in Budapest. Paper receipt handed in at the office. Shared with a colleague from the same project.
- **Proposed:** Confirmed — SHARED_MEAL_OR_TRANSPORT — Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7016 — Nóra Balogh

- Category: Accommodation · 5101.0 CZK = 76,401 HUF (cap 140,000)
- Submitted 58 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 294,882 / 900,000 HUF
- Claim note: Guesthouse near the campus in Prague, 2 nights. Invoice issued to the university, original attached.
- **Proposed:** Confirmed — LATE_SUBMISSION — Submitted 58 days after the expense; beyond the 45-day tolerance.

### CL-7017 — Réka Tóth

- Category: Meals · 35.22 CHF = 13,727 HUF (cap 25,000)
- Submitted 17 days after the expense · receipt: missing · private items: no · shared: yes
- Participant total: 342,976 / 850,000 HUF
- Claim note: Lunch at the conference venue in Zürich. Receipt missing, sorry. Paid for three people.
- **Proposed:** Confirmed — RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT — No receipt was provided. Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7022 — Zsófia Varga

- Category: Local transport (taxi, metro, bus) · 12.71 EUR = 4,455 HUF (cap 15,000)
- Submitted 45 days after the expense · receipt: missing · private items: no · shared: no
- Participant total: 551,444 / 950,000 HUF
- Claim note: Weekly metro pass in Vienna. Receipt missing, sorry.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — No receipt was provided. Submitted 45 days after the expense, within the 45-day tolerance (business rule).

### CL-7023 — Zsófia Varga

- Category: Accommodation · 165.62 GBP = 70,398 HUF (cap 140,000)
- Submitted 10 days after the expense · receipt: missing · private items: no · shared: no
- Participant total: 551,444 / 950,000 HUF
- Claim note: Hotel in London, 3 nights. Receipt missing, sorry.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — No receipt was provided.

### CL-7026 — Réka Tóth

- Category: Conference or course fee · 4151.0 CZK = 62,365 HUF (cap 160,000)
- Submitted 4 days after the expense · receipt: copy · private items: yes · shared: no
- Participant total: 342,976 / 850,000 HUF
- Claim note: Workshop participation fee in Brno. Receipt forwarded by email as a PDF copy. Includes a minibar charge.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — Claim includes non-reimbursable private items (personal items on the receipt).

### CL-7029 — Bálint Takács

- Category: Local transport (taxi, metro, bus) · 19.8 CHF = 7,668 HUF (cap 15,000)
- Submitted 58 days after the expense · receipt: original · private items: no · shared: no
- Participant total: 453,608 / 800,000 HUF
- Claim note: Weekly metro pass in Zürich. Paper receipt handed in at the office.
- **Proposed:** Confirmed — LATE_SUBMISSION — Submitted 58 days after the expense; beyond the 45-day tolerance.

### CL-7031 — Zsófia Varga

- Category: Long-distance travel (flight, train, bus) · 8245.0 CZK = 124,156 HUF (cap 180,000)
- Submitted 21 days after the expense · receipt: original · private items: yes · shared: no
- Participant total: 551,444 / 950,000 HUF
- Claim note: Flight to Brno for the partner-university visit. Invoice issued to the university, original attached. The amount includes a private extra night at the weekend.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — Claim includes non-reimbursable private items (personal items on the receipt).

### CL-7038 — Gergő Molnár

- Category: Local transport (taxi, metro, bus) · 2518.0 HUF = 2,518 HUF (cap 15,000)
- Submitted 3 days after the expense · receipt: missing · private items: no · shared: yes
- Participant total: 209,498 / 600,000 HUF
- Claim note: Weekly metro pass in Szeged. Receipt missing, sorry. Paid for three people.
- **Proposed:** Confirmed — RECEIPT_PROBLEM;SHARED_MEAL_OR_TRANSPORT — No receipt was provided. Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7040 — Ádám Farkas

- Category: Local transport (taxi, metro, bus) · 8.71 EUR = 3,108 HUF (cap 15,000)
- Submitted 19 days after the expense · receipt: copy · private items: no · shared: yes
- Participant total: 368,203 / 550,000 HUF
- Claim note: Weekly metro pass in Bratislava. Scanned copy attached; original stayed with the hotel. Shared with a colleague from the same project.
- **Proposed:** Confirmed — SHARED_MEAL_OR_TRANSPORT — Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7048 — Ádám Farkas

- Category: Long-distance travel (flight, train, bus) · 139.63 GBP = 58,509 HUF (cap 180,000)
- Submitted 40 days after the expense · receipt: missing · private items: no · shared: no
- Participant total: 368,203 / 550,000 HUF
- Claim note: Return train ticket to London. No receipt, the machine did not print one.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — No receipt was provided. Submitted 40 days after the expense, within the 45-day tolerance (business rule).

### CL-7056 — Lilla Papp

- Category: Conference or course fee · 74008.0 HUF = 74,008 HUF (cap 160,000)
- Submitted 34 days after the expense · receipt: original · private items: no · shared: yes
- Participant total: 310,012 / 500,000 HUF
- Claim note: Workshop participation fee in Szeged. Original invoice attached. Shared with a colleague from the same project.
- **Proposed:** FalsePositive — no codes — Submitted 34 days after the expense, within the 45-day tolerance (business rule).

### CL-7057 — Lilla Papp

- Category: Meals · 28.2 CHF = 11,032 HUF (cap 25,000)
- Submitted 20 days after the expense · receipt: copy · private items: no · shared: yes
- Participant total: 310,012 / 500,000 HUF
- Claim note: Meals during the field visit in Zürich. Receipt forwarded by email as a PDF copy. Paid for three people.
- **Proposed:** Confirmed — SHARED_MEAL_OR_TRANSPORT — Receipt covers meals/transport shared with other people, which is not reimbursable.

### CL-7058 — Ádám Farkas

- Category: Accommodation · 980.49 PLN = 80,381 HUF (cap 140,000)
- Submitted 11 days after the expense · receipt: missing · private items: no · shared: yes
- Participant total: 368,203 / 550,000 HUF
- Claim note: Guesthouse near the campus in Kraków, 4 nights. No receipt, the machine did not print one. Split with another participant, I paid the full amount.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — No receipt was provided.

### CL-7059 — Lilla Papp

- Category: Conference or course fee · 165.21 EUR = 59,935 HUF (cap 160,000)
- Submitted 10 days after the expense · receipt: copy · private items: yes · shared: no
- Participant total: 310,012 / 500,000 HUF
- Claim note: Conference fee in Bratislava (early bird). Only a photo of the receipt, the original was lost. The bill also includes two glasses of wine.
- **Proposed:** Confirmed — RECEIPT_PROBLEM — Claim includes non-reimbursable private items (personal items on the receipt).

