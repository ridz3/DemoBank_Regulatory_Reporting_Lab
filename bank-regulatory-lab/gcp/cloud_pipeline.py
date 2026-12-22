"""Optional real GCP lab. Uses a dedicated demo dataset, never a bank's data."""
import argparse
import hashlib
import json
import os
from pathlib import Path

from backend.analytics import validate_csv, build_reports

def config():
    project = os.environ.get("GCP_PROJECT")
    bucket = os.environ.get("GCP_BUCKET")
    if not project or not bucket:
        raise ValueError("Set GCP_PROJECT and GCP_BUCKET first")
    return project, bucket, os.environ.get("GCP_DATASET", "bank_lab"), os.environ.get("GCP_LOCATION", "US")

def upload_raw(source):
    from google.cloud import storage
    project, bucket, _, _ = config()
    blob = storage.Client(project=project).bucket(bucket).blob("bank-lab/raw/accounts.csv")
    blob.upload_from_filename(str(source), content_type="text/csv")
    return blob.name

def stage_from_gcs(raw_object="bank-lab/raw/accounts.csv"):
    from google.cloud import storage
    project, bucket, _, _ = config()
    b = storage.Client(project=project).bucket(bucket)
    raw = b.blob(raw_object).download_as_text(encoding="utf-8-sig")
    rows = validate_csv(raw)
    reports = build_reports(rows)
    by_date = {r["report_date"]:r for r in reports}
    accounts = [{**r, "report_id":by_date[r["report_date"]]["report_id"]} for r in rows]
    metrics = [{"report_id": r["report_id"], "report_date":r["report_date"], **r["metrics"]} for r in reports]
    branches = [{"report_id": r["report_id"], "report_date":r["report_date"], **m}
                for r in reports for m in r["branches"]]
    run_key = hashlib.sha256(raw.encode()).hexdigest()
    staged = {}
    for table, data in [("account_snapshots", accounts),("monthly_returns", metrics),("branch_returns", branches)]:
        name = f"bank-lab/curated/{run_key}/{table}.jsonl"
        b.blob(name).upload_from_string("\n".join(json.dumps(r) for r in data)+"\n", content_type="application/x-ndjson")
        staged[table] = f"gs://{bucket}/{name}"
    return staged

ACCOUNT_FIELDS = [
    ("report_date","DATE"), ("account_id","STRING"), ("branch_id","STRING"),
    ("branch_city","STRING"), ("product","STRING"), ("balance_inr","INTEGER"),
    ("days_past_due","INTEGER"), ("report_id","STRING")]
METRICS = [("report_id","STRING"),("report_date","DATE"),("account_count","INTEGER"),
           ("deposits_inr","INTEGER"),("loans_inr","INTEGER"),("npa_inr","INTEGER"),
           ("gnpa_pct","FLOAT"),("credit_deposit_pct","FLOAT")]
SCHEMAS = {"account_snapshots":ACCOUNT_FIELDS, "monthly_returns":METRICS,
           "branch_returns":METRICS+[("branch_id","STRING"),("branch_city","STRING")]}

def load_bigquery(staged):
    from google.cloud import bigquery
    project, _, dataset, location = config()
    client=bigquery.Client(project=project, location=location)
    # Dataset must already exist. These dedicated DEMO tables are replaced, not appended.
    client.get_dataset(f"{project}.{dataset}")
    result={}
    for table, uri in staged.items():
        target=f"{project}.{dataset}.{table}"
        job_config=bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            schema=[bigquery.SchemaField(n,t) for n,t in SCHEMAS[table]],
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE)
        client.load_table_from_uri(uri,target,job_config=job_config,location=location).result()
        result[target]=client.get_table(target).num_rows
    return result

if __name__ == "__main__":
    p=argparse.ArgumentParser(description="Upload, stage and load the GCP demo dataset")
    p.add_argument("--source",type=Path,default=Path("data/accounts.csv"))
    args=p.parse_args()
    raw=upload_raw(args.source)
    print(json.dumps(load_bigquery(stage_from_gcs(raw)),indent=2))
