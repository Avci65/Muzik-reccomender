# Leave-One-Out Ablation Summary — `music4all_onion`
- Seeds: `[42, 123, 2026, 7, 999]` | Base CF: `log` | `lambda1=0.2`, `beta=0.5`, `gamma=0.1` | Taste: `universal_mean_pop_pct_u`

| Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 | Cov@10 |
| :--- | :---: | :---: | :---: | :---: |
| `als_raw` | 0.0920 ± 0.0002 | 0.0330 ± 0.0001 | 0.8288 | 0.2938 |
| `als_binary` | 0.0926 ± 0.0001 | 0.0309 ± 0.0001 | 0.8436 | 0.1857 |
| `als_log` | 0.0933 ± 0.0001 | 0.0314 ± 0.0000 | 0.8408 | 0.2051 |
| `item_knn` | 0.0933 ± 0.0000 | 0.0405 ± 0.0000 | 0.7635 | 0.5432 |
| `ablation_base_cf_only` | 0.0933 ± 0.0001 | 0.0314 ± 0.0000 | 0.8408 | 0.2051 |
| `ablation_taste_only` | 0.0933 ± 0.0001 | 0.0315 ± 0.0000 | 0.8399 | 0.2084 |
| `ablation_no_entropy` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8378 | 0.2122 |
| `ablation_no_taste` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8388 | 0.2086 |
| `ablation_no_content` | 0.0933 ± 0.0001 | 0.0315 ± 0.0000 | 0.8397 | 0.2096 |
| `full_hybrid` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8375 | 0.2134 |
