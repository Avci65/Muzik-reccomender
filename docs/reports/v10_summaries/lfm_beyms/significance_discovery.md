| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `als_log` vs `als_raw` | `ndcg@10` | +0.0021 | [-0.0002, +0.0045] | 4.12e-01 | 1.00e+00 | +0.020 (negligible) | +0.027 (negligible) | No |
| `als_log` vs `als_raw` | `recall@10` | +0.0001 | [-0.0007, +0.0008] | 4.69e-01 | 1.00e+00 | +0.019 (negligible) | +0.003 (negligible) | No |
| `als_log` vs `als_raw` | `avg_norm_pop@10` | +0.0333 | [+0.0313, +0.0351] | 0.00e+00 | 0.00e+00 | +0.684 (large) | +0.559 (medium) | Yes |
| `als_log` vs `als_binary` | `ndcg@10` | +0.0001 | [-0.0012, +0.0014] | 7.30e-01 | 1.00e+00 | +0.009 (negligible) | +0.002 (negligible) | No |
| `als_log` vs `als_binary` | `recall@10` | +0.0002 | [-0.0001, +0.0006] | 3.95e-01 | 1.00e+00 | +0.025 (negligible) | +0.016 (negligible) | No |
| `als_log` vs `als_binary` | `avg_norm_pop@10` | -0.0105 | [-0.0114, -0.0096] | 3.54e-120 | 6.02e-119 | -0.421 (medium) | -0.344 (small) | Yes |
| `item_knn` vs `als_log` | `ndcg@10` | +0.0074 | [+0.0019, +0.0131] | 1.72e-04 | 2.58e-03 | +0.085 (negligible) | +0.040 (negligible) | Yes |
| `item_knn` vs `als_log` | `recall@10` | +0.0032 | [+0.0020, +0.0044] | 2.31e-10 | 3.70e-09 | +0.148 (small) | +0.084 (negligible) | Yes |
| `item_knn` vs `als_log` | `avg_norm_pop@10` | -0.2901 | [-0.2943, -0.2862] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -2.140 (large) | Yes |
| `full_hybrid` vs `ablation_base_cf_only` | `ndcg@10` | +0.0001 | [-0.0011, +0.0013] | 2.67e-01 | 1.00e+00 | +0.029 (negligible) | +0.002 (negligible) | No |
| `full_hybrid` vs `ablation_base_cf_only` | `recall@10` | -0.0001 | [-0.0003, +0.0001] | 4.96e-01 | 1.00e+00 | +0.021 (negligible) | -0.011 (negligible) | No |
| `full_hybrid` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0149 | [-0.0156, -0.0143] | 0.00e+00 | 0.00e+00 | -0.783 (large) | -0.673 (medium) | Yes |
| `full_hybrid` vs `ablation_no_entropy` | `ndcg@10` | +0.0001 | [-0.0001, +0.0002] | 2.03e-01 | 1.00e+00 | +0.051 (negligible) | +0.019 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `recall@10` | +0.0000 | [-0.0000, +0.0000] | 3.30e-01 | 1.00e+00 | +0.074 (negligible) | +0.022 (negligible) | No |
| `full_hybrid` vs `ablation_no_entropy` | `avg_norm_pop@10` | -0.0021 | [-0.0022, -0.0019] | 4.48e-277 | 8.51e-276 | -0.998 (large) | -0.486 (small) | Yes |
| `ablation_taste_only` vs `ablation_base_cf_only` | `ndcg@10` | +0.0000 | [-0.0002, +0.0003] | 6.95e-01 | 1.00e+00 | -0.013 (negligible) | +0.004 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `recall@10` | +0.0000 | [-0.0000, +0.0001] | 9.89e-01 | 1.00e+00 | +0.001 (negligible) | +0.008 (negligible) | No |
| `ablation_taste_only` vs `ablation_base_cf_only` | `avg_norm_pop@10` | -0.0041 | [-0.0043, -0.0039] | 0.00e+00 | 0.00e+00 | -0.999 (large) | -0.642 (medium) | Yes |
| `full_hybrid` vs `ablation_no_taste` | `ndcg@10` | +0.0004 | [+0.0000, +0.0007] | 2.23e-02 | 3.13e-01 | +0.071 (negligible) | +0.035 (negligible) | No |
| `full_hybrid` vs `ablation_no_taste` | `recall@10` | +0.0001 | [+0.0000, +0.0002] | 2.97e-02 | 3.87e-01 | +0.102 (small) | +0.036 (negligible) | No |
| `full_hybrid` vs `ablation_no_taste` | `avg_norm_pop@10` | -0.0073 | [-0.0077, -0.0070] | 0.00e+00 | 0.00e+00 | -0.999 (large) | -0.610 (medium) | Yes |
| `full_hybrid` vs `ablation_no_content` | `ndcg@10` | +0.0000 | [-0.0012, +0.0012] | 1.64e-01 | 1.00e+00 | +0.037 (negligible) | +0.000 (negligible) | No |
| `full_hybrid` vs `ablation_no_content` | `recall@10` | -0.0001 | [-0.0003, +0.0001] | 2.49e-01 | 1.00e+00 | +0.036 (negligible) | -0.011 (negligible) | No |
| `full_hybrid` vs `ablation_no_content` | `avg_norm_pop@10` | -0.0091 | [-0.0097, -0.0086] | 1.38e-241 | 2.48e-240 | -0.599 (large) | -0.512 (medium) | Yes |
