# Practical learning guide

## Lesson 1 — Regulatory context
An RBI return is a structured regulatory submission, not a dashboard. Dates,
formats, definitions and frequency matter. CIMS is RBI's submission/data
platform. Real banks need official RBI specifications, data controls,
authorization, acknowledgements and a formal correction process. Returns may
originate from core banking, general ledger, loans, deposits, and risk systems.

Open sample_return.json and identify the report date, source checksum, totals,
branch details, and simulation notice.

## Lesson 2 — Data quality and OFSAA-style computation
Open data/accounts.csv. Track one account across three reporting dates.
Read backend/analytics.py. Why is the business key account + date?
Why must amounts be validated? Why is a source hash useful?

Try a negative balance in a COPY of accounts.csv. Run
python -m backend.pipeline --source path/to/copied.csv. It should fail before
publishing. Try a duplicate, wrong product or empty branch. Restore valid
values and rerun. Changing one balance creates a revised return for that report
date; unchanged dates are not duplicated.

Real OFSAA can have staging, conformed models, transformation metadata,
computation engines, validation and specialized regulatory reporting modules.
This miniature engine teaches concepts, not Oracle installation/configuration.

## Lesson 3 — SQL warehouse
Run the pipeline and open var/bank.db using a SQLite extension in VS Code,
DB Browser for SQLite or sqlite3 CLI. Execute sql/warehouse_checks.sql.
Compare totals against the UI. Inspect audit and versioned source hashes.

## Lesson 4 — OAS-style reporting and REST
Open localhost:8000 and /docs. Identify KPIs, dimensions (branch, date) and
measures (balance, count, ratio). Read frontend/app.js and backend/main.py.
How is one API response displayed as cards, charts and tables?
Real OAS report developers can work with semantic models, datasets, analyses
and dashboards rather than hand-written JS.

## Lesson 5 — Approval and mock CIMS
Try mock submit before approval from Swagger UI. Expect HTTP 409. Approve,
submit, inspect acknowledgement and audit, then download JSON. Rerun the pipeline
and verify the accepted return is preserved. A real bank needs authenticated
maker/checker roles and authorized regulatory channels; the mock has neither.

## Lesson 6 — Actual Airflow
Run Docker Compose. Find and trigger the DAG. Follow tasks, inspect XComs and
task logs. Why must validation finish before calculation? What happens if a
task fails? Notice that the DAG creates drafts rather than submitting them.
The dashboard's local run button uses the same Python engine without Airflow.

## Lesson 7 — Optional GCP
Upload raw and curated data to GCS, load actual BigQuery tables, inspect load
jobs and run SQL. Compare results with local warehouse. Optional managed
Airflow coordinates the cloud tasks using staged object URIs.

## Interview practice
1. Difference between RBI returns and CIMS? A return is the required report;
   CIMS is a platform for submission/data dissemination.
2. OFSAA vs OAS? Specialized financial/risk/regulatory computation versus
   enterprise analytics.
3. Is Airflow a database or ETL engine? It orchestrates tasks; the tasks
   perform processing and storage.
4. Why GCS and BigQuery together? Object storage for files; an analytical
   warehouse for SQL queries and jobs.
5. What is idempotence? Rerunning the same data does not duplicate versions
   or change accepted status.
6. Production-grade improvements? Official taxonomy, reconciliations, lineage,
   revision and amendment policies, authorized source data, authenticated
   maker/checker roles, immutable audit, monitoring, secure access and sign-off.

## Official references
- RBI: CIMS Project Implementation – Submission of Statutory Returns (Form A,
  Form VIII and Form IX) on CIMS Portal, circular dated 15 April 2024:
  https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12661
- Oracle OFSAA overview:
  https://docs.oracle.com/en/industries/financial-services/ofs-analytical-applications/balance-computation-engine/8.1.1.0.0/bceug/oracle-financial-services-analytical-applications-ofsaa.html
- Oracle Analytics Server:
  https://docs.oracle.com/en/middleware/bi/analytics-server/user-oas/oracle-analytics-server.html
- Apache Airflow 2.10.5 TaskFlow:
  https://airflow.apache.org/docs/apache-airflow/2.10.5/core-concepts/taskflow.html
- Google managed Airflow:
  https://cloud.google.com/products/managed-service-for-apache-airflow
- BigQuery loading from Cloud Storage:
  https://cloud.google.com/bigquery/docs/loading-data-cloud-storage-csv
