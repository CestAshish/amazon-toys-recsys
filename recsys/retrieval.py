"""Embedding retrieval with FAISS, shared by MF-BPR, the two-tower model and the webapp.

Item vectors are indexed with an exact inner-product index (row i = item_idx i). With L2-normalised
item vectors the score is a cosine similarity up to the norm of the query. ``retrieve`` turns raw
search results into candidate lists that follow the evaluation protocol: only catalog items, never
an item the user has already seen, padded with -1 / -inf when too few items are left.

Typical use::

    index = build_index(item_vecs)
    cand_items, cand_scores = retrieve(index, user_vecs, val_set)
    evaluate(cand_items[:, :50], val_set)
"""
import sys

import faiss
import numpy as np


def gpu_available() -> bool:
    """True when FAISS was installed with GPU support (faiss-gpu-cu12) and can actually use a GPU.

    Some CPU-only builds (for example on macOS) expose the GPU symbols, so the check moves a tiny
    index to the GPU instead of trusting them. FAISS has no GPU support on macOS at all."""
    if sys.platform == "darwin" or not hasattr(faiss, "StandardGpuResources"):
        return False
    try:
        if faiss.get_num_gpus() < 1:
            return False
        faiss.index_cpu_to_all_gpus(faiss.IndexFlatIP(1))
        return True
    except Exception:
        return False


def build_index(item_vecs: np.ndarray, use_gpu: bool = False) -> faiss.IndexFlatIP:
    """item_vecs: float32 (n_items, d), row = item_idx, L2-normalised. Returns an inner-product index.

    use_gpu=True puts the index on the GPU(s) for fast evaluation on Colab. A GPU index cannot be
    saved with faiss.write_index: build with use_gpu=False for the exported index."""
    item_vecs = np.ascontiguousarray(item_vecs, dtype=np.float32)
    index = faiss.IndexFlatIP(item_vecs.shape[1])
    index.add(item_vecs)
    if use_gpu:
        index = faiss.index_cpu_to_all_gpus(index)
    return index


def search(index, query_vecs: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """Returns (scores, item_idx), both (n_queries, k), best first. Empty slots are -1 / -inf."""
    query_vecs = np.ascontiguousarray(np.atleast_2d(query_vecs), dtype=np.float32)
    scores, items = index.search(query_vecs, k)
    scores[items < 0] = -np.inf              # FAISS pads with -1 when k > index.ntotal
    return scores, items.astype(np.int64)


def retrieve(index, user_vecs, eval_set, n_candidates=100, search_k=400, batch_size=8192):
    """For each user in eval_set.users (same order): search search_k items, drop items not in
    eval_set.catalog and items in eval_set.seen[i], keep the first n_candidates.
    Returns (cand_items, cand_scores): (n_users, n_candidates), padded with -1 / -inf."""
    n_users = len(eval_set.users)
    if len(user_vecs) != n_users:
        raise ValueError(f"user_vecs has {len(user_vecs)} rows, eval_set has {n_users} users")
    search_k = max(search_k, n_candidates)

    in_catalog = np.zeros(max(eval_set.n_items, index.ntotal), dtype=bool)
    in_catalog[eval_set.catalog] = True

    cand_items = np.full((n_users, n_candidates), -1, dtype=np.int64)
    cand_scores = np.full((n_users, n_candidates), -np.inf, dtype=np.float32)
    for start in range(0, n_users, batch_size):
        scores, items = search(index, user_vecs[start:start + batch_size], search_k)
        valid = items >= 0
        valid[valid] = in_catalog[items[valid]]
        for j in range(len(items)):
            i = start + j
            keep = valid[j] & ~np.isin(items[j], eval_set.seen[i])
            kept_items = items[j][keep][:n_candidates]
            cand_items[i, :len(kept_items)] = kept_items
            cand_scores[i, :len(kept_items)] = scores[j][keep][:n_candidates]
    return cand_items, cand_scores
