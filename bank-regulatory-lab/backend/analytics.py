"""Pure transformation functions: an intentionally tiny OFSAA-style layer."""
import csv
import hashlib
import io
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

DEPOSITS = {"SAVINGS", "CURRENT", "TERM_DEPOSIT"}
LOANS = {"HOME_LOAN", "PERSONAL_LOAN"}
REQUIRED = {"report_date", "account_id", "branch_id", "branch_city",
            "product", "balance_inr", "days_past_due"}

def validate_csv(text: str) -> list[dict]:
    """All-or-nothing data quality gate; raises ValueError on invalid input."""
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or set(reader.fieldnames) != REQUIRED or len(reader.fieldnames) != len(REQUIRED):
        raise ValueError(f"Expected CSV columns: {', '.join(sorted(REQUIRED))}")
    result, seen, cities = [], set(), {}
    for line, raw in enumerate(reader, 2):
        try:
            if None in raw or any(v is None for v in raw.values()):
                raise ValueError("wrong column count")
            row = {k: v.strip() for k, v in raw.items()}
            if any(not row[k] for k in REQUIRED):
                raise ValueError("empty required field")
            if date.fromisoformat(row["report_date"]).isoformat() != row["report_date"]:
                raise ValueError("report_date must be YYYY-MM-DD")
            if row["product"] not in DEPOSITS | LOANS:
                raise ValueError("unknown product")
            for k in ("balance_inr", "days_past_due"):
                row[k] = int(row[k])
                if row[k] < 0:
                    raise ValueError(f"{k} cannot be negative")
            if row["product"] in DEPOSITS and row["days_past_due"] != 0:
                raise ValueError("deposit cannot be overdue")
            key = (row["report_date"], row["account_id"])
            if key in seen:
                raise ValueError("duplicate account for report date")
            seen.add(key)
            if cities.setdefault(row["branch_id"], row["branch_city"]) != row["branch_city"]:
                raise ValueError("branch ID maps to conflicting cities")
            result.append(row)
        except (ValueError, TypeError) as exc:
            raise ValueError(f"CSV line {line}: {exc}") from exc
    if not result:
        raise ValueError("No account records")
    return sorted(result, key=lambda r: (r["report_date"], r["account_id"]))

def read_accounts(path: str | Path) -> list[dict]:
    return validate_csv(Path(path).read_text(encoding="utf-8-sig"))

def aggregate(rows: list[dict]) -> dict:
    """Integers in rupees. Gross NPA is a simplified teaching proxy."""
    deposits = sum(r["balance_inr"] for r in rows if r["product"] in DEPOSITS)
    loans = sum(r["balance_inr"] for r in rows if r["product"] in LOANS)
    npa = sum(r["balance_inr"] for r in rows if r["product"] in LOANS and r["days_past_due"] > 90)
    return {"account_count": len(rows), "deposits_inr": deposits, "loans_inr": loans,
            "npa_inr": npa, "gnpa_pct": round(100 * npa / loans, 2) if loans else None,
            "credit_deposit_pct": round(100 * loans / deposits, 2) if deposits else None}

def build_reports(rows: list[dict]) -> list[dict]:
    by_date = defaultdict(list)
    for row in rows:
        by_date[row["report_date"]].append(row)
    reports = []
    for day, subset in sorted(by_date.items()):
        subset = sorted(subset, key=lambda r: r["account_id"])
        digest = hashlib.sha256(json.dumps(subset, sort_keys=True).encode()).hexdigest()
        branches = defaultdict(list)
        for r in subset:
            branches[(r["branch_id"], r["branch_city"])].append(r)
        report = {"report_id": f"DEMO-{day}-{digest[:12]}", "report_date": day,
                  "source_sha256": digest, "return_type": "DEMO_MONTHLY_BANKING",
                  "currency": "INR", "bank": "DemoBank (fictional)",
                  "metrics": aggregate(subset),
                  "branches": [{"branch_id": bid, "branch_city": city, **aggregate(group)}
                               for (bid, city), group in sorted(branches.items())]}
        for metric in ("deposits_inr", "loans_inr", "npa_inr", "account_count"):
            if sum(b[metric] for b in report["branches"]) != report["metrics"][metric]:
                raise ValueError(f"Reconciliation failed: {metric}")
        if report["metrics"]["npa_inr"] > report["metrics"]["loans_inr"]:
            raise ValueError("NPA exceeds total loans")
        reports.append(report)
    return reports
