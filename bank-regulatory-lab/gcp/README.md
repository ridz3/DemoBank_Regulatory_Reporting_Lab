# Optional Google Cloud lab

This uses actual Cloud Storage and BigQuery SDKs. Deploy only in a new
**dedicated learning dataset/project**, never a bank or production system.
The pipeline replaces three demo BigQuery tables each successful load.
Cloud services may incur charges, especially managed Airflow. The local
lab does not require paid services.

## Setup

1. Create/select a GCP project and enable billing if required.
2. Enable Cloud Storage and BigQuery APIs in the console.
3. Create a uniquely named Cloud Storage bucket and a BigQuery dataset called
   bank_lab with compatible locations (e.g. both US multiregion). Do not make
   the bucket public.
4. Install the Google Cloud CLI and configure Application Default Credentials:
   gcloud auth application-default login. Never commit service account keys.
5. Grant narrowly scoped permissions: object read/write on the lab bucket,
   job creation on the project and table read/create/update on the lab dataset.
   Example roles: Storage Object User on the bucket, BigQuery Job User on the
   project and BigQuery Data Editor on the dataset. Ask your admin if restricted.
6. From project root, run python -m pip install -r requirements-gcp.txt.

Set environment variables (replace project and bucket):

PowerShell:
```powershell
$env:GCP_PROJECT = "YOUR_PROJECT_ID"
$env:GCP_BUCKET = "YOUR_UNIQUE_BUCKET"
$env:GCP_DATASET = "bank_lab"
$env:GCP_LOCATION = "US"
```

bash:
```bash
export GCP_PROJECT=YOUR_PROJECT_ID
export GCP_BUCKET=YOUR_UNIQUE_BUCKET
export GCP_DATASET=bank_lab
export GCP_LOCATION=US
```

Run:
```bash
python -m gcp.cloud_pipeline --source data/accounts.csv
```

Expected: 540 account snapshots, 3 monthly returns, 18 branch returns in BigQuery.

### What happens
- Upload raw CSV to gs://YOUR_BUCKET/bank-lab/raw/accounts.csv.
- Read it back, validate and transform using the shared Python logic.
- Stage three newline-delimited JSON files under a content-hashed curated path.
- BigQuery load jobs create/replace tables with explicit schemas.
- Run queries.sql after replacing YOUR_PROJECT.

Raw data has a fixed object filename; curated data is versioned by checksum.
Loads are not an atomic multi-table transaction: partial failure can leave
mixed table versions. Inspect jobs and rerun with identical input.
Production requires staging, atomic publication, access control and lineage.

### Optional managed Airflow (Cloud Composer) exercise

Managed Service for Apache Airflow (formerly Cloud Composer) is a managed
Airflow service. It is optional and may be costly.
Use an Airflow 2.x-compatible environment and configure its service account
with the same narrowly scoped permissions.

- Upload accounts.csv to object bank-lab/raw/accounts.csv.
- Deploy airflow/cloud_dags/gcp_bank_returns.py to the environment's DAG folder.
- Copy the Python packages backend/ and gcp/ into that same DAG folder as
  sibling folders so imports resolve.
- Ensure google-cloud-storage and google-cloud-bigquery are installed in
  the environment using the supported package configuration if needed.
- Configure GCP_PROJECT, GCP_BUCKET, GCP_DATASET, GCP_LOCATION in the environment.
- Trigger gcp_bank_returns_lab. It validates/stages from Cloud Storage and
  passes only object-URI metadata via XCom to BigQuery loading.

This is an example deployment, not a provisioned environment. Actual
permissions and available Airflow versions depend on your GCP setup.
The local dashboard reads SQLite, not BigQuery.

Clean up only resources you created for this exercise (demo dataset/tables,
bucket contents and bucket, and managed Airflow environment if created) to
avoid ongoing costs. Do not delete shared resources.
