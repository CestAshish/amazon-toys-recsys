"""Item-level features for the ranker, computed from interactions only."""
import numpy as np
import pandas as pd

COUNTS = ["i_pos_all", "i_pos_7d", "i_pos_14d", "i_pos_30d"]
COLUMNS = ["item_idx", *COUNTS, "i_avg_rating", "i_age_days", "i_price", "i_price_missing"]


def compute_item_features(fit, items, as_of):
    """One row per item_idx, sorted from 0 to n_items - 1."""
    fit = fit[fit["ts"] <= as_of]          # nothing after the end of the fit period
    pos = fit[fit["label"] == 1]
    n_items = int(items["item_idx"].max()) + 1
    feats = pd.DataFrame(index=pd.Index(np.arange(n_items), name="item_idx"))

    feats["i_pos_all"] = pos.groupby("item_idx").size()
    for days in (7, 14, 30):
        recent = pos[pos["ts"] > as_of - pd.Timedelta(days=days)]
        feats[f"i_pos_{days}d"] = recent.groupby("item_idx").size()

    by_item = fit.groupby("item_idx")
    feats["i_avg_rating"] = by_item["rating"].mean()    # from our data, not the metadata column
    feats["i_age_days"] = (as_of - by_item["ts"].min()).dt.days
    feats["i_price"] = items.set_index("item_idx")["price"]
    feats["i_price_missing"] = feats["i_price"].isna().astype(int)

    # items never seen in fit: 0 counts, average rating = overall mean, age 0
    feats[COUNTS] = feats[COUNTS].fillna(0).astype(int)
    feats["i_avg_rating"] = feats["i_avg_rating"].fillna(fit["rating"].mean())
    feats["i_age_days"] = feats["i_age_days"].fillna(0).astype(int)
    return feats.reset_index()[COLUMNS]
