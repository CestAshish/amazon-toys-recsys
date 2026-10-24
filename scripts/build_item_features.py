"""Build item_features_train.parquet and item_features.parquet.

Run from the repo root:
    PYTHONPATH=. python scripts/build_item_features.py data/processed artifacts
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from recsys.data import load_interactions, make_eval_set
from recsys.item_features import COUNTS, compute_item_features

processed = Path(sys.argv[1] if len(sys.argv) > 1 else "data/processed")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "artifacts")
out.mkdir(parents=True, exist_ok=True)

inter = load_interactions(processed)
items = pd.read_parquet(processed / "items.parquet")
val_set = make_eval_set(inter, "val")
test_set = make_eval_set(inter, "test")

# train only: used to train the ranker. train + val: used for the ranker test and the webapp.
train_feats = compute_item_features(val_set.fit, items, val_set.fit_end)
full_feats = compute_item_features(test_set.fit, items, test_set.fit_end)
train_feats.to_parquet(out / "item_features_train.parquet", index=False)
full_feats.to_parquet(out / "item_features.parquet", index=False)

n_items = int(items["item_idx"].max()) + 1
for feats in (train_feats, full_feats):
    assert len(feats) == n_items
    assert (feats["item_idx"].to_numpy() == np.arange(n_items)).all()
    assert feats[COUNTS].notna().all().all()

print("done,", n_items, "rows in each file")
print(full_feats.describe().T[["count", "mean", "min", "max"]])
