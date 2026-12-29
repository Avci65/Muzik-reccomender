# Mixed Hybrid Evaluation: `yambda`
- Seeds: `[42, 123, 2026, 7, 999]` | Users: `9211` | Merge order: `cf -> taste -> repeat`

| Variant | NDCG@10 | Recall@10 | AvgNormPop@10 | Cov@10 | DiscoveryProp@10 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `base_cf` | 0.1405 ± 0.0002 | 0.0073 ± 0.0001 | 0.8076 | 0.0300 | 1.0000 |
| `mixed_no_repeat` | 0.1406 ± 0.0002 | 0.0073 ± 0.0001 | 0.8061 | 0.0305 | 1.0000 |
| `mixed_hybrid` | 0.2198 ± 0.0004 | 0.0121 ± 0.0001 | 0.8198 | 0.0269 | 0.7003 |
| `repeat_delta_matched` | 0.2776 ± 0.0005 | 0.0122 ± 0.0001 | 0.8198 | 0.0269 | 0.7001 |
| `personal_frequency` | 0.6267 ± 0.0000 | 0.0345 ± 0.0000 | 0.6255 | 0.1150 | 0.0025 |

| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mixed_hybrid` vs `base_cf` | `ndcg@10` | +0.0793 | [+0.0774, +0.0812] | 0.00e+00 | 0.00e+00 | +0.832 (large) | +0.860 (large) | Yes |
| `mixed_hybrid` vs `base_cf` | `recall@10` | +0.0048 | [+0.0042, +0.0054] | 0.00e+00 | 0.00e+00 | +0.712 (large) | +0.162 (negligible) | Yes |
| `mixed_hybrid` vs `base_cf` | `avg_norm_pop@10` | +0.0122 | [+0.0118, +0.0125] | 0.00e+00 | 0.00e+00 | +0.736 (large) | +0.702 (medium) | Yes |
| `mixed_hybrid` vs `base_cf` | `discovery_proportion@10` | -0.2997 | [-0.2998, -0.2995] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -41.293 (large) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `ndcg@10` | +0.0792 | [+0.0774, +0.0810] | 0.00e+00 | 0.00e+00 | +0.831 (large) | +0.858 (large) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `recall@10` | +0.0048 | [+0.0042, +0.0054] | 0.00e+00 | 0.00e+00 | +0.711 (large) | +0.162 (negligible) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `avg_norm_pop@10` | +0.0136 | [+0.0133, +0.0140] | 0.00e+00 | 0.00e+00 | +0.784 (large) | +0.791 (medium) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `discovery_proportion@10` | -0.2997 | [-0.2998, -0.2995] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -41.293 (large) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `ndcg@10` | -0.0578 | [-0.0595, -0.0561] | 0.00e+00 | 0.00e+00 | -0.724 (large) | -0.678 (medium) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `recall@10` | -0.0001 | [-0.0002, +0.0000] | 6.30e-01 | 1.00e+00 | -0.075 (negligible) | -0.015 (negligible) | No |
| `mixed_hybrid` vs `repeat_delta_matched` | `avg_norm_pop@10` | -0.0000 | [-0.0001, +0.0000] | 1.90e-20 | 1.14e-19 | -0.215 (small) | -0.017 (negligible) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `discovery_proportion@10` | +0.0002 | [+0.0001, +0.0003] | 1.75e-04 | 8.75e-04 | +1.000 (large) | +0.038 (negligible) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `ndcg@10` | -0.4069 | [-0.4137, -0.3996] | 0.00e+00 | 0.00e+00 | -0.903 (large) | -1.167 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `recall@10` | -0.0224 | [-0.0239, -0.0210] | 0.00e+00 | 0.00e+00 | -0.758 (large) | -0.324 (small) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `avg_norm_pop@10` | +0.1942 | [+0.1914, +0.1971] | 0.00e+00 | 0.00e+00 | +0.976 (large) | +1.365 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `discovery_proportion@10` | +0.6978 | [+0.6972, +0.6984] | 0.00e+00 | 0.00e+00 | +1.000 (large) | +23.730 (large) | Yes |
| `mixed_no_repeat` vs `base_cf` | `ndcg@10` | +0.0001 | [+0.0000, +0.0002] | 7.30e-02 | 2.92e-01 | +0.048 (negligible) | +0.023 (negligible) | No |
| `mixed_no_repeat` vs `base_cf` | `recall@10` | +0.0000 | [-0.0000, +0.0000] | 1.45e-01 | 4.36e-01 | +0.062 (negligible) | +0.004 (negligible) | No |
| `mixed_no_repeat` vs `base_cf` | `avg_norm_pop@10` | -0.0015 | [-0.0015, -0.0014] | 0.00e+00 | 0.00e+00 | -0.999 (large) | -0.468 (small) | Yes |
| `mixed_no_repeat` vs `base_cf` | `discovery_proportion@10` | +0.0000 | [+0.0000, +0.0000] | 1.00e+00 | 1.00e+00 | +0.000 (negligible) | +0.000 (negligible) | No |
