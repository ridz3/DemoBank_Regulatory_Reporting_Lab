"""Local reporting warehouse and audit trail (SQLite)."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def db_path():
    p = Path(os.environ.get("BANK_DB_PATH", ROOT / "var" / "bank.db"))
    return p

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

@contextmanager
def connect(path=None):
    p = Path(path or db_path())
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=20)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db(path=None):
    with connect(path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS accounts (
          report_date TEXT NOT NULL, account_id TEXT NOT NULL,
          branch_id TEXT NOT NULL, branch_city TEXT NOT NULL,
          product TEXT NOT NULL, balance_inr INTEGER NOT NULL,
          days_past_due INTEGER NOT NULL, source_sha256 TEXT NOT NULL,
          PRIMARY KEY(report_date, account_id, source_sha256)
        );
        CREATE TABLE IF NOT EXISTS reports (
          report_id TEXT PRIMARY KEY, report_date TEXT NOT NULL,
          source_sha256 TEXT NOT NULL, payload TEXT NOT NULL,
          status TEXT NOT NULL CHECK(status IN ('DRAFT','APPROVED','ACCEPTED')),
          created_at TEXT NOT NULL, acknowledgement TEXT
        );
        CREATE TABLE IF NOT EXISTS audit (
          id INTEGER PRIMARY KEY AUTOINCREMENT, report_id TEXT NOT NULL,
          action TEXT NOT NULL, actor TEXT NOT NULL, occurred_at TEXT NOT NULL,
          detail TEXT NOT NULL, FOREIGN KEY(report_id) REFERENCES reports(report_id)
        );
        """)

def audit(conn, rid, action, actor, detail):
    conn.execute("INSERT INTO audit(report_id,action,actor,occurred_at,detail) VALUES(?,?,?,?,?)",
                 (rid, action, actor, now(), detail))

def publish(rows, reports, path=None):
    init_db(path)
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        by_day = {r["report_date"]: r for r in reports}
        conn.executemany("""INSERT OR IGNORE INTO accounts VALUES (?,?,?,?,?,?,?,?)""",
                         [(r["report_date"], r["account_id"], r["branch_id"], r["branch_city"],
                           r["product"], r["balance_inr"], r["days_past_due"],
                           by_day[r["report_date"]]["source_sha256"]) for r in rows])
        for r in reports:
            cur = conn.execute("INSERT OR IGNORE INTO reports VALUES(?,?,?,?,?,?,?)",
                (r["report_id"], r["report_date"], r["source_sha256"],
                 json.dumps(r, sort_keys=True), "DRAFT", now(), None))
            if cur.rowcount:
                audit(conn, r["report_id"], "GENERATED", "pipeline", "Data validated and reconciled")
    return [r["report_id"] for r in reports]

def decode(row):
    if row is None:
        raise KeyError("Report not found")
    return {**json.loads(row["payload"]), "status": row["status"],
            "created_at": row["created_at"], "acknowledgement": row["acknowledgement"]}

def list_reports(path=None):
    init_db(path)
    with connect(path) as conn:
        return [decode(r) for r in conn.execute("SELECT * FROM reports ORDER BY report_date DESC, rowid DESC")]

def get_report(rid, path=None):
    init_db(path)
    with connect(path) as conn:
        return decode(conn.execute("SELECT * FROM reports WHERE report_id=?", (rid,)).fetchone())

def get_audit(rid, path=None):
    get_report(rid, path)
    with connect(path) as conn:
        return [dict(r) for r in conn.execute("SELECT action,actor,occurred_at,detail FROM audit WHERE report_id=? ORDER BY id", (rid,))]

def transition(rid, action, path=None):
    """Demonstrates approval and mock CIMS acknowledgement; never contacts RBI."""
    init_db(path)
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        r = decode(conn.execute("SELECT * FROM reports WHERE report_id=?", (rid,)).fetchone())
        if action == "approve" and r["status"] == "DRAFT":
            conn.execute("UPDATE reports SET status='APPROVED' WHERE report_id=?", (rid,))
            audit(conn, rid, "APPROVED", "demo-reviewer", "Approved for mock submission")
        elif action == "submit" and r["status"] == "APPROVED":
            # Lightweight local receiving-side checks, NOT RBI's actual validation.
            m = r["metrics"]
            if m["npa_inr"] > m["loans_inr"] or m["account_count"] <= 0:
                raise ValueError("Mock validation failed")
            ack = "MOCK-CIMS-" + rid.removeprefix("DEMO-")
            conn.execute("UPDATE reports SET status='ACCEPTED', acknowledgement=? WHERE report_id=?", (ack, rid))
            audit(conn, rid, "MOCK_ACCEPTED", "local-cims-simulator", ack)
        else:
            raise ValueError(f"Cannot {action} report in {r['status']} state")
        return decode(conn.execute("SELECT * FROM reports WHERE report_id=?", (rid,)).fetchone())
