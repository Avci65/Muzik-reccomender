# Leave-One-Out Ablation Summary — `lfm_beyms`
- Seeds: `[42, 123, 2026, 7, 999]` | Base CF: `binary` | `lambda1=0.2`, `beta=0.5`, `gamma=0.2` | Taste: `universal_mean_pop_pct_u`

| Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 | Cov@10 |
| :--- | :---: | :---: | :---: | :---: |
| `als_raw` | 0.0785 ± 0.0006 | 0.0080 ± 0.0001 | 0.7014 | 0.0229 |
| `als_binary` | 0.0806 ± 0.0006 | 0.0078 ± 0.0001 | 0.7452 | 0.0170 |
| `als_log` | 0.0807 ± 0.0009 | 0.0080 ± 0.0002 | 0.7347 | 0.0183 |
| `item_knn` | 0.0880 ± 0.0000 | 0.0113 ± 0.0000 | 0.4446 | 0.0677 |
| `ablation_base_cf_only` | 0.0806 ± 0.0006 | 0.0078 ± 0.0001 | 0.7452 | 0.0170 |
| `ablation_taste_only` | 0.0806 ± 0.0004 | 0.0079 ± 0.0000 | 0.7411 | 0.0175 |
| `ablation_no_entropy` | 0.0806 ± 0.0005 | 0.0078 ± 0.0001 | 0.7324 | 0.0183 |
| `ablation_no_taste` | 0.0803 ± 0.0006 | 0.0077 ± 0.0001 | 0.7376 | 0.0176 |
| `ablation_no_content` | 0.0807 ± 0.0004 | 0.0078 ± 0.0000 | 0.7395 | 0.0178 |
| `full_hybrid` | 0.0807 ± 0.0005 | 0.0078 ± 0.0001 | 0.7303 | 0.0186 |
