# Leave-One-Out Ablation Summary — `yambda`
- Seeds: `[42, 123, 2026, 7, 999]` | Base CF: `binary` | `lambda1=0.2`, `beta=0.5`, `gamma=0.0` | Taste: `universal_mean_pop_pct_u`

| Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 | Cov@10 |
| :--- | :---: | :---: | :---: | :---: |
| `als_raw` | 0.1372 ± 0.0003 | 0.0128 ± 0.0001 | 0.7925 | 0.0383 |
| `als_binary` | 0.1416 ± 0.0002 | 0.0129 ± 0.0001 | 0.8075 | 0.0300 |
| `als_log` | 0.1419 ± 0.0003 | 0.0128 ± 0.0000 | 0.8045 | 0.0319 |
| `item_knn` | 0.1289 ± 0.0000 | 0.0141 ± 0.0000 | 0.7270 | 0.0612 |
| `ablation_base_cf_only` | 0.1416 ± 0.0002 | 0.0129 ± 0.0001 | 0.8075 | 0.0300 |
| `ablation_taste_only` | 0.1417 ± 0.0002 | 0.0129 ± 0.0001 | 0.8057 | 0.0305 |
| `ablation_no_entropy` | 0.1417 ± 0.0002 | 0.0129 ± 0.0001 | 0.8057 | 0.0305 |
| `full_hybrid` | 0.1418 ± 0.0002 | 0.0129 ± 0.0001 | 0.8050 | 0.0307 |
