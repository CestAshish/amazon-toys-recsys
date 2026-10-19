"""Ranking metrics. Every recommender returns a (n_users, K) array of item_idx, best first, -1 = empty slot."""
import numpy as np
import pandas as pd


def drop_seen(candidates, seen, k):
    """Keep the first k candidates of each row that the user has not already seen.

    candidates: (n_users, C) array or a single (C,) ranking shared by all users.
    seen: list of arrays, one per user.
    """
    shared = candidates.ndim == 1
    out = np.full((len(seen), k), -1, dtype=np.int64)
    for i, s in enumerate(seen):
        row = candidates if shared else candidates[i]
        kept = row[~np.isin(row, s)][:k]
        out[i, :len(kept)] = kept
    return out


def hits_matrix(recs, ground_truth):
    """hits[i, r] = True if the item at rank r for user i is relevant."""
    hits = np.zeros(recs.shape, dtype=bool)
    for i, gt in enumerate(ground_truth):
        hits[i] = np.isin(recs[i], gt)
    return hits


def per_user_metrics(recs, ground_truth, ks_recall=(20, 50), ks_ndcg=(10,)):
    """One row per user, one column per metric. Averaging the columns gives the reported metrics."""
    hits = hits_matrix(recs, ground_truth)
    n_rel = np.array([len(g) for g in ground_truth])
    out = {}
    for k in ks_recall:
        if k <= recs.shape[1]:
            out[f"Recall@{k}"] = hits[:, :k].sum(1) / n_rel
    discounts = 1.0 / np.log2(np.arange(2, recs.shape[1] + 2))
    for k in ks_ndcg:
        if k <= recs.shape[1]:
            dcg = (hits[:, :k] * discounts[:k]).sum(1)
            idcg = np.cumsum(discounts[:k])[np.minimum(n_rel, k) - 1]   # ideal: all relevant items on top
            out[f"NDCG@{k}"] = dcg / idcg
    return pd.DataFrame(out)


def catalog_coverage(recs, catalog_size, k):
    """Share of the catalog recommended at least once in the top-k lists."""
    top = recs[:, :k]
    return len(np.unique(top[top >= 0])) / catalog_size


def evaluate(recs, eval_set, ks_recall=(20, 50), ks_ndcg=(10,), coverage_k=20):
    """Average metrics over the evaluated users plus catalog coverage of the top-`coverage_k` lists."""
    res = per_user_metrics(recs, eval_set.ground_truth, ks_recall, ks_ndcg).mean()
    res[f"Coverage@{coverage_k}"] = catalog_coverage(recs, len(eval_set.catalog), coverage_k)
    return res
