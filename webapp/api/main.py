"""Recommendation API.

Everything model-related is optional: if a file in ARTIFACT_DIR is missing, the endpoint that
needs it falls back to the popular list, so the app always answers.
"""
import os
import time
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

ART = Path(os.getenv("ARTIFACT_DIR", "artifacts"))
DATA = Path(os.getenv("DATA_DIR", "data/processed"))
DB_URL = os.environ["DATABASE_URL"]
rng = np.random.default_rng()


# ---------------------------------------------------------------- helpers
class Timer:
    def __init__(self):
        self.t0 = time.perf_counter()
        self.parts = {}

    @contextmanager
    def step(self, name):
        start = time.perf_counter()
        yield
        self.parts[name] = self.parts.get(name, 0) + (time.perf_counter() - start) * 1000

    def result(self):
        out = {k: round(v, 2) for k, v in self.parts.items()}
        out["total"] = round((time.perf_counter() - self.t0) * 1000, 2)
        return out


def card(row, score=None):
    d = {"item_idx": int(row["item_idx"]), "title": row["title"], "image_url": row["image_url"],
         "category": row["category_l2"], "store": row["store"], "price": row["price"]}
    if score is not None:
        d["score"] = round(float(score), 4)
    return d


def fetch_items(ids, scores=None):
    """Item cards in the same order as ids."""
    ids = [int(i) for i in ids]
    if not ids:
        return []
    with app.state.pool.connection() as conn:
        rows = conn.execute(
            "SELECT item_idx, title, image_url, category_l2, store, price FROM items WHERE item_idx = ANY(%s)",
            (ids,)).fetchall()
    by_id = {r["item_idx"]: r for r in rows}
    out = []
    for n, i in enumerate(ids):
        if i in by_id:
            out.append(card(by_id[i], None if scores is None else scores[n]))
    return out


def sample_top(ids, scores, k, pool=30, temp=0.5):
    """Variety on reload: sample k of the top `pool` with probability softmax(score / temp)."""
    ids, scores = np.asarray(ids)[:pool], np.asarray(scores, dtype=float)[:pool]
    p = np.exp((scores - scores.max()) / temp)
    p /= p.sum()
    pick = rng.choice(len(ids), size=min(k, len(ids)), replace=False, p=p)
    pick = pick[np.argsort(-scores[pick])]          # best first
    return ids[pick], scores[pick]


def user_history(user_idx):
    with app.state.pool.connection() as conn:
        return conn.execute(
            "SELECT item_idx, rating, ts FROM interactions WHERE user_idx = %s ORDER BY ts", (user_idx,)
        ).fetchall()


def popular_response(k, timer, exclude=()):
    pop = app.state.popularity
    if exclude:
        pop = pop[~pop["item_idx"].isin(exclude)]
    with timer.step("sampling"):
        ids, scores = sample_top(pop["item_idx"].to_numpy(), pop["score"].to_numpy(), k)
    with timer.step("db"):
        items = fetch_items(ids, scores)
    return {"model": "Popular right now", "items": items, "timings_ms": timer.result()}


def neighbours(item_idx, k):
    """Nearest items by embedding cosine: precomputed table first, live FAISS search second."""
    sim = app.state.similar
    if sim is not None and item_idx < len(sim[0]) and sim[0][item_idx][0] >= 0:
        return sim[0][item_idx][:k], sim[1][item_idx][:k]
    if app.state.index is not None and app.state.emb is not None and item_idx < len(app.state.emb):
        scores, ids = app.state.index.search(app.state.emb[item_idx:item_idx + 1], k + 1)
        keep = ids[0] != item_idx
        return ids[0][keep][:k], scores[0][keep][:k]
    return None


# ---------------------------------------------------------------- startup
@asynccontextmanager
async def lifespan(app):
    app.state.pool = ConnectionPool(DB_URL, min_size=1, max_size=5, kwargs={"row_factory": dict_row}, open=True)

    # popular list: Ashish's file if present, otherwise the last 14 days of likes in the database
    pop_file = ART / "popularity.parquet"
    if pop_file.exists():
        pop = pd.read_parquet(pop_file)
        if "positives" in pop.columns:
            pop = pop.sort_values("positives", ascending=False)
            pop["score"] = pop["positives"] / pop["positives"].max()
        else:
            pop["score"] = np.linspace(1, 0.1, len(pop))
        pop = pop[["item_idx", "score"]].head(300)
    else:
        with app.state.pool.connection() as conn:
            rows = conn.execute(
                "SELECT item_idx, count(*) AS positives FROM interactions WHERE rating >= 4 AND "
                "ts > (SELECT max(ts) FROM interactions) - interval '14 days' "
                "GROUP BY item_idx ORDER BY positives DESC LIMIT 300").fetchall()
        pop = pd.DataFrame(rows)
        pop["score"] = pop["positives"] / pop["positives"].max()
        pop = pop[["item_idx", "score"]]
    app.state.popularity = pop.reset_index(drop=True)

    # demo users: at least 5 likes, and at least 5 interactions in the test period
    test_start = None
    try:
        d = pd.read_parquet(DATA / "interactions.parquet", columns=["split", "timestamp"])
        test_start = pd.to_datetime(d.loc[d["split"] == "test", "timestamp"].min(), unit="ms")
    except Exception as e:
        print("test period not found, using the last 60 days:", e)
    with app.state.pool.connection() as conn:
        if test_start is None:
            test_start = conn.execute("SELECT max(ts) - interval '60 days' AS t FROM interactions").fetchone()["t"]
        app.state.demo_users = conn.execute(
            "SELECT i.user_idx, u.user_id, count(*) AS n_interactions, "
            "count(*) FILTER (WHERE i.ts >= %s) AS n_test FROM interactions i "
            "JOIN users u USING (user_idx) GROUP BY i.user_idx, u.user_id "
            "HAVING count(*) FILTER (WHERE i.ts >= %s) >= 5 AND count(*) FILTER (WHERE i.rating >= 4) >= 5 "
            "ORDER BY n_interactions DESC LIMIT 200", (test_start, test_start)).fetchall()

    # optional model files
    app.state.index = app.state.emb = app.state.similar = app.state.tower = None
    app.state.catalog = None
    try:
        import faiss
        app.state.index = faiss.read_index(str(ART / "faiss_items.index"))
        app.state.emb = np.load(ART / "item_embeddings.npy")
    except Exception as e:
        print("FAISS / embeddings not loaded:", e)
    try:
        s = pd.read_parquet(ART / "similar_items.parquet").sort_values(["item_idx", "rank"])
        n, width = int(s["item_idx"].max()) + 1, int(s["rank"].max())
        nbr, score = np.full((n, width), -1), np.zeros((n, width), dtype="float32")
        nbr[s["item_idx"], s["rank"] - 1] = s["neighbor_idx"]
        score[s["item_idx"], s["rank"] - 1] = s["score"]
        app.state.similar = (nbr, score)
    except Exception as e:
        print("similar_items not loaded:", e)
    try:
        from recsys.two_tower import encode_user, load_user_tower
        app.state.tower = load_user_tower(str(ART))
        app.state.encode_user = encode_user
    except Exception as e:
        print("user tower not loaded:", e)
    try:
        f = pd.read_parquet(ART / "item_features.parquet").sort_values("item_idx").reset_index(drop=True)
        app.state.catalog = set(f.loc[f["i_pos_all"] > 0, "item_idx"].tolist())
        app.state.item_feats = f
    except Exception as e:
        print("item_features not loaded:", e)

    # ranker: LightGBM model, its feature order, and the item table build_features reads (row = item_idx)
    app.state.ranker = None
    try:
        import json
        import lightgbm as lgb
        from recsys.features import build_features
        app.state.ranker = lgb.Booster(model_file=str(ART / "ranker.txt"))
        app.state.ranker_features = json.loads((ART / "ranker_features.json").read_text())
        app.state.build_features = build_features
        with app.state.pool.connection() as conn:
            rows = conn.execute("SELECT item_idx, category_l2, store, price FROM items ORDER BY item_idx").fetchall()
            # the demo clock: just after the last interaction in the database (the end of the test period)
            last = conn.execute("SELECT max(ts) AS t FROM interactions").fetchone()["t"]
        # plain NumPy-backed columns: build_features converts them to arrays on every request
        app.state.items = pd.DataFrame(rows).astype({"category_l2": object, "store": object, "price": float})
        app.state.now = pd.Timestamp(last) + pd.Timedelta(seconds=1)
        assert (app.state.items["item_idx"].to_numpy() == np.arange(len(app.state.items))).all()
    except Exception as e:
        app.state.ranker = None
        print("ranker not loaded:", e)
    yield
    app.state.pool.close()


app = FastAPI(title="Amazon Toys recommender", lifespan=lifespan)


# ---------------------------------------------------------------- endpoints
@app.get("/health")
def health():
    with app.state.pool.connection() as conn:
        n = conn.execute("SELECT count(*) AS n FROM interactions").fetchone()["n"]
    return {"status": "ok", "interactions": n,
            "two_tower": app.state.tower is not None, "faiss": app.state.index is not None,
            "ranker": app.state.ranker is not None, "similar_items": app.state.similar is not None}


@app.get("/recommendations/popular")
def popular(k: int = Query(10, ge=1, le=50)):
    return popular_response(k, Timer())


@app.get("/recommendations/user/{user_idx}")
def recommend(user_idx: int, k: int = Query(10, ge=1, le=50)):
    timer = Timer()
    with timer.step("db"):
        hist = user_history(user_idx)
    seen = {h["item_idx"] for h in hist}
    liked = [h["item_idx"] for h in hist if h["rating"] >= 4]
    if not liked or app.state.tower is None or app.state.index is None:
        return popular_response(k, timer, exclude=seen)

    with timer.step("user_tower"):
        vec = app.state.encode_user(app.state.tower, liked[-50:])
    with timer.step("faiss"):
        scores, ids = app.state.index.search(vec[None, :], 400)
    cat = app.state.catalog
    cand = [(int(i), float(s)) for i, s in zip(ids[0], scores[0])
            if i >= 0 and i not in seen and (cat is None or i in cat)][:100]
    if not cand:
        return popular_response(k, timer, exclude=seen)
    c_ids, c_scores = map(np.asarray, zip(*cand))
    model, rank_scores = "Two-tower", c_scores
    if app.state.ranker is not None:
        with timer.step("features"):
            X = app.state.build_features(pd.DataFrame(hist, columns=["item_idx", "rating", "ts"]), c_ids, c_scores,
                                         app.state.item_feats, app.state.items, app.state.now)
        with timer.step("ranker"):
            rank_scores = app.state.ranker.predict(X[app.state.ranker_features])
        order = np.argsort(-rank_scores, kind="stable")
        c_ids, c_scores, rank_scores = c_ids[order], c_scores[order], rank_scores[order]
        model = "Two-tower + LightGBM"
    with timer.step("sampling"):
        top_ids, _ = sample_top(c_ids, rank_scores, k)
    cosine = dict(zip(c_ids.tolist(), c_scores.tolist()))      # shown as the match score
    with timer.step("db"):
        items = fetch_items(top_ids, [cosine[int(i)] for i in top_ids])
    return {"model": model, "items": items, "timings_ms": timer.result()}


@app.get("/recommendations/user/{user_idx}/because-you-liked")
def because_you_liked(user_idx: int, k: int = Query(10, ge=1, le=50)):
    timer = Timer()
    with timer.step("db"):
        hist = user_history(user_idx)
    seen = {h["item_idx"] for h in hist}
    liked = [h["item_idx"] for h in hist if h["rating"] >= 4][-5:]
    if not liked:
        return popular_response(k, timer, exclude=seen)
    base = int(rng.choice(liked))
    nb = neighbours(base, 30)
    if nb is None:
        return popular_response(k, timer, exclude=seen)
    ids, scores = nb
    keep = [n for n, i in enumerate(ids) if i >= 0 and int(i) not in seen]
    if not keep:
        return popular_response(k, timer, exclude=seen)
    with timer.step("sampling"):
        top_ids, top_scores = sample_top(ids[keep], scores[keep], k)
    with timer.step("db"):
        items = fetch_items(top_ids, top_scores)
        based_on = fetch_items([base])
    return {"model": "Because you liked", "based_on": based_on[0] if based_on else None,
            "items": items, "timings_ms": timer.result()}


@app.get("/items/{item_idx}/similar")
def similar(item_idx: int, k: int = Query(10, ge=1, le=20)):
    timer = Timer()
    with timer.step("search"):
        nb = neighbours(item_idx, k)
    if nb is None:
        return popular_response(k, timer)
    with timer.step("db"):
        items = fetch_items(nb[0], nb[1])
    return {"model": "Embedding similarity", "items": items, "timings_ms": timer.result()}


@app.get("/items/{item_idx}")
def get_item(item_idx: int):
    items = fetch_items([item_idx])
    if not items:
        raise HTTPException(404, "item not found")
    return items[0]


@app.get("/users/sample")
def users_sample(n: int = Query(20, ge=1, le=50)):
    pool = app.state.demo_users
    pick = rng.choice(len(pool), size=min(n, len(pool)), replace=False)
    return [pool[i] for i in sorted(pick)]


@app.get("/users/{user_idx}/history")
def history(user_idx: int, limit: int = Query(20, ge=1, le=100)):
    with app.state.pool.connection() as conn:
        rows = conn.execute(
            "SELECT i.item_idx, i.rating, i.ts, t.title, t.image_url, t.category_l2, t.store, t.price "
            "FROM interactions i JOIN items t USING (item_idx) WHERE i.user_idx = %s "
            "ORDER BY i.ts DESC LIMIT %s", (user_idx, limit)).fetchall()
        total = conn.execute("SELECT count(*) AS n FROM interactions WHERE user_idx = %s", (user_idx,)).fetchone()["n"]
    items = [dict(card(r), rating=r["rating"], ts=r["ts"].isoformat()) for r in rows]
    return {"user_idx": user_idx, "n_interactions": total, "items": items}
