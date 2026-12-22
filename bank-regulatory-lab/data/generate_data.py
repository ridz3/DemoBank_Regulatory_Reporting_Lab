"""Regenerate completely synthetic month-end account snapshots (no actual PII)."""
import csv
import random
from pathlib import Path

OUT = Path(__file__).parent / "accounts.csv"
rng = random.Random(202612)
branches = {"BR01": "Mumbai", "BR02": "Delhi", "BR03": "Bengaluru",
            "BR04": "Jaipur", "BR05": "Pune", "BR06": "Chennai"}
dates = ["2026-09-30", "2026-10-31", "2026-11-30"]
fields = ["report_date", "account_id", "branch_id", "branch_city",
          "product", "balance_inr", "days_past_due"]

def generate():
    rows = []
    for month, report_date in enumerate(dates):
        for b_idx, (branch_id, city) in enumerate(branches.items()):
            for i in range(30):
                product = ["SAVINGS", "CURRENT", "TERM_DEPOSIT",
                           "HOME_LOAN", "PERSONAL_LOAN"][i % 5]
                loan = product.endswith("LOAN")
                principal = rng.randint(60, 750) * (10000 if loan else 5000)
                dpd = (rng.choice([0, 0, 0, 15, 30, 60, 95, 120])
                       if loan else 0)
                rows.append(dict(report_date=report_date,
                    account_id=f"A{b_idx+1:02d}{i+1:03d}",
                    branch_id=branch_id, branch_city=city, product=product,
                    balance_inr=principal + month * 5000, days_past_due=dpd))
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Created {len(rows)} synthetic records in {OUT}")

if __name__ == "__main__":
    generate()
