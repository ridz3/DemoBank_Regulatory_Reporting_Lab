import csv
import io
import os
import tempfile
import unittest
from pathlib import Path

from backend.analytics import validate_csv, build_reports, aggregate
from backend.pipeline import run_pipeline
from backend import store

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"data"/"accounts.csv"

class LabTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.db=Path(self.temp.name)/"test.db"
        self.raw=SOURCE.read_text()
    def tearDown(self):
        self.temp.cleanup()
    def invalid(self, change):
        reader=csv.DictReader(io.StringIO(self.raw))
        rows=list(reader); change(rows)
        out=io.StringIO(); w=csv.DictWriter(out,fieldnames=reader.fieldnames)
        w.writeheader(); w.writerows(rows)
        with self.assertRaises(ValueError): validate_csv(out.getvalue())
    def test_dataset(self):
        rows=validate_csv(self.raw); reports=build_reports(rows)
        self.assertEqual(len(rows),540)
        self.assertEqual(len(reports),3)
        self.assertTrue(all(len(r["branches"])==6 and r["metrics"]["account_count"]==180 for r in reports))
    def test_duplicate(self):
        self.invalid(lambda rows: rows.append(rows[0].copy()))
    def test_negative_balance(self):
        self.invalid(lambda rows: rows[0].update(balance_inr="-1"))
    def test_deposit_overdue(self):
        self.invalid(lambda rows: rows[0].update(days_past_due="10"))
    def test_unknown_product(self):
        self.invalid(lambda rows: rows[0].update(product="INVALID"))
    def test_bad_date(self):
        self.invalid(lambda rows: rows[0].update(report_date="2026-02-30"))
    def test_boundary_and_ratio(self):
        rows=[{"product":"SAVINGS","balance_inr":2000,"days_past_due":0},
              {"product":"HOME_LOAN","balance_inr":1000,"days_past_due":90},
              {"product":"HOME_LOAN","balance_inr":500,"days_past_due":91}]
        m=aggregate(rows)
        self.assertEqual(m["npa_inr"],500)
        self.assertEqual(m["gnpa_pct"],33.33)
        self.assertEqual(m["credit_deposit_pct"],75)
        self.assertIsNone(aggregate(rows[:1])["gnpa_pct"])
    def test_reconciliation(self):
        for r in build_reports(validate_csv(self.raw)):
            for field in ("account_count","deposits_inr","loans_inr","npa_inr"):
                self.assertEqual(r["metrics"][field],sum(b[field] for b in r["branches"]))
    def test_idempotence_and_workflow(self):
        run=run_pipeline(SOURCE,self.db)
        rid=run["report_ids"][0]
        with self.assertRaises(ValueError): store.transition(rid,"submit",self.db)
        self.assertEqual(store.transition(rid,"approve",self.db)["status"],"APPROVED")
        ack=store.transition(rid,"submit",self.db)
        self.assertEqual(ack["status"],"ACCEPTED")
        self.assertTrue(ack["acknowledgement"].startswith("MOCK-CIMS-"))
        self.assertEqual(run_pipeline(SOURCE,self.db),run)
        self.assertEqual(len(store.list_reports(self.db)),3)
        self.assertEqual(store.get_report(rid,self.db)["status"],"ACCEPTED")
        self.assertEqual([a["action"] for a in store.get_audit(rid,self.db)],["GENERATED","APPROVED","MOCK_ACCEPTED"])
    def test_revision(self):
        rows=validate_csv(self.raw); reports=build_reports(rows)
        store.publish(rows,reports,self.db)
        rows[0]["balance_inr"]+=1
        revised=build_reports(rows); store.publish(rows,revised,self.db)
        self.assertNotEqual(reports[0]["report_id"],revised[0]["report_id"])
        self.assertEqual(len(store.list_reports(self.db)),4)
    def test_api(self):
        from fastapi.testclient import TestClient
        from unittest.mock import patch
        from backend.main import app
        with patch.dict(os.environ,{"BANK_DB_PATH":str(self.db),"BANK_DATA_PATH":str(SOURCE)}):
            with TestClient(app) as c:
                self.assertEqual(c.get("/").status_code,200)
                self.assertEqual(c.get("/api/health").json()["mode"],"simulation")
                self.assertEqual(c.get("/api/reports").json(),[])
                resp=c.post("/api/pipeline/run")
                self.assertEqual(resp.status_code,200)
                rid=resp.json()["report_ids"][0]
                prefix="/api/reports/"+rid
                self.assertEqual(c.post(prefix+"/submit").status_code,409)
                self.assertEqual(c.post(prefix+"/approve").status_code,200)
                self.assertEqual(c.post(prefix+"/submit").status_code,200)
                self.assertEqual(c.get(prefix+"/audit").status_code,200)
                self.assertIn("ILLUSTRATIVE ONLY",c.get(prefix+"/download").text)
                self.assertEqual(c.get("/api/reports/not-found").status_code,404)

if __name__=="__main__":
    unittest.main()
