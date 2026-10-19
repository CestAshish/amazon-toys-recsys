"""Non-personalised baselines: Random and Popularity."""
import numpy as np
import pandas as pd

from .metrics import drop_seen


class RandomRecommender:
    """Uniformly random items from the catalog, never an item the user has already seen."""

    def __init__(self, seed=42):
        self.rng = np.random.default_rng(seed)

    def fit(self, eval_set):
        self.catalog = eval_set.catalog
        return self

    def recommend(self, seen, k):
        out = np.empty((len(seen), k), dtype=np.int64)
        for i, s in enumerate(seen):
            draw = self.rng.choice(self.catalog, size=k + len(s), replace=False)
            out[i] = draw[~np.isin(draw, s)][:k]
        return out


class PopularityRecommender:
    """Items ranked by number of positives in the fit data, optionally only over the last `window_days`."""

    def __init__(self, window_days=None):
        self.window_days = window_days

    def fit(self, eval_set):
        pos = eval_set.fit[eval_set.fit["label"] == 1]
        if self.window_days is not None:
            pos = pos[pos["ts"] > eval_set.fit_end - pd.Timedelta(days=self.window_days)]
        counts = pos["item_idx"].value_counts()          # sorted, most popular first
        self.ranking = counts.index.to_numpy()
        self.scores = counts.to_numpy()
        return self

    def recommend(self, seen, k):
        # Enough of the ranking to still have k items after removing the largest history.
        depth = k + max((len(s) for s in seen), default=0)
        return drop_seen(self.ranking[:depth], seen, k)
