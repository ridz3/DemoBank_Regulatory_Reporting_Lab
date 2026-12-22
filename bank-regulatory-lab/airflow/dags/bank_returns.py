"""Local Airflow 2.10 TaskFlow DAG; tiny XComs for the teaching dataset."""
from datetime import timedelta
import pendulum
from airflow.decorators import dag, task

@dag(dag_id="bank_monthly_returns_lab", schedule="0 7 1 * *",
     start_date=pendulum.datetime(2026, 9, 1, tz="Asia/Kolkata"),
     catchup=False, max_active_runs=1,
     default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
     tags=["banking", "regulatory-lab"])
def bank_monthly_returns():
    @task
    def ingest_and_validate():
        from backend.analytics import read_accounts
        from backend.pipeline import source_path
        return read_accounts(source_path())

    @task
    def calculate_and_reconcile(rows):
        from backend.analytics import build_reports
        return build_reports(rows)

    @task
    def publish_draft_returns(rows, reports):
        from backend.store import publish
        return publish(rows, reports)

    rows = ingest_and_validate()
    reports = calculate_and_reconcile(rows)
    publish_draft_returns(rows, reports)

bank_monthly_returns()
