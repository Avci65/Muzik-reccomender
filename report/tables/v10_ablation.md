# v1.0 Leave-One-Out Discovery Ablation Summary

| Dataset | Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 (mean ± std) | Cov@10 (mean ± std) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| Music4All-Onion | `als_raw` | 0.0920 ± 0.0002 | 0.0330 ± 0.0001 | 0.8288 ± 0.0001 | 0.2938 ± 0.0007 |
| Music4All-Onion | `als_binary` | 0.0926 ± 0.0001 | 0.0309 ± 0.0001 | 0.8436 ± 0.0001 | 0.1857 ± 0.0004 |
| Music4All-Onion | `als_log` | 0.0933 ± 0.0001 | 0.0314 ± 0.0000 | 0.8408 ± 0.0001 | 0.2051 ± 0.0003 |
| Music4All-Onion | `item_knn` | 0.0933 ± 0.0000 | 0.0405 ± 0.0000 | 0.7635 ± 0.0000 | 0.5432 ± 0.0000 |
| Music4All-Onion | `ablation_base_cf_only` | 0.0933 ± 0.0001 | 0.0314 ± 0.0000 | 0.8408 ± 0.0001 | 0.2051 ± 0.0003 |
| Music4All-Onion | `ablation_taste_only` | 0.0933 ± 0.0001 | 0.0315 ± 0.0000 | 0.8399 ± 0.0001 | 0.2084 ± 0.0003 |
| Music4All-Onion | `ablation_no_entropy` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8378 ± 0.0001 | 0.2122 ± 0.0003 |
| Music4All-Onion | `ablation_no_taste` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8388 ± 0.0001 | 0.2086 ± 0.0003 |
| Music4All-Onion | `ablation_no_content` | 0.0933 ± 0.0001 | 0.0315 ± 0.0000 | 0.8397 ± 0.0001 | 0.2096 ± 0.0002 |
| Music4All-Onion | `full_hybrid` | 0.0933 ± 0.0000 | 0.0316 ± 0.0000 | 0.8375 ± 0.0001 | 0.2134 ± 0.0003 |
| LFM-BeyMS | `als_raw` | 0.0785 ± 0.0006 | 0.0080 ± 0.0001 | 0.7014 ± 0.0010 | 0.0229 ± 0.0002 |
| LFM-BeyMS | `als_binary` | 0.0806 ± 0.0006 | 0.0078 ± 0.0001 | 0.7452 ± 0.0003 | 0.0170 ± 0.0001 |
| LFM-BeyMS | `als_log` | 0.0807 ± 0.0009 | 0.0080 ± 0.0002 | 0.7347 ± 0.0005 | 0.0183 ± 0.0001 |
| LFM-BeyMS | `item_knn` | 0.0880 ± 0.0000 | 0.0113 ± 0.0000 | 0.4446 ± 0.0000 | 0.0677 ± 0.0000 |
| LFM-BeyMS | `ablation_base_cf_only` | 0.0806 ± 0.0006 | 0.0078 ± 0.0001 | 0.7452 ± 0.0003 | 0.0170 ± 0.0001 |
| LFM-BeyMS | `ablation_taste_only` | 0.0806 ± 0.0004 | 0.0079 ± 0.0000 | 0.7411 ± 0.0003 | 0.0175 ± 0.0000 |
| LFM-BeyMS | `ablation_no_entropy` | 0.0806 ± 0.0005 | 0.0078 ± 0.0001 | 0.7324 ± 0.0003 | 0.0183 ± 0.0001 |
| LFM-BeyMS | `ablation_no_taste` | 0.0803 ± 0.0006 | 0.0077 ± 0.0001 | 0.7376 ± 0.0002 | 0.0176 ± 0.0001 |
| LFM-BeyMS | `ablation_no_content` | 0.0807 ± 0.0004 | 0.0078 ± 0.0000 | 0.7395 ± 0.0003 | 0.0178 ± 0.0001 |
| LFM-BeyMS | `full_hybrid` | 0.0807 ± 0.0005 | 0.0078 ± 0.0001 | 0.7303 ± 0.0003 | 0.0186 ± 0.0001 |
| Yambda-50M | `als_raw` | 0.1372 ± 0.0003 | 0.0128 ± 0.0001 | 0.7925 ± 0.0002 | 0.0383 ± 0.0001 |
| Yambda-50M | `als_binary` | 0.1416 ± 0.0002 | 0.0129 ± 0.0001 | 0.8075 ± 0.0001 | 0.0300 ± 0.0001 |
| Yambda-50M | `als_log` | 0.1419 ± 0.0003 | 0.0128 ± 0.0000 | 0.8045 ± 0.0001 | 0.0319 ± 0.0001 |
| Yambda-50M | `item_knn` | 0.1289 ± 0.0000 | 0.0141 ± 0.0000 | 0.7270 ± 0.0000 | 0.0612 ± 0.0000 |
| Yambda-50M | `ablation_base_cf_only` | 0.1416 ± 0.0002 | 0.0129 ± 0.0001 | 0.8075 ± 0.0001 | 0.0300 ± 0.0001 |
| Yambda-50M | `ablation_taste_only`* | 0.1417 ± 0.0002 | 0.0129 ± 0.0001 | 0.8057 ± 0.0001 | 0.0305 ± 0.0001 |
| Yambda-50M | `ablation_no_entropy`* | 0.1417 ± 0.0002 | 0.0129 ± 0.0001 | 0.8057 ± 0.0001 | 0.0305 ± 0.0001 |
| Yambda-50M | `full_hybrid` | 0.1418 ± 0.0002 | 0.0129 ± 0.0001 | 0.8050 ± 0.0001 | 0.0307 ± 0.0001 |

**Notes:**
- **Music4All-Onion**: n_users=112,358, seeds=[42, 123, 2026, 7, 999], config_sha256[:8]=16ededef, base_cf=log, lambda1=0.2, beta=0.5, gamma=0.1, taste_source=universal_mean_pop_pct_u; **LFM-BeyMS**: n_users=4,117, seeds=[42, 123, 2026, 7, 999], config_sha256[:8]=16ededef, base_cf=binary, lambda1=0.2, beta=0.5, gamma=0.2, taste_source=universal_mean_pop_pct_u; **Yambda-50M**: n_users=9,154, seeds=[42, 123, 2026, 7, 999], config_sha256[:8]=16ededef, base_cf=binary, lambda1=0.2, beta=0.5, gamma=0.0, taste_source=universal_mean_pop_pct_u.
- On Music4All-Onion, `ablation_base_cf_only` == `als_log`. On LFM-BeyMS, `ablation_base_cf_only` == `als_binary`. On Yambda-50M, gamma=0 (has_content=false), so `ablation_no_content` (and `ablation_no_taste`) are omitted. *On Yambda-50M, `ablation_taste_only` == `ablation_no_entropy` because gamma=0 (and beta=0 in both variants). On Yambda-50M, `ablation_base_cf_only` == `als_binary`.
