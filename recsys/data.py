"""Load the processed interactions and build the evaluation sets.

Protocol (shared by every model so that results are comparable):

* The model is fitted on all interactions *before* the target period:
  ``train`` when evaluating on ``val`` (tuning), ``train + val`` when evaluating on ``test`` (final numbers).
* Ground truth = positive interactions (label = 1) in the target period, restricted to
  users and items that have at least one positive in the fit data (an ID-based model cannot score anything else).
* Items the user already interacted with in the fit data (any rating) are never recommended.
* The catalog = items with at least one positive in the fit data.
"""
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = ["user_idx", "item_idx", "rating", "label", "split", "timestamp"]
FIT_SPLITS = {"val": ["train"], "test": ["train", "val"]}


def load_interactions(processed_dir):
    """Read interactions.parquet (one row per user-item review, sorted by time)."""
    df = pd.read_parquet(Path(processed_dir) / "interactions.parquet", columns=COLUMNS)
    df["ts"] = pd.to_datetime(df["timestamp"], unit="ms")
    return df


@dataclass
class EvalSet:
    target: str              # "val" or "test"
    fit: pd.DataFrame        # interactions a model may learn from (all ratings)
    catalog: np.ndarray      # item_idx that can be recommended
    users: np.ndarray        # evaluated user_idx, sorted
    ground_truth: list       # ground_truth[i] = np.ndarray of relevant item_idx for users[i]
    seen: list               # seen[i] = np.ndarray of item_idx users[i] interacted with in fit
    n_items: int             # size of the item index space (max item_idx + 1)

    @property
    def fit_end(self):
        return self.fit["ts"].max()

    def summary(self):
        n_gt = sum(len(g) for g in self.ground_truth)
        return pd.Series({
            "fit interactions": len(self.fit),
            "fit positives": int(self.fit["label"].sum()),
            "catalog items": len(self.catalog),
            "evaluated users": len(self.users),
            "ground-truth positives": n_gt,
            "positives per user": n_gt / len(self.users),
        }, name=self.target)


def make_eval_set(inter, target):
    """Build the fit data and ground truth for target in {"val", "test"}."""
    fit = inter[inter["split"].isin(FIT_SPLITS[target])]
    fit_pos = fit[fit["label"] == 1]
    catalog = np.sort(fit_pos["item_idx"].unique())
    known_users = fit_pos["user_idx"].unique()

    gt = inter[(inter["split"] == target) & (inter["label"] == 1)
               & inter["item_idx"].isin(catalog) & inter["user_idx"].isin(known_users)]
    gt_by_user = gt.groupby("user_idx")["item_idx"].apply(np.array)
    users = gt_by_user.index.to_numpy()

    seen_by_user = fit[fit["user_idx"].isin(users)].groupby("user_idx")["item_idx"].apply(np.array)
    return EvalSet(
        target=target, fit=fit, catalog=catalog, users=users,
        ground_truth=list(gt_by_user.values),
        seen=[seen_by_user.get(u, np.empty(0, dtype=np.int64)) for u in users],
        n_items=int(inter["item_idx"].max()) + 1,
    )
