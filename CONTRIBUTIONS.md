# Contributions

Team: **Bill Codjia**, **Maleki Mohammadali**

## Division of work

| Area | Owner | Cross-check |
|---|---|---|
| Validation, Frankfurter client, SQLite schema, Q1–Q5, tests | Bill | teammate reviews JOINs and validation order |
| Gemini extraction/prompt/dev evaluation, rules R1–R5, cases | teammate | Bill reviews prompt, boundary tests and extracted values |
| SharePoint list, canvas app, F1/F2/F3 flows | teammate | Bill tests the app and flow run history against the brief |
| Review import, precision, R3 tuning, X4 data-quality report | Bill | teammate checks the precision numbers and before/after table |
| README, AI usage log, demo script | both | each reviews the other's sections |

Every member reviews about half of the cases in the app and must be able to
explain the whole system during the individual defence.

## Cross-checks performed

- Validation: the rejected rows were compared row-by-row with the brief and
  the reference counts (66/60/6).
- Validation (independent implementation): the teammate built a separate
  Stage 1 implementation in `project/p06` (`src/validation.py`, 30 tests).
  It produces the same rejected rows and the same accepted ClaimID set as the
  main pipeline. Its extra edge-case tests (future date not rejected, lowercase
  currency, first-failure precedence, amount limits) were ported into
  `tests/test_validate.py`.
- SQL: Q1–Q5 were checked against the stated join/filter/sort rules and the
  boundary conditions (R1 cap equality, R3 30-day equality).
- Gemini: the dev-set evaluation was rerun after every prompt change; the final
  per-field accuracy is in the README.
- App: the reviewer workflow was tested with notes missing, an invalid
  decision/code combination, and a High case without approval.
- Flows: F1 duplicate/error behaviour and F2's approval write-back were tested
  from the run history.

## Notes

- The original assignment data in `data/` is unchanged.
- The AI usage log records the checked/corrected AI answers.
