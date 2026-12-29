# Mixed Hybrid Evaluation: `lfm_beyms`
- Seeds: `[42, 123, 2026, 7, 999]` | Users: `4147` | Merge order: `cf -> taste -> content -> repeat`

| Variant | NDCG@10 | Recall@10 | AvgNormPop@10 | Cov@10 | DiscoveryProp@10 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `base_cf` | 0.0798 ± 0.0006 | 0.0030 ± 0.0000 | 0.7453 | 0.0170 | 1.0000 |
| `mixed_no_repeat` | 0.0799 ± 0.0006 | 0.0030 ± 0.0000 | 0.7436 | 0.0172 | 1.0000 |
| `mixed_hybrid` | 0.1242 ± 0.0005 | 0.0060 ± 0.0000 | 0.7567 | 0.0157 | 0.8001 |
| `repeat_delta_matched` | 0.1664 ± 0.0010 | 0.0064 ± 0.0000 | 0.7592 | 0.0153 | 0.8000 |
| `personal_frequency` | 0.6084 ± 0.0000 | 0.0332 ± 0.0000 | 0.4027 | 0.0819 | 0.0008 |

| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `mixed_hybrid` vs `base_cf` | `ndcg@10` | +0.0444 | [+0.0425, +0.0464] | 2.12e-305 | 2.54e-304 | +0.800 (large) | +0.700 (medium) | Yes |
| `mixed_hybrid` vs `base_cf` | `recall@10` | +0.0030 | [+0.0027, +0.0033] | 3.39e-287 | 3.05e-286 | +0.814 (large) | +0.305 (small) | Yes |
| `mixed_hybrid` vs `base_cf` | `avg_norm_pop@10` | +0.0114 | [+0.0108, +0.0119] | 0.00e+00 | 0.00e+00 | +0.680 (large) | +0.631 (medium) | Yes |
| `mixed_hybrid` vs `base_cf` | `discovery_proportion@10` | -0.1999 | [-0.2000, -0.1997] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -40.712 (large) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `ndcg@10` | +0.0443 | [+0.0424, +0.0463] | 2.78e-303 | 3.06e-302 | +0.798 (large) | +0.703 (medium) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `recall@10` | +0.0030 | [+0.0027, +0.0033] | 1.16e-288 | 1.16e-287 | +0.816 (large) | +0.305 (small) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `avg_norm_pop@10` | +0.0131 | [+0.0125, +0.0136] | 0.00e+00 | 0.00e+00 | +0.758 (large) | +0.766 (medium) | Yes |
| `mixed_hybrid` vs `mixed_no_repeat` | `discovery_proportion@10` | -0.1999 | [-0.2000, -0.1997] | 0.00e+00 | 0.00e+00 | -1.000 (large) | -40.712 (large) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `ndcg@10` | -0.0422 | [-0.0444, -0.0400] | 1.43e-232 | 1.00e-231 | -0.707 (large) | -0.571 (medium) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `recall@10` | -0.0004 | [-0.0010, +0.0000] | 7.53e-01 | 1.00e+00 | +0.015 (negligible) | -0.022 (negligible) | No |
| `mixed_hybrid` vs `repeat_delta_matched` | `avg_norm_pop@10` | -0.0025 | [-0.0027, -0.0023] | 5.78e-241 | 4.63e-240 | -0.665 (large) | -0.440 (small) | Yes |
| `mixed_hybrid` vs `repeat_delta_matched` | `discovery_proportion@10` | +0.0001 | [+0.0000, +0.0003] | 1.25e-01 | 5.00e-01 | +1.000 (large) | +0.029 (negligible) | No |
| `mixed_hybrid` vs `personal_frequency` | `ndcg@10` | -0.4842 | [-0.4946, -0.4739] | 0.00e+00 | 0.00e+00 | -0.952 (large) | -1.429 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `recall@10` | -0.0272 | [-0.0290, -0.0257] | 0.00e+00 | 0.00e+00 | -0.943 (large) | -0.530 (medium) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `avg_norm_pop@10` | +0.3540 | [+0.3490, +0.3589] | 0.00e+00 | 0.00e+00 | +0.999 (large) | +2.152 (large) | Yes |
| `mixed_hybrid` vs `personal_frequency` | `discovery_proportion@10` | +0.7993 | [+0.7986, +0.7998] | 0.00e+00 | 0.00e+00 | +1.000 (large) | +39.850 (large) | Yes |
| `mixed_no_repeat` vs `base_cf` | `ndcg@10` | +0.0001 | [-0.0003, +0.0005] | 5.09e-03 | 2.54e-02 | -0.079 (negligible) | +0.007 (negligible) | Yes |
| `mixed_no_repeat` vs `base_cf` | `recall@10` | -0.0000 | [-0.0000, +0.0000] | 2.02e-01 | 6.07e-01 | -0.052 (negligible) | -0.011 (negligible) | No |
| `mixed_no_repeat` vs `base_cf` | `avg_norm_pop@10` | -0.0017 | [-0.0019, -0.0015] | 1.88e-76 | 1.13e-75 | -0.350 (medium) | -0.282 (small) | Yes |
| `mixed_no_repeat` vs `base_cf` | `discovery_proportion@10` | +0.0000 | [+0.0000, +0.0000] | 1.00e+00 | 1.00e+00 | +0.000 (negligible) | +0.000 (negligible) | No |
