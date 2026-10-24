# Amazon Toys & Games – Real-Time Recommendation System

An end-to-end recommender built on the **Amazon Reviews 2023 – Toys & Games** dataset, from raw data to a serving webapp with live inference. It covers popularity baselines, MF-BPR and two-tower retrieval, FAISS indexing, LightGBM re-ranking, and a FastAPI + PostgreSQL + Streamlit demo.

## Architecture

| Stage | Components |
|---|---|
| **Offline (batch)** | Data preparation → MF-BPR and two-tower training → item embeddings and FAISS index → LightGBM ranker → artifacts exported to the API |
| **Online (real time)** | User history from PostgreSQL → user tower → FAISS top-100 candidates → LightGBM re-ranking → top-10 served by FastAPI → Streamlit frontend |

## Dataset

[Amazon Reviews 2023](https://amazon-reviews-2023.github.io/) (McAuley Lab, UC San Diego), category Toys & Games.

| | Raw | Used |
|---|---|---|
| Reviews | 16.3M | 1,046,392 (966,306 positive) |
| Users | 8.1M | 177,029 |
| Products | 891K | 91,447 |
| Period | 1998 – 2023 | Jan 2021 – Sep 2023 |

The raw data is reduced in four steps: deduplication, the most recent 5M reviews, positives defined as rating ≥ 4, and an iterative 3-core filter. It is then split by time into **80% train / 10% validation / 10% test** (test period: March – September 2023). See `notebooks/01_data_prep_eda.ipynb` for the full analysis.

## Results

Test set, 22,397 users. Models are fitted on all data before the test period, and items a user has already reviewed are excluded.

| Model | Recall@20 | Recall@50 | NDCG@10 | Coverage@20 |
|---|---|---|---|---|
| Random | 0.0001 | 0.0005 | 0.0000 | 99.4% |
| Popularity (all history) | 0.0061 | 0.0103 | 0.0021 | 0.03% |
| Popularity (last 14 days) | **0.0109** | 0.0166 | **0.0058** | 0.03% |
| MF-BPR | 0.0100 | **0.0172** | 0.0028 | 1.08% |
| Two-tower | – | – | – | – |
| Two-tower + LightGBM | – | – | – | – |

The popularity window was tuned on the validation set. Recent popularity is nearly 3× better on NDCG@10 than all-time popularity, which reflects the strong seasonality and catalog churn of this category. MF-BPR (trained with recency-weighted sampling) matches recent popularity on recall and covers 41× more of the catalog, but ranks the relevant products lower (half the NDCG@10); re-ranking its candidates is the job of the LightGBM ranker.

## Repository structure

```
notebooks/
  01_data_prep_eda.ipynb   data cleaning, EDA, subsampling, time-based split
  02_baselines.ipynb       evaluation protocol, Random and Popularity baselines
  03_mf_bpr.ipynb          MF-BPR in PyTorch, tuning on validation, FAISS retrieval, candidates for the ranker
  05_ranking.ipynb         ranking features, LightGBM LambdaRank re-ranker, export for the API
recsys/                    shared package: data loading, evaluation protocol, metrics, baselines, FAISS retrieval
results/                   test metrics per model (CSV)
```

## Getting started

```bash
pip install -r requirements.txt
export RECSYS_DATA_DIR=/path/to/data/amazon_reviews_2023   # optional, default: data/amazon_reviews_2023
jupyter nbconvert --to notebook --execute --inplace notebooks/01_data_prep_eda.ipynb   # downloads ~2.6 GB, writes processed/
jupyter nbconvert --to notebook --execute --inplace notebooks/02_baselines.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/03_mf_bpr.ipynb        # ~1.5 h on an 8-core CPU
```

**Google Colab.** The notebooks detect Colab and use the shared Google Drive folder `amazon_reviews_2023` (data in `processed/`, exported models in `artifacts/`). Add it to My Drive with *Shared with me → Organize → Add shortcut*. The repository is private, so add a read-only GitHub token as the Colab secret `GITHUB_TOKEN`; notebooks that import `recsys` use it to clone the repository.

## Roadmap

| Component | Status |
|---|---|
| Data preparation, EDA, time-based split | Done |
| Evaluation protocol and baselines | Done |
| MF-BPR retrieval with FAISS | Done |
| Two-tower retrieval with FAISS | Next |
| Feature engineering and LightGBM ranker | Planned |
| Webapp (PostgreSQL, FastAPI, Streamlit, Docker Compose) | Planned |
| `ANALYSIS.md`: ablation, cold start, feature importance, latency | Planned |

## Team

| Member | Contribution |
|---|---|
| Rayyan Ahemad | Data preparation, exploratory analysis, time-based split; user and cross features, LightGBM ranker |
| Ashish | Evaluation protocol, metrics and baselines; MF-BPR retrieval and FAISS indexing; analysis |
| Arvind | Two-tower retrieval: model, training, evaluation and item embeddings |
| Paul | Webapp: PostgreSQL, FastAPI and Docker Compose; real-time user-tower inference, item-to-item similarity, item features |

## Acknowledgements

Dataset: Hou et al., *Bridging Language and Items for Retrieval and Recommendation* (2024), [amazon-reviews-2023.github.io](https://amazon-reviews-2023.github.io/).
