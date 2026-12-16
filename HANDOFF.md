

## Devir #22 — `claude` -> `ekip` (`2026-12-15`)
- **Agent:** Claude Code
- **Task ID:** `T-012` son içerik düzeltmeleri (5 madde)
- **Completed work:** V.C son cümlesi RQ4 ile sınırlandı ("favors familiar tracks"); V.C RQ4 cümlesi LFM-BeyMS'e bağlandı; roadmap'e "effect sizes"; IV.B'ye K=20 NDCG@20 cümlesi; IV.A donanım satırı (Ryzen 7 5800H, 16 GB, Windows 11, GPU yok).
- **Files:** `report/v03_IEEE_REPORT_DRAFT.tex`, `report/build_ieee_docx.py`, `report/I2RS_2627F_GroupA_v03_DRAFT.docx`, `report/v03_REVISION_LOG.md` (#21), `HANDOFF.md`
- **Verified results:** `[bağımsız doğrulama]` tüm sayılar `t011_summaries/*/summary_table.md` ile birebir; TABLE IV/V değişmedi; docx'te PENDING/ters tırnak/`**` = 0. `[bildirilen test]` CPU modeli ve RAM ekip onayı (manifest yalnız Zen 3 ailesi, 16 iş parçacığı, Windows build 26300, CPU-only).
- **Decisions:** A5 (RQ3) ekip kararıyla değiştirilmedi.
- **Blockers:** Word'de kesin sayfa sayısı (toplam ≤ 8, IV+V ≤ 3) ekip tarafından kontrol edilmeli; docx 4.645 kelime.
- **Dependencies:** `antigravity/p2-ai-usage-log` (AI log) bu birleşime dahil değil.
- **Next action:** Word sayfa kontrolü; AI log dalının birleştirilmesi; `.zip` teslim paketi.

## Devir #22 — `antigravity` -> `merve` & `asligul` (`2026-12-16`)
- **Task:** `V10-A1` — v1.0 paired significance (IV.E), leave-one-out ablation runner (IV.D), per-user evaluator export, and Merve run guide
- **Branch / Commit:** `antigravity/v10-sig-ablation` (`aa79c3f` + `a621d3b` + `65d4b2b` + `2d09bb9` + Devir #22)
- **Completed work:**
  - Added `src/significance.py` (user-level paired Wilcoxon signed-rank, 95% paired bootstrap CI, Holm–Bonferroni correction, rank-biserial `r`, paired Cohen's `d_z` with zero-variance `None` guard, seed averaging).
  - Added `return_per_user=False` optional export in `src/evaluator.py` (100% backward compatible).
  - Added `src/ablation.py` (`UnifiedDiscoveryHybrid` leave-one-out ablation + RQ4 variants + paired significance CLI reusing frozen `configs/experiment_v03.yaml` and `val_selected_params.json`, zero test tuning, exclusive no-clobber writes).
  - Added `tests/test_significance.py`, `tests/test_ablation.py` (85 total tests passing), and `docs/MERVE_V10_RUN_GUIDE.md`.
- **Files:** `src/evaluator.py`, `src/significance.py`, `src/ablation.py`, `tests/test_significance.py`, `tests/test_ablation.py`, `docs/MERVE_V10_RUN_GUIDE.md`, `HANDOFF.md`
- **Verified results:** `[bağımsız doğrulama]` `codex_cross_checker`: **PASS** (`2d09bb9`; previous edge-case findings on `aa79c3f`/`65d4b2b` resolved and independently verified). Full `pytest`: 76 existing + 9 new = **85 passed**.
- **Decisions:** Frozen `configs/experiment_v03.yaml` untouched; deterministic baselines cached once across seeds.
- **Blockers:** None for Merve (V10-M1/V10-M2) or Aslıgül (V10-S1/V10-S2).
- **Dependencies:** Merve runs `docs/MERVE_V10_RUN_GUIDE.md` on local datasets and pushes `docs/reports/v10_summaries/` to `merve/v10-experiments`.
- **Next action:** Merve runs `V10-M1`/`V10-M2`; Aslıgül completes `V10-S1`/`V10-S2`; Abdullah integrates `V10-A2` into the 8-page v1.0 IEEE report.
