# Mixed Hybrid Evaluation: `music4all_onion`
- Seeds: `[42, 123, 2026, 7, 999]` | Users: `116322` | Merge order: `cf -> taste -> content -> repeat`

| Variant | NDCG@10 | Recall@10 | AvgNormPop@10 | Cov@10 | DiscoveryProp@10 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `base_cf` | 0.0868 ± 0.0001 | 0.0163 ± 0.0000 | 0.8406 | 0.2060 | 1.0000 |
| `mixed_no_repeat` | 0.0869 ± 0.0001 | 0.0163 ± 0.0000 | 0.8401 | 0.2078 | 1.0000 |
| `mixed_hybrid` | 0.1323 ± 0.0001 | 0.0351 ± 0.0001 | 0.8496 | 0.2122 | 0.8016 |
| `repeat_delta_matched` | 0.1738 ± 0.0001 | 0.0377 ± 0.0000 | 0.8501 | 0.2191 | 0.8001 |
| `personal_frequency` | 0.4723 ± 0.0000 | 0.1169 ± 0.0000 | 0.7415 | 0.7596 | 0.0179 |

| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mixed_hybrid` vs `base_cf` | `ndcg@10` | +0.0455 | [+0.0451, +0.0459] | 0.00e+00 | 0.00e+00 | +0.816 (large) | +0.662 (medium) | Yes |
| `mixed_hybrid` vs `base_cf` | `recall@10` | +0.0188 | [+0.0183, +0.0192] | 0.00e+00 | 0.00e+00 | +0.742 (large) | +0.244 (small) | Yes |
| `mixed_hybrid` vs `base_cf` | `avg_norm_pop@10` | +0.0090 | [+0.0090, +0.0091] | 0.00e+00 | 0.00e+00 | +0.809 (large) | +0.899 (large) | Yes |
| `mixed_hybrid` vs `base_cf` | `discovery_proportion@10` | -0.1984 | [-0.1985, -0.1983] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -14.717 (large) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `ndcg@10` | +0.0454 | [+0.0450, +0.0458] | 0.00e+00 | 0.00e+00 | +0.816 (large) | +0.662 (medium) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `recall@10` | +0.0187 | [+0.0183, +0.0191] | 0.00e+00 | 0.00e+00 | +0.740 (large) | +0.243 (small) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `avg_norm_pop@10` | +0.0095 | [+0.0094, +0.0095] | 0.00e+00 | 0.00e+00 | +0.832 (large) | +0.953 (large) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `discovery_proportion@10` | -0.1984 | [-0.1985, -0.1983] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -14.717 (large) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `ndcg@10` | -0.0415 | [-0.0420, -0.0411] | 0.00e+00 | 0.00e+00 | -0.700 (large) | -0.530 (medium) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `recall@10` | -0.0026 | [-0.0029, -0.0024] | 6.52e-21 | 2.61e-20 | -0.120 (small) | -0.057 (negligible) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `avg_norm_pop@10` | -0.0005 | [-0.0005, -0.0005] | 0.00e+00 | 0.00e+00 | -0.627 (large) | -0.204 (small) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `discovery_proportion@10` | +0.0015 | [+0.0014, +0.0016] | 0.00e+00 | 0.00e+00 | +1.000 (large) | +0.118 (negligible) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `ndcg@10` | -0.3400 | [-0.3421, -0.3381] | 0.00e+00 | 0.00e+00 | -0.900 (large) | -1.034 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `recall@10` | -0.0818 | [-0.0829, -0.0809] | 0.00e+00 | 0.00e+00 | -0.825 (large) | -0.467 (small) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `avg_norm_pop@10` | +0.1082 | [+0.1078, +0.1085] | 0.00e+00 | 0.00e+00 | +0.990 (large) | +1.667 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `discovery_proportion@10` | +0.7837 | [+0.7832, +0.7841] | 0.00e+00 | 0.00e+00 | +1.000 (large) | +9.439 (large) | Yes |
| `mixed_no_repeat` vs `base_cf` | `ndcg@10` | +0.0001 | [+0.0000, +0.0001] | 1.53e-13 | 4.60e-13 | -0.044 (negligible) | +0.013 (negligible) | Yes |
| `mixed_no_repeat` vs `base_cf` | `recall@10` | +0.0001 | [+0.0000, +0.0001] | 7.00e-01 | 1.00e+00 | -0.004 (negligible) | +0.011 (negligible) | No |
| `mixed_no_repeat` vs `base_cf` | `avg_norm_pop@10` | -0.0004 | [-0.0004, -0.0004] | 0.00e+00 | 0.00e+00 | -0.318 (medium) | -0.217 (small) | Yes |
| `mixed_no_repeat` vs `base_cf` | `discovery_proportion@10` | +0.0000 | [+0.0000, +0.0000] | 1.00e+00 | 1.00e+00 | +0.000 (negligible) | +0.000 (negligible) | No |
