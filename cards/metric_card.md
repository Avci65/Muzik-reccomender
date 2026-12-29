# Metric card

Every metric below is computed by `src/metrics.py`. The hand-computed examples were checked
against that code. K is the list length; the report uses K = 10 as the main setting.
Metrics are computed per user and then averaged over evaluated users, and over seeds
(mean and sample standard deviation, ddof = 1).

Notation: `R_K` is the first K distinct recommended items, `G` is the user's set of relevant
(held-out test) items, `H` is the user's history in the training data.

## Accuracy

### Recall@K
- **Definition.** Share of the user's relevant items that appear in the top K.
- **Formula.** `Recall@K = |R_K ∩ G| / |G|` (0 if `G` is empty).
- **Example.** Recommended `[5, 2, 9, 7, 1]`, relevant `{2, 7, 8}`, K = 5. Items 2 and 7 are hits,
  so Recall = 2 / 3 = **0.6667**.
- **Limits.** The denominator is `|G|`, not `min(|G|, K)`. A user with many relevant items can never
  reach 1.0 with K = 10, so absolute values look small (about 0.01 on LFM-BeyMS). Compare models,
  not the number against 1.

### NDCG@K (binary relevance)
- **Definition.** Rewards hits and rewards hits placed higher in the list.
- **Formula.** `DCG = Σ over hits of 1 / log2(rank + 1)`; `IDCG = Σ_{r=1..min(|G|,K)} 1 / log2(r + 1)`;
  `NDCG@K = DCG / IDCG`.
- **Example.** Same list. Hits at ranks 2 and 4: `DCG = 1/log2(3) + 1/log2(5) = 0.6309 + 0.4307 = 1.0616`.
  `|G| = 3`, so `IDCG = 1 + 0.6309 + 0.5 = 2.1309`. `NDCG = 1.0616 / 2.1309 =` **0.4982**.
- **Limits.** Relevance is binary (heard in the test period or not); play counts are not used.
  A song the user would like but never heard in the test period counts as a miss.

## Beyond accuracy

### AvgNormPop@K (lower = less popular recommendations)
- **Definition.** Mean popularity of the recommended items.
- **Formula.** Item popularity is `log1p(unique listeners)` min-max scaled to [0, 1] over the
  catalogue; `AvgNormPop@K` is its mean over the list.
- **Example.** Unique listeners `[0, 9, 99, 999]` give popularity `[0, 0.3333, 0.6667, 1.0]`.
  Recommending items 1 and 3 gives `(0.3333 + 1.0) / 2 =` **0.6667**.
- **Limits.** Popularity comes from listener counts in the data, not from the real world.
  A random list scores about 0.2 to 0.5 by construction, so low is not automatically good.
  Always read it together with NDCG.

### SelfInfoNovelty@K
- **Definition.** Mean self-information of the recommended items; higher means rarer songs.
- **Formula.** `-log2(max(1, n_i) / n_users)` per item, averaged over the list.
- **Example.** 1000 users; unique listeners `[1, 10, 100]` give `[9.9658, 6.6439, 3.3219]` bits.
  Items 0 and 2 give `(9.9658 + 3.3219) / 2 =` **6.6439**.
- **Limits.** Very rare songs can be rare because they are poor or obscure, not because they are good.

### Coverage@K
- **Definition.** Share of the catalogue that is recommended to at least one evaluated user.
- **Formula.** `|union of all lists| / |fit catalogue|`.
- **Example.** 3 distinct items recommended in total, catalogue of 100: **0.03**.
- **Limits.** Depends on catalogue size and on the number of evaluated users, so it is **not
  comparable across datasets** (Music4All-Onion has many users and few songs; LFM-BeyMS the opposite).
  Compare models inside one dataset only.

### DiscoveryProp@K
- **Definition.** Share of the list that the user has not already heard in the training data.
- **Formula.** `|{i in R_K : i not in H}| / |R_K|`.
- **Example.** List `[4, 5, 6, 7]`, history `{5, 7}`: 2 new items out of 4 = **0.5**.
- **Limits.** "New" means new to the training history only. A song the user heard elsewhere counts as new.
  A higher value is not a better recommendation; the repeat quota (RQ4) trades it against NDCG.

## Aggregation over seeds
- **Definition.** For each metric, the mean and the sample standard deviation across seeds.
- **Formula.** `std` uses ddof = 1 when there is more than one seed, and 0 for one seed.
- **Example.** NDCG@10 of 0.080, 0.082, 0.081 gives mean **0.081**, std **0.001**.
- **Limits.** The five seeds capture model randomness. They do not capture the variation between
  different users or data splits. User-level paired tests (Fig. 6) cover the user variation.

## What none of these metrics measure
They are offline metrics on historical listening. They do not measure whether a person
enjoys a list, trusts it, or would discover a new favourite. The demo lists are illustrations,
not evaluation results.
