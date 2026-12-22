"""FastAPI REST endpoints + same-origin frontend (no Node install needed)."""
import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from backend import store
from backend.pipeline import run_pipeline

app = FastAPI(title="DemoBank | Regulatory Reporting Lab",
              description="Educational simulation only. No live RBI or Oracle integration.",
              version="1.0.0")

@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "simulation"}

@app.post("/api/pipeline/run")
def run():
    try:
        return run_pipeline()
    except (ValueError, OSError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc

@app.get("/api/reports")
def reports():
    return store.list_reports()

@app.get("/api/reports/{report_id}")
def report(report_id: str):
    try:
        return store.get_report(report_id)
    except KeyError as exc:
        raise HTTPException(404, "Report not found") from exc

@app.get("/api/reports/{report_id}/audit")
def audit(report_id: str):
    try:
        return store.get_audit(report_id)
    except KeyError as exc:
        raise HTTPException(404, "Report not found") from exc

def change(report_id, action):
    try:
        return store.transition(report_id, action)
    except KeyError as exc:
        raise HTTPException(404, "Report not found") from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

@app.post("/api/reports/{report_id}/approve")
def approve(report_id: str):
    return change(report_id, "approve")

@app.post("/api/reports/{report_id}/submit")
def submit(report_id: str):
    return change(report_id, "submit")

@app.get("/api/reports/{report_id}/download")
def download(report_id: str):
    data = report(report_id)
    payload = {"notice": "ILLUSTRATIVE ONLY — NOT AN OFFICIAL RBI RETURN", **data}
    return Response(json.dumps(payload, indent=2), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{report_id}.json"'})

app.mount("/", StaticFiles(directory=Path(__file__).resolve().parents[1] / "frontend",
                           html=True), name="frontend")
