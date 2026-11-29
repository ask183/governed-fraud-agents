"""Creates a SYNTHETIC labeled test set so the eval runs end to end.
Replace with real labeled data before quoting any numbers."""
import csv
import random
from pathlib import Path

random.seed(7)
CATS = ["grocery", "travel", "electronics", "crypto", "gift_cards", "wire_transfer", "dining"]
rows = []
for i in range(300):
    fraud = random.random() < 0.12
    cat = random.choice(CATS[3:6] if fraud and random.random() < 0.6 else CATS)
    amount = round(random.uniform(2000, 9000) if fraud and random.random() < 0.7
                   else random.lognormvariate(4.2, 1.0), 2)
    home = "US"
    country = random.choice(["NG", "RO", "BR"]) if fraud and random.random() < 0.5 else (
        random.choice(["US"] * 9 + ["MX"]))
    rows.append(dict(id=f"T{i:04d}", amount=amount, merchant_category=cat, country=country,
                     home_country=home, txns_last_hour=random.randint(5, 9) if fraud and random.random() < 0.4
                     else random.randint(0, 3), data_region="us", label=int(fraud)))
out = Path(__file__).parent / "transactions.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print(f"wrote {len(rows)} rows to {out}")
