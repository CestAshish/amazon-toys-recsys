"""Measure the latency of /recommendations/user/{user_idx} per component, and of every endpoint.

Start the stack first (docker compose up), then from the repo root:
    python scripts/latency.py            (200 requests)
    python scripts/latency.py 500
Writes results/latency.csv (component, mean_ms, p95_ms: server-side timings of the personalised endpoint)
and results/latency_endpoints.csv (endpoint, mean_ms, p95_ms: HTTP round trip seen by the client).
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

# Response time of every page section, measured from the client (HTTP round trip)
endpoints = {
    "popular (logged out)": lambda i: "/recommendations/popular",
    "for you (two-tower + LightGBM)": lambda i: f"/recommendations/user/{users[i % len(users)]}",
    "because you liked": lambda i: f"/recommendations/user/{users[i % len(users)]}/because-you-liked",
    "similar items": lambda i: f"/items/{1000 + 37 * i}/similar",
}
rows = []
for name, path in endpoints.items():
    times = []
    for i in range(n_requests):
        start = time.perf_counter()
        requests.get(API + path(i), params={"k": 10}).raise_for_status()
        times.append((time.perf_counter() - start) * 1000)
    rows.append({"endpoint": name, "mean_ms": round(pd.Series(times).mean(), 2),
                 "p95_ms": round(pd.Series(times).quantile(0.95), 2)})
endpoints_df = pd.DataFrame(rows)
endpoints_df.to_csv("results/latency_endpoints.csv", index=False)
print("\n" + endpoints_df.to_string(index=False))
