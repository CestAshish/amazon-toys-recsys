"""Ranking features for the LightGBM ranker, shared by notebook 05 and the API.

One function, ``build_features``, turns one user's history and their retrieval candidates into a feature
matrix. The notebook calls it to build the training data and the API calls it at request time, so the
features the ranker sees online are exactly the ones it was trained on.

Every feature is computable at request time from the user's history (PostgreSQL), the item table and the
item feature table, and only uses interactions strictly before ``now``. The metadata columns
``average_rating`` and ``rating_number`` are never used: they were scraped after the test period.

Expected inputs:

* ``history``: one user's interactions, columns ``item_idx``, ``rating``, ``ts`` (any order, all ratings).
* ``items``: ``processed/items.parquet``, one row per item, row i = item_idx i.
* ``item_feats``: the item feature table (``item_features*.parquet``), one row per item, row i = item_idx i,
  with the columns of ``ITEM_FEATURES``.
"""
import numpy as np
import pandas as pd

USER_FEATURES = ["u_n_reviews", "u_avg_rating", "u_share_low", "u_days_since_last", "u_n_categories"]
ITEM_FEATURES = ["i_pos_all", "i_pos_7d", "i_pos_14d", "i_pos_30d", "i_avg_rating", "i_age_days",
                 "i_price", "i_price_missing"]
CROSS_FEATURES = ["retrieval_score", "retrieval_rank", "cat_affinity", "same_brand_before", "price_ratio"]
TIME_FEATURES = ["month", "dayofweek"]
FEATURES = USER_FEATURES + ITEM_FEATURES + CROSS_FEATURES + TIME_FEATURES   # saved to ranker_features.json

LOW_RATING = 3   # ratings <= 3 are not positives (rating >= 4 is a like)


def build_features(history: pd.DataFrame, cand_items: np.ndarray, cand_scores: np.ndarray,
                   item_feats: pd.DataFrame, items: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """history: one user's past interactions (columns item_idx, rating, ts).
    cand_items, cand_scores: the user's candidates best first (no -1 padding), and their retrieval scores.
    Returns one row per candidate, columns in the order of FEATURES (saved to ranker_features.json)."""
    cand_items = np.asarray(cand_items, dtype=np.int64)
    n = len(cand_items)
    history = history[history["ts"] < now]          # never look at the future, even if the caller passes it
    hist_items = history["item_idx"].to_numpy()
    ratings = history["rating"].to_numpy(dtype=float)

    category = items["category_l2"].to_numpy()
    store = items["store"].to_numpy()
    price = items["price"].to_numpy(dtype=float)
    hist_cat = category[hist_items]
    hist_cat = hist_cat[pd.notna(hist_cat)]
    hist_price = price[hist_items]
    hist_price = hist_price[~np.isnan(hist_price)]

    # User: the same value repeated on every candidate row. NaN when the history is empty.
    n_reviews = len(hist_items)
    user = {
        "u_n_reviews": n_reviews,
        "u_avg_rating": ratings.mean() if n_reviews else np.nan,
        "u_share_low": (ratings <= LOW_RATING).mean() if n_reviews else np.nan,
        "u_days_since_last": (now - history["ts"].max()).total_seconds() / 86400 if n_reviews else np.nan,
        "u_n_categories": len(set(hist_cat)),
    }

    # Item: looked up by position, row = item_idx.
    item = item_feats[ITEM_FEATURES].iloc[cand_items].to_numpy(dtype=float)

    # Cross: how the candidate relates to this user's history.
    cand_cat = category[cand_items]
    cat_share = pd.Series(hist_cat).value_counts() / n_reviews if n_reviews else pd.Series(dtype=float)
    cat_affinity = pd.Series(cand_cat).map(cat_share).fillna(0.0).to_numpy()
    hist_stores = store[hist_items]
    same_brand = np.isin(store[cand_items], hist_stores[pd.notna(hist_stores)])
    user_price = hist_price.mean() if len(hist_price) else np.nan
    price_ratio = price[cand_items] / user_price      # NaN when either price is unknown: LightGBM handles it

    out = pd.DataFrame(item, columns=ITEM_FEATURES)
    for name, value in user.items():
        out[name] = value
    out["retrieval_score"] = np.asarray(cand_scores, dtype=float)
    out["retrieval_rank"] = np.arange(1, n + 1)
    out["cat_affinity"] = cat_affinity
    out["same_brand_before"] = same_brand.astype(int)
    out["price_ratio"] = price_ratio
    out["month"] = now.month
    out["dayofweek"] = now.dayofweek
    return out[FEATURES]
