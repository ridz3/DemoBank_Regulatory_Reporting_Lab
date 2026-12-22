"""Optional Cloud Composer / managed Airflow DAG. Airflow 2.x TaskFlow."""
import pendulum
from airflow.decorators import dag, task

@dag(dag_id="gcp_bank_returns_lab", start_date=pendulum.datetime(2026,9,1,tz="UTC"),
     schedule=None, catchup=False, max_active_runs=1, tags=["gcp","banking-lab"])
def gcp_bank_returns():
    @task
    def validate_and_stage():
        from gcp.cloud_pipeline import stage_from_gcs
        return stage_from_gcs()

    @task
    def load_warehouse(staged):
        from gcp.cloud_pipeline import load_bigquery
        return load_bigquery(staged)

    load_warehouse(validate_and_stage())

gcp_bank_returns()
