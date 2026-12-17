"""v1.0 Leave-One-Out Component Ablation (IV.D) & Paired Significance Runner (IV.E).

Reuses the frozen v0.3 protocol (`configs/experiment_v03.yaml`) and previously
validation-selected hyperparameters (`val_selected_params.json`) without any
test-set tuning. Exports lightweight JSON and Markdown summaries only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import scipy.sparse as sp

from src.data_loader import LoadedSplitPair, load_split_pair
from src.models.als import ImplicitALSModel
from src.models.baselines import PersonalFrequencyBaseline, SparseItemKNNBaseline
from src.models.content import ContentHybridModel
from src.models.repeat_discovery import RepeatDiscoveryRanker
from src.models.taste_extensions import compute_universal_taste_profile
from src.run_experiment import (
    _make_evaluator,
    _prepare_artist_subgroups,
    _prepare_content_features,
    load_experiment_config,
)
from src.significance import (
    average_per_user_across_seeds,
    compare_model_pairs,
    format_significance_markdown,
)


def _minmax_row(values: np.ndarray) -> np.ndarray:
    if values.size == 0:
        return values.astype(np.float64, copy=True)
    lo = float(np.min(values))
    hi = float(np.max(values))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return np.zeros(values.shape, dtype=np.float64)
    return (values - lo) / (hi - lo)


class UnifiedDiscoveryHybrid:
    """Composable discovery-mode hybrid supporting exact leave-one-out ablation.

    Score on eligible (unseen) items:
      s_base(u, i) = (1 - gamma) * norm(CF) + gamma * norm(Content)  (via ContentHybridModel when gamma > 0)
      penalty_u    = lambda1 * (1 - tau_u) * (1 + beta * norm_h_u)
      score(u, i)  = s_base(u, i) - penalty_u * item_pop[i]

    Setting any single coefficient to 0.0 cleanly removes that component under
    the identical candidate set and min-max normalization pipeline.
    """

    def __init__(
        self,
        base_cf_score_batch_fn,
        fit_history: sp.csr_matrix,
        item_pop: np.ndarray,
        tau_u: np.ndarray,
        norm_h_u: np.ndarray,
        *,
        lambda1: float = 0.0,
        beta: float = 0.0,
        gamma: float = 0.0,
        content_model: ContentHybridModel | None = None,
    ) -> None:
        self.base_cf_score_batch_fn = base_cf_score_batch_fn
        self.fit_history = fit_history.tocsr()
        self.item_pop = np.asarray(item_pop, dtype=np.float64)
        self.tau_u = np.asarray(tau_u, dtype=np.float64)
        self.norm_h_u = np.asarray(norm_h_u, dtype=np.float64)
        self.lambda1 = float(lambda1)
        self.beta = float(beta)
        self.gamma = float(gamma)
        self.content_model = content_model
        if self.gamma > 0.0 and self.content_model is None:
            raise ValueError("content_model is required when gamma > 0.0")

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        users = np.asarray(user_indices, dtype=np.int64)
        n_items = self.fit_history.shape[1]

        if self.gamma > 0.0 and self.content_model is not None:
            # ContentHybridModel already outputs min-max blended scores on eligible items
            base_scores = np.asarray(self.content_model.score_batch(users), dtype=np.float64)
            already_normalized = True
        else:
            base_scores = np.asarray(self.base_cf_score_batch_fn(users), dtype=np.float64)
            already_normalized = False

        if base_scores.shape != (len(users), n_items):
            raise ValueError(
                f"Base score shape {base_scores.shape} != expected {(len(users), n_items)}"
            )

        out = np.full((len(users), n_items), -np.inf, dtype=np.float32)
        indptr = self.fit_history.indptr
        indices = self.fit_history.indices
        for row_idx, u_np in enumerate(users):
            u = int(u_np)
            eligible = np.ones(n_items, dtype=bool)
            seen = indices[indptr[u] : indptr[u + 1]]
            if seen.size > 0:
                eligible[seen] = False
            if not np.any(eligible):
                continue

            if already_normalized:
                blended = base_scores[row_idx, eligible].copy()
            else:
                blended = _minmax_row(base_scores[row_idx, eligible])

            if self.lambda1 > 0.0:
                penalty = self.lambda1 * (1.0 - float(self.tau_u[u]))
                if self.beta > 0.0:
                    penalty *= 1.0 + self.beta * float(self.norm_h_u[u])
                blended = blended - penalty * self.item_pop[eligible]

            out[row_idx, eligible] = blended.astype(np.float32)
        return out


def _aggregate_seed_metrics(
    seed_metrics_list: Sequence[Mapping[str, float]],
) -> dict[str, Any]:
    keys = sorted(seed_metrics_list[0].keys())
    mean_d: dict[str, float] = {}
    std_d: dict[str, float] = {}
    for k in keys:
        vals = np.asarray([float(m[k]) for m in seed_metrics_list], dtype=np.float64)
        mean_d[k] = float(np.mean(vals))
        std_d[k] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
    return {
        "n_seeds": len(seed_metrics_list),
        "mean": mean_d,
        "std": std_d,
    }


def _extract_selected_params(
    val_params: Mapping[str, Any],
    dataset_name: str,
) -> dict[str, Any]:
    """Read validation-selected hyperparameters from val_selected_params.json."""
    best_als = str(val_params.get("best_rq1_als_weighting", "log"))
    als_section = val_params.get("als", {})
    als_params_by_w: dict[str, dict[str, Any]] = {}
    for w in ("binary", "raw", "log"):
        entry = als_section.get(w, {})
        hp = dict(
            entry.get(
                "hyperparams",
                {"factors": 64, "regularization": 0.01, "alpha": 1.0, "iterations": 15},
            )
        )
        als_params_by_w[w] = hp

    knn_section = val_params.get("item_knn", {})
    knn_params = dict(
        knn_section.get(
            "hyperparams",
            {"k": 50, "weighting": "log1p", "similarity": "cosine"},
        )
    )

    rq2_section = val_params.get("rq2") or {}
    lambda1 = float(rq2_section.get("lambda1", 0.2)) if rq2_section.get("lambda1") is not None else 0.2

    rq3_section = val_params.get("rq3") or {}
    gamma = float(rq3_section.get("gamma", 0.0)) if rq3_section.get("gamma") is not None else 0.0

    return {
        "dataset": dataset_name,
        "best_rq1_als_weighting": best_als,
        "als_params": als_params_by_w,
        "knn_params": knn_params,
        "lambda1": lambda1,
        "gamma": gamma,
    }


def run_ablation_and_significance(
    loaded: LoadedSplitPair,
    config: Mapping[str, Any],
    config_sha256: str,
    val_params: Mapping[str, Any],
    *,
    seeds: Sequence[int] | None = None,
    beta: float = 0.5,
    n_bootstrap: int = 2000,
    alpha: float = 0.05,
    lfm_acoustic_tsv: Path | None = None,
    m4a_content_dir: Path | None = None,
    m4a_artist_file: Path | None = None,
) -> dict[str, Any]:
    """Run leave-one-out ablation (IV.D) and paired user-level significance (IV.E)."""
    dataset_name = loaded.dataset
    run_seeds = [
        int(s)
        for s in (seeds if seeds is not None else config["reproducibility"]["final_seeds"])
    ]
    selected = _extract_selected_params(val_params, dataset_name)
    best_w = selected["best_rq1_als_weighting"]

    eval_disc = _make_evaluator(loaded, dict(config), mode="discovery")
    eval_warm = _make_evaluator(loaded, dict(config), mode="full_warm")

    # Content features (fit-only aligned)
    content_features, content_valid_mask, content_missing = _prepare_content_features(
        dataset=dataset_name,
        loaded=loaded,
        config=dict(config),
        lfm_acoustic_tsv=lfm_acoustic_tsv,
        m4a_content_dir=m4a_content_dir,
    )
    has_content = (
        content_features is not None
        and content_valid_mask is not None
        and selected["gamma"] > 0.0
    )

    # Taste profile: artist mainstreaminess tau_u if available, else universal profile
    artist_bundle = _prepare_artist_subgroups(
        dataset=dataset_name,
        loaded=loaded,
        config=dict(config),
        artist_file=m4a_artist_file,
    )
    univ = compute_universal_taste_profile(loaded.fit_play_counts)
    entropy_raw = univ["item_entropy_u"]
    max_h = float(np.max(entropy_raw)) if entropy_raw.size > 0 else 0.0
    norm_h_u = entropy_raw / max_h if max_h > 0.0 else np.zeros_like(entropy_raw)

    if artist_bundle is not None:
        tau_u = np.asarray(artist_bundle[0], dtype=np.float64)
        taste_source = "artist_mainstreaminess_tau_u"
    else:
        tau_u = np.asarray(univ["mean_pop_pct_u"], dtype=np.float64)
        taste_source = "universal_mean_pop_pct_u"

    lambda1 = float(selected["lambda1"])
    gamma = float(selected["gamma"]) if has_content else 0.0
    beta_val = float(beta)

    # Deterministic baselines (fit once, identical across all seeds)
    knn_hp = selected["knn_params"]
    knn_model = SparseItemKNNBaseline(
        k=int(knn_hp.get("k", 50)),
        weighting=str(knn_hp.get("weighting", "log1p")),
        similarity=str(knn_hp.get("similarity", "cosine")),
    ).fit(loaded.fit_play_counts)
    knn_res = eval_disc.evaluate(
        loaded.eval_ground_truth,
        score_batch_fn=knn_model.score_batch,
        return_per_user=True,
    )

    pf_model = PersonalFrequencyBaseline().fit(loaded.fit_play_counts)
    pf_res = eval_warm.evaluate(
        loaded.eval_ground_truth,
        score_batch_fn=pf_model.score_batch,
        return_per_user=True,
    )

    disc_variant_names = [
        "als_raw",
        "als_binary",
        "als_log",
        "item_knn",
        "ablation_base_cf_only",
        "ablation_taste_only",
        "ablation_no_entropy",
        "ablation_no_taste",
        "ablation_no_content",
        "full_hybrid",
    ]
    if not has_content:
        disc_variant_names = [
            v for v in disc_variant_names if v not in ("ablation_no_content", "ablation_no_taste")
        ]

    warm_variant_names = [
        "personal_frequency",
        "repeat_delta_0",
        "repeat_delta_05",
        "repeat_delta_10",
    ]

    disc_seed_metrics: dict[str, list[dict[str, float]]] = {k: [] for k in disc_variant_names}
    disc_seed_per_user: dict[str, list[dict[str, Any]]] = {k: [] for k in disc_variant_names}
    warm_seed_metrics: dict[str, list[dict[str, float]]] = {k: [] for k in warm_variant_names}
    warm_seed_per_user: dict[str, list[dict[str, Any]]] = {k: [] for k in warm_variant_names}

    for seed in run_seeds:
        disc_seed_metrics["item_knn"].append(knn_res["metrics"])
        disc_seed_per_user["item_knn"].append(knn_res["per_user"])
        warm_seed_metrics["personal_frequency"].append(pf_res["metrics"])
        warm_seed_per_user["personal_frequency"].append(pf_res["per_user"])

        als_models: dict[str, ImplicitALSModel] = {}
        for w in ("raw", "binary", "log"):
            p = selected["als_params"][w]
            m = ImplicitALSModel(
                factors=int(p.get("factors", 64)),
                regularization=float(p.get("regularization", 0.01)),
                alpha=float(p.get("alpha", 1.0)),
                weighting=w,
                iterations=int(p.get("iterations", 15)),
                seed=seed,
            ).fit(loaded.fit_play_counts)
            als_models[w] = m
            r = eval_disc.evaluate(
                loaded.eval_ground_truth,
                score_batch_fn=m.score_batch,
                return_per_user=True,
            )
            disc_seed_metrics[f"als_{w}"].append(r["metrics"])
            disc_seed_per_user[f"als_{w}"].append(r["per_user"])

        base_cf = als_models[best_w]
        content_model = None
        if has_content:
            assert content_features is not None and content_valid_mask is not None
            content_model = ContentHybridModel(
                base_cf_score_batch_fn=base_cf.score_batch,
                fit_history=loaded.fit_play_counts,
                item_features=content_features,
                item_has_content=content_valid_mask,
                gamma=gamma,
            )

        ablation_specs: dict[str, tuple[float, float, float]] = {
            "ablation_base_cf_only": (0.0, 0.0, 0.0),
            "ablation_taste_only": (lambda1, 0.0, 0.0),
            "ablation_no_entropy": (lambda1, 0.0, gamma),
            "full_hybrid": (lambda1, beta_val, gamma),
        }
        if has_content:
            ablation_specs["ablation_no_taste"] = (0.0, 0.0, gamma)
            ablation_specs["ablation_no_content"] = (lambda1, beta_val, 0.0)

        for vname, (lam, bet, gam) in ablation_specs.items():
            hyb = UnifiedDiscoveryHybrid(
                base_cf_score_batch_fn=base_cf.score_batch,
                fit_history=loaded.fit_play_counts,
                item_pop=eval_disc.item_pop,
                tau_u=tau_u,
                norm_h_u=norm_h_u,
                lambda1=lam,
                beta=bet,
                gamma=gam,
                content_model=content_model if gam > 0.0 else None,
            )
            r = eval_disc.evaluate(
                loaded.eval_ground_truth,
                score_batch_fn=hyb.score_batch,
                return_per_user=True,
            )
            disc_seed_metrics[vname].append(r["metrics"])
            disc_seed_per_user[vname].append(r["per_user"])

        for vname, delta_val in (
            ("repeat_delta_0", 0.0),
            ("repeat_delta_05", 0.5),
            ("repeat_delta_10", 1.0),
        ):
            rr = RepeatDiscoveryRanker(
                base_cf_score_batch_fn=base_cf.score_batch,
                fit_history=loaded.fit_play_counts,
                canonical_item_ids=loaded.canonical_item_ids,
                delta=delta_val,
                merge_order="score_cf",
            )
            r = eval_warm.evaluate(
                loaded.eval_ground_truth,
                recommend_batch_fn=rr.recommend_batch,
                return_per_user=True,
            )
            warm_seed_metrics[vname].append(r["metrics"])
            warm_seed_per_user[vname].append(r["per_user"])

    disc_summary = {k: _aggregate_seed_metrics(v) for k, v in disc_seed_metrics.items()}
    warm_summary = {k: _aggregate_seed_metrics(v) for k, v in warm_seed_metrics.items()}

    disc_per_user_avg = {
        k: average_per_user_across_seeds(v) for k, v in disc_seed_per_user.items()
    }
    warm_per_user_avg = {
        k: average_per_user_across_seeds(v) for k, v in warm_seed_per_user.items()
    }

    disc_pairs: list[tuple[str, str]] = [
        ("als_log", "als_raw"),
        ("als_log", "als_binary"),
        ("item_knn", "als_log"),
        ("full_hybrid", "ablation_base_cf_only"),
        ("full_hybrid", "ablation_no_entropy"),
        ("ablation_taste_only", "ablation_base_cf_only"),
    ]
    if has_content:
        disc_pairs.extend(
            [
                ("full_hybrid", "ablation_no_taste"),
                ("full_hybrid", "ablation_no_content"),
            ]
        )

    warm_pairs: list[tuple[str, str]] = [
        ("personal_frequency", "repeat_delta_10"),
        ("repeat_delta_10", "repeat_delta_0"),
        ("repeat_delta_05", "repeat_delta_0"),
    ]

    sig_disc = compare_model_pairs(
        disc_per_user_avg,
        pairs=disc_pairs,
        metrics=("ndcg@10", "recall@10", "avg_norm_pop@10"),
        alpha=alpha,
        n_bootstrap=n_bootstrap,
        seed=run_seeds[0],
    )
    sig_warm = compare_model_pairs(
        warm_per_user_avg,
        pairs=warm_pairs,
        metrics=("ndcg@10", "recall@10", "discovery_proportion@10"),
        alpha=alpha,
        n_bootstrap=n_bootstrap,
        seed=run_seeds[0] + 1000,
    )

    return {
        "dataset": dataset_name,
        "config_sha256": config_sha256,
        "seeds": run_seeds,
        "selected_params": selected,
        "ablation_hyperparams": {
            "base_cf": best_w,
            "lambda1": lambda1,
            "beta": beta_val,
            "gamma": gamma,
            "has_content": has_content,
            "content_missing_items": int(content_missing),
            "taste_source": taste_source,
        },
        "n_users_discovery": int(disc_per_user_avg["full_hybrid"]["user_ids"].shape[0]),
        "n_users_full_warm": int(warm_per_user_avg["repeat_delta_10"]["user_ids"].shape[0]),
        "discovery_ablation_summary": disc_summary,
        "full_warm_summary": warm_summary,
        "significance_discovery": sig_disc,
        "significance_full_warm": sig_warm,
    }


def format_ablation_markdown(payload: Mapping[str, Any]) -> str:
    """Format leave-one-out ablation summary into a Markdown table."""
    ds = payload["dataset"]
    hp = payload["ablation_hyperparams"]
    lines = [
        f"# Leave-One-Out Ablation Summary — `{ds}`",
        f"- Seeds: `{payload['seeds']}` | Base CF: `{hp['base_cf']}` | `lambda1={hp['lambda1']}`, `beta={hp['beta']}`, `gamma={hp['gamma']}` | Taste: `{hp['taste_source']}`",
        "",
        "| Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 | Cov@10 |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ]
    for name, agg in payload["discovery_ablation_summary"].items():
        m, s = agg["mean"], agg["std"]
        lines.append(
            f"| `{name}` | {m['ndcg@10']:.4f} ± {s['ndcg@10']:.4f} "
            f"| {m['recall@10']:.4f} ± {s['recall@10']:.4f} "
            f"| {m['avg_norm_pop@10']:.4f} | {m['catalog_coverage@10']:.4f} |"
        )
    return "\n".join(lines) + "\n"


def write_v10_outputs(
    output_dir: Path,
    payload: Mapping[str, Any],
    *,
    overwrite: bool = False,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "ablation_summary.json": json.dumps(
            {
                k: v
                for k, v in payload.items()
                if k not in ("significance_discovery", "significance_full_warm")
            },
            indent=2,
            sort_keys=True,
        ),
        "ablation_table.md": format_ablation_markdown(payload),
        "significance_discovery.json": json.dumps(
            payload["significance_discovery"], indent=2, sort_keys=True
        ),
        "significance_discovery.md": format_significance_markdown(
            payload["significance_discovery"]
        ),
        "significance_full_warm.json": json.dumps(
            payload["significance_full_warm"], indent=2, sort_keys=True
        ),
        "significance_full_warm.md": format_significance_markdown(
            payload["significance_full_warm"]
        ),
    }
    mode = "w" if overwrite else "x"
    for fname, content in files.items():
        target = output_dir / fname
        with open(target, mode, encoding="utf-8") as fh:
            fh.write(content)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run v1.0 leave-one-out ablation (IV.D) and paired significance tests (IV.E)."
    )
    parser.add_argument("--dataset", required=True, choices=["lfm_beyms", "yambda", "music4all_onion"])
    parser.add_argument("--splits-dir", required=True, type=Path)
    parser.add_argument("--val-params-json", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--config", default=Path("configs/experiment_v03.yaml"), type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=None)
    parser.add_argument("--beta", type=float, default=0.5)
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--lfm-acoustic-tsv", type=Path, default=None)
    parser.add_argument("--m4a-content-dir", type=Path, default=None)
    parser.add_argument(
        "--artist-file",
        "--m4a-artist-file",
        dest="artist_file",
        type=Path,
        default=None,
        help="Optional explicit artist metadata file (e.g., LFM events.csv or M4A id_information.tsv.bz2).",
    )
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    config, config_sha = load_experiment_config(args.config)
    with open(args.val_params_json, "r", encoding="utf-8") as fh:
        val_params = json.load(fh)

    loaded = load_split_pair(
        splits_dir=args.splits_dir,
        dataset=args.dataset,
        stage="final",
    )
    payload = run_ablation_and_significance(
        loaded=loaded,
        config=config,
        config_sha256=config_sha,
        val_params=val_params,
        seeds=args.seeds,
        beta=args.beta,
        n_bootstrap=args.n_bootstrap,
        lfm_acoustic_tsv=args.lfm_acoustic_tsv,
        m4a_content_dir=args.m4a_content_dir,
        m4a_artist_file=args.artist_file,
    )
    write_v10_outputs(args.output_dir, payload, overwrite=args.overwrite)
    print(f"Wrote v1.0 ablation & significance summaries to {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
