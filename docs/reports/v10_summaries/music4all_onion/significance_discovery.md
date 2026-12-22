| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `als_log` vs `als_raw` | `ndcg@10` | +0.0012 | [+0.0007, +0.0017] | 2.63e-01 | 1.00e+00 | +0.005 (negligible) | +0.015 (negligible) | No |
| `als_log` vs `als_raw` | `recall@10` | -0.0016 | [-0.0019, -0.0013] | 2.51e-08 | 3.26e-07 | -0.030 (negligible) | -0.029 (negligible) | Yes |
| `als_log` vs `als_raw` | `avg_norm_pop@10` | +0.0121 | [+0.0119, +0.0122] | 0.00e+00 | 0.00e+00 | +0.514 (large) | +0.413 (small) | Yes |
| `als_log` vs `als_binary` | `ndcg@10` | +0.0006 | [+0.0004, +0.0008] | 3.85e-09 | 5.65e-08 | +0.031 (negligible) | +0.015 (negligible) | Yes |
| `als_log` vs `als_binary` | `recall@10` | +0.0005 | [+0.0003, +0.0007] | 3.76e-09 | 5.65e-08 | +0.038 (negligible) | +0.017 (negligible) | Yes |
| `als_log` vs `als_binary` | `avg_norm_pop@10` | -0.0028 | [-0.0028, -0.0027] | 0.00e+00 | 0.00e+00 | -0.294 (small) | -0.224 (small) | Yes |
| `item_knn` vs `als_log` | `ndcg@10` | +0.0000 | [-0.0010, +0.0009] | 3.50e-31 | 5.60e-30 | -0.054 (negligible) | +0.000 (negligible) | Yes |
| `item_knn` vs `als_log` | `recall@10` | +0.0091 | [+0.0084, +0.0098] | 4.16e-01 | 1.00e+00 | -0.004 (negligible) | +0.079 (negligible) | No |
| `item_knn` vs `als_log` | `avg_norm_pop@10` | -0.0773 | [-0.0777, -0.0769] | 0.00e+00 | 0.00e+00 | -0.968 (large) | -1.086 (large) | Yes |
| `full_hybrid` vs `ablation_base_cf_only` | `ndcg@10` | +0.0001 | [-0.0001, +0.0002] | 8.87e-03 | 9.76e-02 | +0.014 (negligible) | +0.002 (negligible) | No |
| `full_hybrid` vs `ablation_base_cf_only` | `recall@10` | +0.0002 | [+0.0000, +0.0003] | 4.32e-01 | 1.00e+00 | +0.006 (negligible) | +0.009 (negligible) | No |
| `full_hybrid` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0034 | [-0.0034, -0.0033] | 0.00e+00 | 0.00e+00 | -0.671 (large) | -0.545 (medium) | Yes |
| `full_hybrid` vs `ablation_no_entropy` | `ndcg@10` | -0.0000 | [-0.0000, -0.0000] | 1.14e-02 | 1.10e-01 | -0.028 (negligible) | -0.007 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `recall@10` | -0.0000 | [-0.0000, +0.0000] | 3.30e-01 | 1.00e+00 | -0.023 (negligible) | -0.003 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `avg_norm_pop@10` | -0.0003 | [-0.0003, -0.0003] | 0.00e+00 | 0.00e+00 | -0.996 (large) | -0.299 (small) | Yes |
| `ablation_taste_only` vs `ablation_base_cf_only` | `ndcg@10` | +0.0000 | [-0.0000, +0.0000] | 2.30e-01 | 1.00e+00 | -0.009 (negligible) | +0.004 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `recall@10` | +0.0000 | [+0.0000, +0.0001] | 6.95e-02 | 5.56e-01 | +0.027 (negligible) | +0.010 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0009 | [-0.0009, -0.0009] | 0.00e+00 | 0.00e+00 | -0.997 (large) | -0.470 (small) | Yes |
| `full_hybrid` vs `ablation_no_taste` | `ndcg@10` | -0.0000 | [-0.0000, +0.0000] | 1.10e-02 | 1.10e-01 | -0.018 (negligible) | -0.002 (negligible) | No |
| `full_hybrid` vs `ablation_no_taste` | `recall@10` | +0.0000 | [+0.0000, +0.0001] | 4.88e-01 | 1.00e+00 | +0.009 (negligible) | +0.009 (negligible) | No |
| `full_hybrid` vs `ablation_no_taste` | `avg_norm_pop@10` | -0.0013 | [-0.0013, -0.0013] | 0.00e+00 | 0.00e+00 | -0.998 (large) | -0.509 (medium) | Yes |
| `full_hybrid` vs `ablation_no_content` | `ndcg@10` | +0.0000 | [-0.0001, +0.0002] | 3.89e-04 | 4.67e-03 | +0.019 (negligible) | +0.002 (negligible) | Yes |
| `full_hybrid` vs `ablation_no_content` | `recall@10` | +0.0001 | [+0.0000, +0.0002] | 1.50e-01 | 1.00e+00 | +0.010 (negligible) | +0.006 (negligible) | No |
| `full_hybrid` vs `ablation_no_content` | `avg_norm_pop@10` | -0.0022 | [-0.0022, -0.0022] | 0.00e+00 | 0.00e+00 | -0.492 (medium) | -0.404 (small) | Yes |
