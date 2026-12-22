# DemoBank Regulatory Reporting Lab

A local application for generating and reviewing monthly reports from
synthetic banking data. It includes a FastAPI backend, a browser dashboard,
a Python data pipeline, and a SQLite reporting database.

> **Scope:** Account data and reports are fictional. Submission is simulated
> locally; this project does not connect to RBI, CIMS, Oracle, or bank systems.
> It is not suitable for real regulatory reporting or decisions.

## Components

- `backend/` — API, data validation, report calculations, workflow, and storage.
- `frontend/` — dashboard served by the backend.
- `data/accounts.csv` — synthetic input data.
- `airflow/` — optional Airflow pipeline.
- `gcp/` — optional Google Cloud pipeline and setup.
- `var/bank.db` — local database, created at runtime.

## Run locally

Requires Python 3.11 or 3.12. Run from the `bank-regulatory-lab` folder.
