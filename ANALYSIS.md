# Analysis

Results of the Amazon Reviews 2023 – Toys & Games recommender, from the baselines to the served pipeline (two-tower retrieval, then LightGBM re-ranking). Every number below comes from a file in [`results/`](results/); the notebooks that produce them are listed under each section.

**Protocol (shared by every model).** Interactions are split by time: train before 9 January 2023, validation until 1 March 2023, test until 12 September 2023. A positive is a rating of 4 or 5. Models are tuned on validation (fitted on train), then refitted once on train + validation and evaluated once on test. The test set has **22,397 users** with at least one positive in the test period on a product known before it; products a user has already reviewed are never recommended. Each model returns 50 products per user. Coverage@20 is the share of the 88,373 catalog products that appear in at least one top-20 list. Intervals are 95% confidence intervals over users (±1.96 standard errors).

## 1. Final comparison

All methods, all metrics, test set. Sources: [`comparison.csv`](results/comparison.csv), [`ablation.csv`](results/ablation.csv) (MF-BPR + LightGBM).

| Model | Recall@20 | Recall@50 | NDCG@10 | Coverage@20 |
|---|---|---|---|---|
| Random | 0.0001 ± 0.0001 | 0.0005 | 0.0000 ± 0.0000 | 99.4% |
| Popularity (all history) | 0.0061 ± 0.0009 | 0.0103 | 0.0021 ± 0.0004 | 0.03% |
| Popularity (last 14 days) | 0.0109 ± 0.0011 | 0.0166 | 0.0058 ± 0.0007 | 0.03% |
| MF-BPR | 0.0100 ± 0.0011 | 0.0172 | 0.0028 ± 0.0004 | 1.08% |
| MF-BPR + LightGBM | 0.0125 | 0.0197 | 0.0065 | 2.28% |
| Two-tower | 0.0134 ± 0.0013 | 0.0243 | 0.0050 ± 0.0006 | **23.4%** |
| **Two-tower + LightGBM** (served) | **0.0179** ± 0.0015 | **0.0294** | **0.0088** ± 0.0009 | 15.8% |

Because all models are scored on the same users, differences are tested on the per-user difference (paired test, [`comparison_paired.csv`](results/comparison_paired.csv)):

| A − B | Recall@20 | Recall@50 | NDCG@10 |
|---|---|---|---|
| Two-tower + LightGBM − Two-tower | +0.0045 ± 0.0013 (+33%) | +0.0051 ± 0.0013 (+21%) | +0.0038 ± 0.0009 (+77%) |
| Two-tower + LightGBM − Popularity (14 days) | +0.0070 ± 0.0017 (+64%) | +0.0128 ± 0.0022 (+77%) | +0.0030 ± 0.0009 (+52%) |
| Two-tower − Popularity (14 days) | +0.0025 ± 0.0016 (+23%) | +0.0077 ± 0.0021 (+46%) | −0.0008 ± 0.0009 (not significant) |
| Two-tower − MF-BPR | +0.0034 ± 0.0014 (+34%) | +0.0071 ± 0.0019 (+42%) | +0.0021 ± 0.0007 (+75%) |
| Popularity (14 days) − MF-BPR | +0.0009 ± 0.0014 (not significant) | −0.0006 ± 0.0017 (not significant) | +0.0029 ± 0.0008 (+103%) |

**What we see.**

* **The served pipeline is the best model on every accuracy metric**, and every one of its gains is significant: +33% Recall@20 and +77% NDCG@10 over the two-tower order, +64% Recall@20 and +52% NDCG@10 over recent popularity.
* **Recent popularity is a strong baseline.** Popularity over the last 14 days (window chosen on validation) is nearly 3× better than all-time popularity on NDCG@10, and as good as MF-BPR on recall. The category is seasonal (December peaks, spring and summer products in the test period) and churns fast: 25% of test positives are on products that did not exist before March 2023. *What sells now* is a signal that pure collaborative filtering does not see.
* **The two-tower model is the best retriever**: significantly above popularity and MF-BPR on recall, and with 23% catalog coverage instead of 0.03% and 1%. On NDCG@10 it ties with popularity. The decisive design choice was the **logQ correction** of in-batch negatives (validation Recall@20 0.0035 → 0.0095 with the same settings): without it, popular products appear as negatives in almost every batch and get pushed down.
* **MF-BPR** needed recency too: sampling positives with a weight that halves every 90 days was its best change on validation (Recall@20 0.0082 → 0.0097). It matches popularity on recall but ranks the right products lower (half the NDCG@10).
* **Absolute values are small for every model** because the task is hard: 100 or fewer slots among 88,373 products, for users of whom half have reviewed at most 3 products. The candidate pool sets a hard ceiling: the products users went on to like are in the two-tower top 100 for only 3.8% of cases (MF-BPR 2.7%).

## 2. Ablation: retrieval only vs + ranking

The same ranker (20 features, LambdaRank, trained on validation-period labels, applied once to test) re-orders the top-100 candidates of each retriever. Source: [`ablation.csv`](results/ablation.csv), notebook `05_ranking.ipynb`.

| Retriever | Ranker | NDCG@10 | Recall@20 | Recall@50 | Coverage@20 |
|---|---|---|---|---|---|
| MF-BPR | – | 0.0028 | 0.0100 | 0.0172 | 1.08% |
| MF-BPR | LightGBM | 0.0065 (+130%) | 0.0125 (+25%) | 0.0197 (+15%) | 2.28% |
| Two-tower | – | 0.0050 | 0.0134 | 0.0243 | 23.4% |
| Two-tower | LightGBM | **0.0088** (+77%) | **0.0179** (+33%) | **0.0294** (+21%) | 15.8% |

* **Re-ranking helps both retrievers by the same absolute amount** (+0.0037 and +0.0038 NDCG@10), so the ranker is a stage of its own, not a fix for one weak retriever. The two pipelines end at different levels because of their candidate pools: a liked product is among the 100 candidates for 7.5% of test users with the two-tower model, 5.7% with MF-BPR.
* **The gain comes from new information, not from re-fitting the retrieval score.** On held-out validation users, a ranker that only sees the retrieval score and rank does slightly worse than the retrieval order (NDCG@10 inside the candidates 0.085 vs 0.094), while the full ranker reaches 0.177.
* **Feature groups** (each removed in turn, scored on held-out validation users, NDCG@10 inside the candidates): all features 0.177; without item features 0.121; without cross features (other than the retrieval score) 0.147; without user features 0.163; without time features 0.177.
* **Coverage moves toward a middle ground**: the ranker narrows the two-tower lists (23% → 16%) and widens the MF-BPR lists (1.1% → 2.3%), because it mixes each retriever's taste with recent-popularity features.

## 3. Cold start: performance by user activity

Test users grouped by the number of products they had reviewed before the test period. Source: [`cold_start.csv`](results/cold_start.csv) (with 95% intervals), notebook `06_analysis.ipynb`. Best value per row in bold.

**Recall@20**

| Interactions | Users | Popularity (14 days) | MF-BPR | Two-tower | Two-tower + LightGBM |
|---|---|---|---|---|---|
| 1–3 | 11,534 | 0.0057 | 0.0093 | 0.0125 | **0.0161** |
| 4–5 | 3,415 | 0.0083 | 0.0082 | 0.0119 | **0.0165** |
| 6–10 | 3,268 | 0.0160 | 0.0110 | 0.0140 | **0.0204** |
| 11–20 | 2,195 | 0.0225 | 0.0126 | 0.0191 | **0.0237** |
| 20+ | 1,985 | **0.0244** | 0.0128 | 0.0144 | 0.0200 |

**NDCG@10**

| Interactions | Users | Popularity (14 days) | MF-BPR | Two-tower | Two-tower + LightGBM |
|---|---|---|---|---|---|
| 1–3 | 11,534 | 0.0028 | 0.0023 | 0.0044 | **0.0075** |
| 4–5 | 3,415 | 0.0039 | 0.0031 | 0.0044 | **0.0065** |
| 6–10 | 3,268 | 0.0078 | 0.0034 | 0.0046 | **0.0099** |
| 11–20 | 2,195 | 0.0120 | 0.0037 | 0.0067 | **0.0129** |
| 20+ | 1,985 | **0.0161** | 0.0036 | 0.0077 | 0.0140 |

![Recall@20 and NDCG@10 by user activity](docs/cold_start.png)

* **Personalisation matters most for near-cold users**, the majority here (51% of test users have 1–3 interactions). For them the full pipeline has 2.8× the Recall@20 of popularity and 2.7× its NDCG@10; even the two-tower retriever alone doubles popularity's recall. The two-tower user tower encodes a user from the products they liked, so three reviews are already a usable query.
* **For the most active users, popularity is hard to beat.** With 20+ interactions, 14-day popularity has a clearly higher Recall@20 than both retrievers (0.0244 vs 0.0144 for two-tower, intervals do not overlap). Heavy reviewers keep reviewing what is trending right now, which is exactly the popularity list. This is the opposite of the textbook expectation that personalised models gain most from long histories.
* **The ranker reconciles the two regimes.** With recent-popularity features next to the retrieval score, the full pipeline is best in every group up to 20 interactions, and only slightly behind popularity for 20+ users (Recall@20 0.0200 vs 0.0244, NDCG@10 0.0140 vs 0.0161; both within the overlap of the 95% intervals). It is the only model that is good for every group, which also answers the fairness question of the brief: no activity group is left with a model worse than the baseline by more than the noise.

## 4. Feature importance

Importance by gain in the served ranker (Two-tower + LightGBM, 46 trees). Source: [`feature_importance.csv`](results/feature_importance.csv).

| Group | Share of gain | Features (share of total gain) |
|---|---|---|
| Item | 49% | `i_pos_30d` 9.7%, `i_age_days` 8.2%, `i_pos_all` 7.8%, `i_price` 7.4%, `i_avg_rating` 6.8%, `i_pos_14d` 5.3%, `i_pos_7d` 3.3%, `i_price_missing` 0% |
| Cross | 36% | `retrieval_rank` 9.6%, `price_ratio` 7.2%, `retrieval_score` 6.9%, `same_brand_before` 6.1%, `cat_affinity` 6.0% |
| User | 16% | `u_days_since_last` 6.3%, `u_n_reviews` 3.1%, `u_avg_rating` 2.5%, `u_n_categories` 1.9%, `u_share_low` 1.8% |
| Time | 0% | `month` 0%, `dayofweek` 0% |

![Top 15 ranking features by gain](docs/feature_importance.png)

* **The top feature is popularity over the last 30 days**, and item age is third: the ranker re-introduces *when* products sell, which neither retriever models. This is the same signal that made 14-day popularity a strong baseline.
* **The retriever's own rank and score stay important** (second and seventh): the ranker refines the retrieval order rather than replacing it.
* **Personal fit features matter:** price relative to what the user usually pays, and whether they bought from the same brand before, together carry 13% of the gain.
* **`month` and `dayofweek` are unused**: all training rows share one request time (the start of the validation period), so they are constant offline. They are kept because the API computes them, and they would become useful with training data from several request times.
* **Leakage guard:** the metadata columns `average_rating` and `rating_number` were scraped after the test period and are never used; `i_avg_rating` is recomputed from the fit interactions only, and every feature uses only data before the request time.

## 5. Latency breakdown

Measured on the running Docker Compose stack (laptop, 8-core CPU, Docker Desktop), 200 requests to the personalised endpoint after a warm-up, for the 20 demo users. Sources: [`latency.csv`](results/latency.csv) (server-side timings returned by the API) and [`latency_endpoints.csv`](results/latency_endpoints.csv) (HTTP round trip from the client); script `scripts/latency.py`.

| Component (`/recommendations/user/{id}`) | Mean (ms) | p95 (ms) |
|---|---|---|
| PostgreSQL (user history + item cards, 2 queries) | 2.9 | 3.8 |
| User tower (forward pass over the last 50 liked products) | 0.6 | 0.9 |
| FAISS (exact inner product, top 400 of 91,447 → 100 unseen candidates) | 3.5 | 4.3 |
| Ranking features (`build_features`, 100 candidates × 20 features) | 11.3 | 15.0 |
| LightGBM (scoring 100 candidates) | 1.8 | 2.7 |
| Sampling the 10 shown products (temperature 0.5) | 0.2 | 0.3 |
| **Total, server side** | **21.1** | **25.4** |
| HTTP round trip (client) | 28.1 | 32.7 |

| Page section | Model | Mean (ms) | p95 (ms) |
|---|---|---|---|
| Homepage, logged out | Popularity (14 days) | 10.4 | 12.8 |
| Homepage, logged in: "For you" | Two-tower + LightGBM | 30.3 | 38.3 |
| Homepage row: "Because you liked X" | Embedding cosine (precomputed) | 10.9 | 13.1 |
| Item page: "Similar items" | Embedding cosine (precomputed) | 8.6 | 10.3 |

* **The full real-time pipeline answers in about 21 ms on the server and 30 ms end to end**, so no part of the page needs caching.
* **Feature building is half of the server time**, and it is pandas overhead on a 100-row table rather than computation; it would be the first thing to vectorise (precomputed per-item arrays instead of DataFrame lookups) if traffic grew. The models themselves (user tower, FAISS, LightGBM) take 6 ms together.
* **Two configuration fixes mattered more than any model choice.** FAISS, PyTorch and LightGBM default to all CPU threads; for one query of one user, thread start-up costs more than it saves, and FAISS took about 40 ms instead of 4 ms. The API therefore runs with `OMP_NUM_THREADS=1`. The item table is also converted once at startup to NumPy-backed columns, instead of on every request.

## 6. Limitation and how we would address it

**The candidate pool caps the whole system.** The ranker can only re-order what retrieval returns, and the products a user goes on to like are in their two-tower top 100 in only 3.8% of cases (Recall@100); only 7.5% of test users have at least one liked product among their candidates. Every gain of the ranker happens inside that ceiling, and the ranker also has few training groups for the same reason (1,911 of 26,758 validation users have a positive candidate, of which 1,519 are used for training).

**What we would do with more time: multi-source retrieval.** The two retrievers find very different products: MF-BPR and the two-tower model share only 15.5 of their 100 candidates on average, and none at all for 14% of users. The union of both lists (185 candidates per user) reaches a Recall@100 of **5.5%, 44% above the two-tower model alone** (notebook `06_analysis.ipynb`, section 4). Feeding that union, plus the top of the 14-day popularity list, to the same ranker would raise the ceiling with no new model, and would also give the ranker more training groups. The cost is about twice as many candidates to score; with the latencies above (11 ms of features and 2 ms of LightGBM for 100 candidates) the request would stay under 50 ms. A second step would make the user tower recency-aware (a weighted mean of the history instead of a plain mean), since recency was the single most useful signal for every other model in this project.

**Other limitations, for completeness.**

* The ranker is trained at a single request time, so it cannot learn seasonality (`month` has no effect). Training on weekly snapshots would fix this.
* New products with few reviews have a weakly trained id embedding (and 3,074 products with no positive before the test period have an untrained one); their vector comes mostly from their category, so their similar-item lists are weaker. For example, a chess set with 3 reviews in its first 28 days gets generic games and fidget toys as neighbours. Adding the title text to the item tower would give such products a meaningful vector from day one.
* The webapp's clock is the end of the dataset (September 2023), and the item features are those of the end of the validation period: this mirrors the offline test exactly, but a deployed system would refresh the item features daily.
