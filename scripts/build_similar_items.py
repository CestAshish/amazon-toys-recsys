"""Build artifacts/similar_items.parquet: the 20 nearest items (cosine) of every item.

Run from the repo root:  python scripts/build_similar_items.py
"""
import sys
from pathlib import Path

import faiss
import numpy as np
import pandas as pd

art = Path(sys.argv[1] if len(sys.argv) > 1 else "artifacts")
emb = np.load(art / "item_embeddings.npy")
index = faiss.read_index(str(art / "faiss_items.index"))
n, k, step = len(emb), 20, 5000

nbr = np.empty((n, k), dtype=np.int64)
sc = np.empty((n, k), dtype=np.float32)
for start in range(0, n, step):
    q = emb[start:start + step]
    s, i = index.search(q, k + 1)
    rows = np.arange(start, start + len(q))[:, None]
    keep = i != rows                                   # drop the item itself
    order = np.argsort(~keep, axis=1, kind="stable")   # kept neighbours first
    nbr[start:start + len(q)] = np.take_along_axis(i, order, 1)[:, :k]
    sc[start:start + len(q)] = np.take_along_axis(s, order, 1)[:, :k]
    print(start + len(q), "/", n, flush=True)

out = pd.DataFrame({"item_idx": np.repeat(np.arange(n), k), "rank": np.tile(np.arange(1, k + 1), n),
                    "neighbor_idx": nbr.ravel(), "score": sc.ravel()})
out.to_parquet(art / "similar_items.parquet", index=False)
print("rows:", len(out))

# spot check: a chess product and two other items
titles = pd.read_parquet("data/processed/items.parquet").set_index("item_idx")["title"]
chess = titles[titles.str.contains("chess", case=False, na=False)]
for item in [chess.index[0] if len(chess) else 100, 100, 5000]:
    print("\n", item, titles[item][:70])
    for j in nbr[item][:5]:
        print("    ->", j, titles[j][:70])
