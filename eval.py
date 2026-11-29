"""Runs the labeled set through the pipeline and reports the numbers that matter in an interview:
LLM bypass rate, precision and recall of flags, cost per decision and latency."""
import csv
import statistics
import sys
from pathlib import Path

import pipeline

path = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "data" / "transactions.csv")
rows = []
with path.open() as f:
    for r in csv.DictReader(f):
        r["amount"] = float(r["amount"])
        r["txns_last_hour"] = int(r["txns_last_hour"])
        r["label"] = int(r["label"])
        rows.append(r)

history, results = rows[: len(rows) // 3], []  # first third acts as "past cases" for retrieval
test = rows[len(rows) // 3:]
for txn in test:
    results.append((txn, pipeline.decide(txn, history)))

flagged = [(t, r) for t, r in results if r["decision"] in ("REVIEW", "BLOCK")]
tp = sum(t["label"] for t, _ in flagged)
fraud_total = sum(t["label"] for t, _ in results)
bypass = sum(r["route"] == "deterministic" for _, r in results)
cost = sum(r["cost_usd"] for _, r in results)
lat = [r["latency_ms"] for _, r in results]

print(f"Transactions evaluated : {len(results)}")
print(f"Skipped the LLM        : {bypass} ({bypass / len(results):.0%})")
print(f"Policy-denied to REVIEW: {sum(r['route'] == 'policy_denied' for _, r in results)}")
print(f"Flagged (REVIEW/BLOCK) : {len(flagged)}")
print(f"Precision of flags     : {tp / len(flagged):.0%}" if flagged else "Precision: n/a")
print(f"Recall of fraud        : {tp / fraud_total:.0%}" if fraud_total else "Recall: n/a")
print(f"LLM cost, total        : ${cost:.4f}  (${cost / len(results):.5f} per decision)")
print(f"Latency p50 / max      : {statistics.median(lat):.1f} ms / {max(lat):.1f} ms")
