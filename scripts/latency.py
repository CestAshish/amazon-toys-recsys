"""Measure the latency of /recommendations/user/{user_idx} per component.

Start the stack first (docker compose up), then from the repo root:
    python scripts/latency.py            (200 requests)
    python scripts/latency.py 500
Writes results/latency.csv with columns component, mean_ms, p95_ms.
"""
import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd
import requests

API = "http://localhost:8000"
n_requests = int(sys.argv[1]) if len(sys.argv) > 1 else 200

users = [u["user_idx"] for u in requests.get(f"{API}/users/sample", params={"n": 20}).json()]
for u in users[:10]:                                   # warm-up, not counted
    requests.get(f"{API}/recommendations/user/{u}", params={"k": 10})

rows, models = [], Counter()
for i in range(n_requests):
    start = time.perf_counter()
    resp = requests.get(f"{API}/recommendations/user/{users[i % len(users)]}", params={"k": 10}).json()
    round_trip = (time.perf_counter() - start) * 1000
    models[resp["model"]] += 1
    rows.append({**resp["timings_ms"], "http_round_trip": round_trip})

df = pd.DataFrame(rows).fillna(0)
out = pd.DataFrame({"mean_ms": df.mean().round(2), "p95_ms": df.quantile(0.95).round(2)})
out = out.rename_axis("component").reset_index()
Path("results").mkdir(exist_ok=True)
out.to_csv("results/latency.csv", index=False)
print(out.to_string(index=False))
print("\nrequests:", n_requests, "| models served:", dict(models))
