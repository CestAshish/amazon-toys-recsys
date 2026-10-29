# Amazon Toys & Games – Real-Time Recommendation System

An end-to-end recommender built on the **Amazon Reviews 2023 – Toys & Games** dataset, from raw data to a webapp with live inference: popularity baselines, MF-BPR and two-tower retrieval written from scratch in PyTorch, FAISS indexing, a LightGBM LambdaRank re-ranker, and a PostgreSQL + FastAPI + React demo started with `docker compose up`.

![The webapp: popular items when logged out, then personalised rows, the latency of each stage, and similar items](docs/demo.gif)

## Results

Test set (March – September 2023), 22,397 users. Every model is tuned on the validation period, refitted on all data before the test period and evaluated once; products a user has already reviewed are never recommended.

| Model | Recall@20 | Recall@50 | NDCG@10 | Coverage@20 |
|---|---|---|---|---|
| Random | 0.0001 | 0.0005 | 0.0000 | 99.4% |
| Popularity (all history) | 0.0061 | 0.0103 | 0.0021 | 0.03% |
| Popularity (last 14 days) | 0.0109 | 0.0166 | 0.0058 | 0.03% |
| MF-BPR | 0.0100 | 0.0172 | 0.0028 | 1.08% |
| MF-BPR + LightGBM | 0.0125 | 0.0197 | 0.0065 | 2.28% |
| Two-tower | 0.0134 | 0.0243 | 0.0050 | **23.4%** |
| **Two-tower + LightGBM** (served) | **0.0179** | **0.0294** | **0.0088** | 15.8% |

The served pipeline is significantly better than every other model on all accuracy metrics (paired test over users): +33% Recall@20 and +77% NDCG@10 over the two-tower order, +64% Recall@20 and +52% NDCG@10 over recent popularity. The ablation, cold-start analysis, feature importance, latency breakdown and limitations are in **[ANALYSIS.md](ANALYSIS.md)**; the CSV files behind every number are in [`results/`](results/).

## Response time

Measured on the running Docker Compose stack (laptop CPU, 200 requests per endpoint after a warm-up; [`scripts/latency.py`](scripts/latency.py)).

| Page section | Model | Mean | p95 |
|---|---|---|---|
| Homepage, logged out | Popular right now (last 14 days) | 10 ms | 13 ms |
| Homepage, logged in: "For you" | Two-tower → FAISS top 100 → LightGBM | **30 ms** | 38 ms |
| Homepage row: "Because you liked X" | Embedding cosine (precomputed) | 11 ms | 13 ms |
| Item page: "Similar items" | Embedding cosine (precomputed) | 9 ms | 10 ms |

Server-side breakdown of the "For you" request: PostgreSQL 2.9 ms, user tower 0.6 ms, FAISS 3.5 ms, ranking features 11.3 ms, LightGBM 1.8 ms; 21.1 ms in total ([`results/latency.csv`](results/latency.csv)).

## Architecture

| Stage | Components |
|---|---|
| **Offline (notebooks)** | Data preparation and time split → MF-BPR and two-tower training → item embeddings, FAISS index, user tower → top-100 candidates → LightGBM ranker → artifacts for the API |
| **Online (per request)** | User history from PostgreSQL → user tower forward pass → FAISS top 100 → ranking features + LightGBM → sample 10 of the best 30 (varies on reload) → React frontend |

| Webapp section | Model | Endpoint |
|---|---|---|
| Homepage, not logged in | Popularity: most liked products of the last 14 days | `GET /recommendations/popular` |
| Homepage, logged in ("For you") | Two-tower → LightGBM re-ranking, computed live from the user's history | `GET /recommendations/user/{user_idx}` |
| Homepage row ("Because you liked X") | Nearest items (cosine on the two-tower item embeddings) of one liked product | `GET /recommendations/user/{user_idx}/because-you-liked` |
| Item page ("Similar items") | Nearest items by embedding cosine, precomputed | `GET /items/{item_idx}/similar` |

Every response says which model produced it, and the user tower takes the user's **history** (last 50 liked products) rather than a user id, so a user is embedded from their interactions as they are in the database at request time, including test-period interactions the model never saw. Each row of the app has a *how it works* panel that shows the model and the time spent in every stage of that request. The interactive API documentation is at http://localhost:8000/docs.

## Dataset

[Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) (McAuley Lab, UC San Diego), category Toys & Games.

| | Raw | Used |
|---|---|---|
| Reviews | 16.3M | 1,046,392 (966,306 positive) |
| Users | 8.1M | 177,029 |
| Products | 891K | 91,447 |
| Period | 1998 – 2023 | Jan 2021 – Sep 2023 |

The raw data is reduced in four steps: deduplication, the most recent 5M reviews, positives defined as rating ≥ 4, and an iterative 3-core filter. It is then split by time into **80% train / 10% validation / 10% test** (validation from 9 January 2023, test from 1 March 2023). See `notebooks/01_data_prep_eda.ipynb` for the full analysis.

## Repository structure

```
notebooks/
  01_data_prep_eda.ipynb   cleaning, EDA, subsampling, time-based split
  02_baselines.ipynb       evaluation protocol, Random and Popularity baselines
  03_mf_bpr.ipynb          MF-BPR from scratch, tuning on validation, FAISS retrieval, candidates
  04_two_tower.ipynb       two-tower model from scratch (in-batch softmax, logQ), FAISS, exports for the API
  05_ranking.ipynb         20 ranking features, LightGBM LambdaRank, ablation, feature importance
  06_analysis.ipynb        final comparison with paired tests, candidate pool, cold start
recsys/                    shared package: data and evaluation protocol, metrics, baselines, FAISS retrieval,
                           two-tower model, ranking and item features (used by the notebooks and the API)
webapp/api/                FastAPI service (loads the models at startup, real-time pipeline)
webapp/web/                React frontend (Vite), served by nginx, which forwards /api to the API
db/                        PostgreSQL schema and loader
scripts/                   item features, similar items, latency measurement
results/                   every metric reported in this README and in ANALYSIS.md (CSV)
ANALYSIS.md                ablation, cold start, feature importance, latency, limitations, final table
```

## Getting started

### 1. Data and models (notebooks)

```bash
pip install -r requirements.txt
export RECSYS_DATA_DIR=/path/to/amazon_reviews_2023    # default: data/amazon_reviews_2023
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 01_data_prep_eda.ipynb   # downloads ~2.6 GB, writes processed/
jupyter nbconvert --to notebook --execute --inplace 02_baselines.ipynb
jupyter nbconvert --to notebook --execute --inplace 03_mf_bpr.ipynb          # ~1.5 h on an 8-core CPU
jupyter nbconvert --to notebook --execute --inplace 04_two_tower.ipynb       # GPU recommended (Colab T4)
cd .. && PYTHONPATH=. python scripts/build_item_features.py "$RECSYS_DATA_DIR/processed" "$RECSYS_DATA_DIR/artifacts"
cd notebooks
jupyter nbconvert --to notebook --execute --inplace 05_ranking.ipynb         # ~15 min on CPU
jupyter nbconvert --to notebook --execute --inplace 06_analysis.ipynb
cd .. && python scripts/build_similar_items.py "$RECSYS_DATA_DIR/artifacts"
```

Each notebook reads `processed/` and writes its models to `artifacts/` inside the data folder, and its metrics to `results/`. **Google Colab:** the notebooks detect Colab and use the shared Google Drive folder `amazon_reviews_2023` (add it to My Drive with *Shared with me → Organize → Add shortcut*). The repository is private, so add a read-only GitHub token as the Colab secret `GITHUB_TOKEN`; the notebooks use it to clone the repository.

### 2. Webapp

The API reads the processed data and the exported artifacts (`faiss_items.index`, `item_embeddings.npy`, `user_tower.pt`, `two_tower_config.json`, `ranker.txt`, `ranker_features.json`, `item_features.parquet`, `similar_items.parquet`). Point Docker Compose at them with a `.env` file in the repository root (or put them in `./data/processed` and `./artifacts`, the defaults):

```bash
PROCESSED_DIR=/path/to/amazon_reviews_2023/processed
ARTIFACTS_DIR=/path/to/amazon_reviews_2023/artifacts
```

Then:

```bash
docker compose up --build
```

The first start loads the 1M interactions into PostgreSQL (about a minute), then starts the API and the frontend. Open **http://localhost:3000** for the app and **http://localhost:8000/docs** for the API. To measure the response times: `python scripts/latency.py`.

## Team

| Member | Contribution |
|---|---|
| Rayyan Ahemad | Data preparation, exploratory analysis, subsampling and time-based split; ranking features (`recsys/features.py`), LightGBM LambdaRank ranker, ablation and feature importance (notebooks 01, 05) |
| Ashish | Evaluation protocol, metrics and baselines; MF-BPR with recency-weighted sampling; shared FAISS retrieval module; model comparison, paired significance tests, cold-start analysis; `ANALYSIS.md` (notebooks 02, 03, 06) |
| Arvind | Two-tower model with history-based user tower and logQ-corrected in-batch softmax; tuning, embeddings, FAISS index and user-tower export (notebook 04) |
| Paul | Webapp: PostgreSQL schema and loader, FastAPI service and endpoints, Docker Compose; real-time user-tower inference, item features, item-to-item similarity, latency measurement |

## Acknowledgements

Dataset: Hou et al., *Bridging Language and Items for Retrieval and Recommendation* (2024), [amazon-reviews-2023.github.io](https://amazon-reviews-2023.github.io/).
