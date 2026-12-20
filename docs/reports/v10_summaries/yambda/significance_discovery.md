| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `als_log` vs `als_raw` | `ndcg@10` | +0.0047 | [+0.0034, +0.0061] | 6.42e-10 | 6.42e-09 | +0.087 (negligible) | +0.072 (negligible) | Yes |
| `als_log` vs `als_raw` | `recall@10` | +0.0000 | [-0.0004, +0.0004] | 7.12e-06 | 6.41e-05 | +0.071 (negligible) | +0.003 (negligible) | Yes |
| `als_log` vs `als_raw` | `avg_norm_pop@10` | +0.0121 | [+0.0114, +0.0127] | 4.17e-280 | 6.26e-279 | +0.432 (medium) | +0.389 (small) | Yes |
| `als_log` vs `als_binary` | `ndcg@10` | +0.0003 | [-0.0004, +0.0010] | 6.37e-01 | 1.00e+00 | +0.007 (negligible) | +0.008 (negligible) | No |
| `als_log` vs `als_binary` | `recall@10` | -0.0000 | [-0.0002, +0.0001] | 7.85e-01 | 1.00e+00 | +0.005 (negligible) | -0.005 (negligible) | No |
| `als_log` vs `als_binary` | `avg_norm_pop@10` | -0.0030 | [-0.0033, -0.0027] | 3.31e-56 | 4.31e-55 | -0.192 (small) | -0.194 (negligible) | Yes |
| `item_knn` vs `als_log` | `ndcg@10` | -0.0129 | [-0.0163, -0.0096] | 1.28e-20 | 1.53e-19 | -0.127 (small) | -0.079 (negligible) | Yes |
| `item_knn` vs `als_log` | `recall@10` | +0.0013 | [+0.0004, +0.0023] | 4.30e-17 | 4.73e-16 | -0.122 (small) | +0.027 (negligible) | Yes |
| `item_knn` vs `als_log` | `avg_norm_pop@10` | -0.0775 | [-0.0804, -0.0745] | 0.00e+00 | 0.00e+00 | -0.571 (large) | -0.555 (medium) | Yes |
| `full_hybrid` vs `ablation_base_cf_only` | `ndcg@10` | +0.0002 | [+0.0001, +0.0003] | 5.23e-03 | 4.18e-02 | +0.057 (negligible) | +0.028 (negligible) | Yes |
| `full_hybrid` vs `ablation_base_cf_only` | `recall@10` | +0.0000 | [-0.0000, +0.0000] | 1.33e-01 | 7.15e-01 | +0.054 (negligible) | +0.015 (negligible) | No |
| `full_hybrid` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0025 | [-0.0026, -0.0024] | 0.00e+00 | 0.00e+00 | -0.999 (large) | -0.443 (small) | Yes |
| `full_hybrid` vs `ablation_no_entropy` | `ndcg@10` | +0.0000 | [-0.0000, +0.0001] | 1.82e-01 | 7.28e-01 | +0.039 (negligible) | +0.014 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `recall@10` | +0.0000 | [-0.0000, +0.0000] | 3.37e-01 | 1.00e+00 | +0.059 (negligible) | +0.001 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `avg_norm_pop@10` | -0.0007 | [-0.0007, -0.0006] | 3.14e-276 | 4.40e-275 | -0.996 (large) | -0.323 (small) | Yes |
| `ablation_taste_only` vs `ablation_base_cf_only` | `ndcg@10` | +0.0001 | [+0.0000, +0.0003] | 1.15e-02 | 8.07e-02 | +0.056 (negligible) | +0.026 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `recall@10` | +0.0000 | [-0.0000, +0.0000] | 1.19e-01 | 7.15e-01 | +0.064 (negligible) | +0.018 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0018 | [-0.0019, -0.0017] | 0.00e+00 | 0.00e+00 | -0.998 (large) | -0.415 (small) | Yes |
