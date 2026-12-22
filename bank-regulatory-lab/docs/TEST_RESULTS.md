# Verification

Local runtime: Python 3.12. Local tests: 11/11 passed.

- 540 source rows, 180 per snapshot, three report dates, six branches.
- Duplicate account/date, negative balance, invalid date/product and overdue
  deposit rejected.
- NPA proxy boundary and denominator handling checked.
- Bank totals reconcile to branch totals.
- Identical rerun preserves accepted report/status and event history.
- Modified snapshot creates a new version.
- API serves the frontend, generates reports, blocks an invalid transition,
  approves, mock-submits, serves the audit and downloads a marked JSON.
- JavaScript passes Node syntax check; Python modules compile.
- Actual browser rendering could not be checked: Chromium runtime was absent.
- Airflow DAG files compile, but Docker/Airflow execution was not available.
- GCP SDK code is supplied only as an optional exercise: no cloud project,
  credentials or resources were available to perform a live load.
