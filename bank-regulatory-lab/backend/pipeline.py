"""Run the same pipeline locally or through Apache Airflow."""
import argparse
import os
from pathlib import Path
from backend.analytics import read_accounts, build_reports
from backend.store import publish

ROOT = Path(__file__).resolve().parents[1]

def source_path():
    return Path(os.environ.get("BANK_DATA_PATH", ROOT / "data" / "accounts.csv"))

def run_pipeline(source=None, database=None):
    rows = read_accounts(source or source_path())
    reports = build_reports(rows)
    ids = publish(rows, reports, database)
    return {"validated_rows": len(rows), "report_ids": ids}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate illustrative returns")
    parser.add_argument("--source", type=Path, default=source_path())
    parser.add_argument("--database", type=Path, default=None)
    args = parser.parse_args()
    print(run_pipeline(args.source, args.database))
