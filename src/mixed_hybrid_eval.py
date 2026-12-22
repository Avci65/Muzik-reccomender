"""v1.1 evaluation of the mixed hybrid (round-robin merge of the component lists).

Runs once on trainval -> test_final with parameters already selected on validation;
nothing is tuned here. Every list is scored under the full-warm (RQ4) protocol, because
the mixed list may contain tracks the user has already played.

Lists, in merge order: CF (base ALS), taste rerank, content hybrid (when the dataset
has content and gamma > 0), repeat (previously played tracks ranked by the base ALS).
``repeat_delta_matched`` gives RQ4's single-model quota the same number of repeat slots
as the mixed list at K=10, so the two can be compared at an equal repeat share.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np

from src.ablation import (
    UnifiedDiscoveryHybrid,
    _aggregate_seed_metrics,
    _extract_selected_params,
)
from src.data_loader import LoadedSplitPair, load_split_pair
from src.evaluator import select_top_k_deterministic
from src.models.als import ImplicitALSModel
from src.models.baselines import PersonalFrequencyBaseline
from src.models.content import ContentHybridModel
from src.models.repeat_discovery import RepeatDiscoveryRanker, mixed_hybrid_round_robin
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

VARIANTS = (
    "base_cf",
    "mixed_no_repeat",
    "mixed_hybrid",
    "repeat_delta_matched",
    "personal_frequency",
)
PAIRS = (
    ("mixed_hybrid", "base_cf"),
    ("mixed_hybrid", "mixed_no_repeat"),
    ("mixed_hybrid", "repeat_delta_matched"),
    ("mixed_hybrid", "personal_frequency"),
    ("mixed_no_repeat", "base_cf"),
)
METRICS = ("ndcg@10", "recall@10", "avg_norm_pop@10", "discovery_proportion@10")


class LastBatchCache:
    """Reuse the scores of the latest user batch across components."""

    def __init__(self, fn: Callable[[np.ndarray], np.ndarray]) -> None:
        self._fn = fn
        self._users: np.ndarray | None = None
        self._scores: np.ndarray | None = None

    def __call__(self, users: np.ndarray) -> np.ndarray:
        users = np.asarray(users, dtype=np.int64)
        if self._users is None or not np.array_equal(users, self._users):
            self._scores = self._fn(users)
            self._users = users.copy()
        return self._scores


class MixedHybridRecommender:
    """Merge component lists round-robin; ``repeat_ranker=None`` drops the repeat list."""

    def __init__(
        self,
        discovery_score_fns: Mapping[str, Callable[[np.ndarray], np.ndarray]],
        repeat_ranker: RepeatDiscoveryRanker | None,
        fit_history,
        canonical_item_ids: np.ndarray,
    ) -> None:
        self.discovery_score_fns = dict(discovery_score_fns)
        self.repeat_ranker = repeat_ranker
        self.fit_history = fit_history.tocsr()
        self.canonical_item_ids = np.asarray(canonical_item_ids)

    def recommend_batch(self, users: np.ndarray, k: int) -> list[np.ndarray]:
        history = self.fit_history
        eligible = np.ones(history.shape[1], dtype=bool)
        lists: dict[str, list[np.ndarray]] = {}
        for name, score_fn in self.discovery_score_fns.items():
            scores = score_fn(users)
            lists[name] = []
            for user, row in zip(users, scores):
                seen = history.indices[history.indptr[user] : history.indptr[user + 1]]
                eligible[seen] = False
                lists[name].append(
                    select_top_k_deterministic(row, eligible, self.canonical_item_ids, k)
                )
                eligible[seen] = True
        if self.repeat_ranker is not None:
            lists["repeat"] = self.repeat_ranker.recommend_batch(users, k)
        empty: list[int] = []
        return [
            np.asarray(
                mixed_hybrid_round_robin(
                    lists["cf"][i],
                    lists["taste"][i],
                    lists["content"][i] if "content" in lists else empty,
                    lists["repeat"][i] if "repeat" in lists else empty,
                    k,
                ),
                dtype=np.int64,
            )
            for i in range(len(users))
        ]


def run_mixed_hybrid_evaluation(
    loaded: LoadedSplitPair,
    config: Mapping[str, Any],
    config_sha256: str,
    val_params: Mapping[str, Any],
    *,
    seeds: Sequence[int] | None = None,
    n_bootstrap: int = 2000,
    lfm_acoustic_tsv: Path | None = None,
    m4a_content_dir: Path | None = None,
    artist_file: Path | None = None,
    reference: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate the mixed hybrid; ``reference`` is the v1.0 ablation_summary payload."""
    run_seeds = [int(s) for s in (seeds or config["reproducibility"]["final_seeds"])]
    selected = _extract_selected_params(val_params, loaded.dataset)
    evaluator = _make_evaluator(loaded, dict(config), mode="full_warm")
    fit = loaded.fit_play_counts

    features, valid_mask, _ = _prepare_content_features(
        dataset=loaded.dataset,
        loaded=loaded,
        config=dict(config),
        lfm_acoustic_tsv=lfm_acoustic_tsv,
        m4a_content_dir=m4a_content_dir,
    )
    gamma = float(selected["gamma"])
    has_content = features is not None and valid_mask is not None and gamma > 0.0

    artist_bundle = _prepare_artist_subgroups(
        dataset=loaded.dataset, loaded=loaded, config=dict(config), artist_file=artist_file
    )
    if artist_bundle is not None:
        tau_u = np.asarray(artist_bundle[0], dtype=np.float64)
        taste_source = "artist_mainstreaminess_tau_u"
    else:
        tau_u = np.asarray(compute_universal_taste_profile(fit)["mean_pop_pct_u"], np.float64)
        taste_source = "universal_mean_pop_pct_u"
    if reference is not None:
        ref_hp = reference["ablation_hyperparams"]
        if (ref_hp["taste_source"], ref_hp["has_content"]) != (taste_source, has_content):
            raise ValueError(
                "Inputs differ from the v1.0 run: expected taste_source="
                f"{ref_hp['taste_source']}, has_content={ref_hp['has_content']}; got "
                f"{taste_source}, {has_content}. Check the artist file and content paths."
            )

    n_lists = 4 if has_content else 3
    repeat_slots = 10 // n_lists  # the repeat list is last in each round
    # +0.5 keeps floor(delta * 10) equal to repeat_slots despite float rounding
    matched_delta = (repeat_slots + 0.5) / 10

    pf = PersonalFrequencyBaseline().fit(fit)
    pf_result = evaluator.evaluate(
        loaded.eval_ground_truth, score_batch_fn=pf.score_batch, return_per_user=True
    )

    metrics: dict[str, list] = {v: [] for v in VARIANTS}
    per_user: dict[str, list] = {v: [] for v in VARIANTS}
    weighting = selected["best_rq1_als_weighting"]
    als_params = selected["als_params"][weighting]

    for seed in run_seeds:
        als = ImplicitALSModel(
            factors=int(als_params["factors"]),
            regularization=float(als_params["regularization"]),
            alpha=float(als_params["alpha"]),
            weighting=weighting,
            iterations=int(als_params.get("iterations", 15)),
            seed=seed,
        ).fit(fit)
        cf_scores = LastBatchCache(als.score_batch)
        components: dict[str, Callable[[np.ndarray], np.ndarray]] = {
            "cf": cf_scores,
            "taste": LastBatchCache(UnifiedDiscoveryHybrid(
                base_cf_score_batch_fn=cf_scores,
                fit_history=fit,
                item_pop=evaluator.item_pop,
                tau_u=tau_u,
                norm_h_u=np.zeros(fit.shape[0]),
                lambda1=float(selected["lambda1"]),
            ).score_batch),
        }
        if has_content:
            components["content"] = LastBatchCache(ContentHybridModel(
                base_cf_score_batch_fn=cf_scores,
                fit_history=fit,
                item_features=features,
                item_has_content=valid_mask,
                gamma=gamma,
            ).score_batch)

        def ranker(delta: float) -> RepeatDiscoveryRanker:
            return RepeatDiscoveryRanker(
                base_cf_score_batch_fn=cf_scores,
                fit_history=fit,
                canonical_item_ids=loaded.canonical_item_ids,
                delta=delta,
            )

        def mixed(repeat: RepeatDiscoveryRanker | None) -> MixedHybridRecommender:
            return MixedHybridRecommender(components, repeat, fit, loaded.canonical_item_ids)

        recommenders = {
            "base_cf": ranker(0.0),
            "mixed_no_repeat": mixed(None),
            "mixed_hybrid": mixed(ranker(1.0)),
            "repeat_delta_matched": ranker(matched_delta),
        }
        for name, rec in recommenders.items():
            result = evaluator.evaluate(
                loaded.eval_ground_truth,
                recommend_batch_fn=rec.recommend_batch,
                return_per_user=True,
            )
            metrics[name].append(result["metrics"])
            per_user[name].append(result["per_user"])
        metrics["personal_frequency"].append(pf_result["metrics"])
        per_user["personal_frequency"].append(pf_result["per_user"])
        print(f"[mixed] {loaded.dataset} seed={seed} done", flush=True)

    summary = {name: _aggregate_seed_metrics(rows) for name, rows in metrics.items()}
    averaged = {name: average_per_user_across_seeds(rows) for name, rows in per_user.items()}

    reproduction = None
    if reference is not None and list(reference["seeds"]) == run_seeds:
        ref = reference["full_warm_summary"]
        reproduction = {
            ours: {
                m: summary[ours]["mean"][m] - ref[theirs]["mean"][m]
                for m in ("ndcg@10", "recall@10")
            }
            for ours, theirs in (
                ("base_cf", "repeat_delta_0"),
                ("personal_frequency", "personal_frequency"),
            )
        }

    return {
        "dataset": loaded.dataset,
        "config_sha256": config_sha256,
        "seeds": run_seeds,
        "protocol": "full_warm, trainval->test_final, no tuning",
        "merge_order": ["cf", "taste"] + (["content"] if has_content else []) + ["repeat"],
        "params": {
            "base_cf": weighting,
            "als": als_params,
            "lambda1": float(selected["lambda1"]),
            "gamma": gamma if has_content else 0.0,
            "taste_source": taste_source,
            "repeat_slots_at_10": repeat_slots,
        },
        "n_users": int(averaged["mixed_hybrid"]["user_ids"].shape[0]),
        "summary": summary,
        "difference_from_v10": reproduction,
        "significance": compare_model_pairs(
            averaged, pairs=PAIRS, metrics=METRICS, n_bootstrap=n_bootstrap, seed=run_seeds[0]
        ),
    }


def format_markdown(payload: Mapping[str, Any]) -> str:
    lines = [
        f"# Mixed Hybrid Evaluation: `{payload['dataset']}`",
        f"- Seeds: `{payload['seeds']}` | Users: `{payload['n_users']}` | "
        f"Merge order: `{' -> '.join(payload['merge_order'])}`",
        "",
        "| Variant | NDCG@10 | Recall@10 | AvgNormPop@10 | Cov@10 | DiscoveryProp@10 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, agg in payload["summary"].items():
        m, s = agg["mean"], agg["std"]
        lines.append(
            f"| `{name}` | {m['ndcg@10']:.4f} ± {s['ndcg@10']:.4f} "
            f"| {m['recall@10']:.4f} ± {s['recall@10']:.4f} | {m['avg_norm_pop@10']:.4f} "
            f"| {m['catalog_coverage@10']:.4f} | {m['discovery_proportion@10']:.4f} |"
        )
    return "\n".join(lines) + "\n\n" + format_significance_markdown(payload["significance"])


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dataset", required=True, choices=["lfm_beyms", "yambda", "music4all_onion"]
    )
    parser.add_argument("--splits-dir", required=True, type=Path)
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=Path("docs/reports"),
        help="Holds t011_summaries/ (selected parameters) and v10_summaries/ (v1.0 check).",
    )
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--config", default=Path("configs/experiment_v03.yaml"), type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=None)
    parser.add_argument("--n-bootstrap", type=int, default=2000)
    parser.add_argument("--lfm-acoustic-tsv", type=Path, default=None)
    parser.add_argument("--m4a-content-dir", type=Path, default=None)
    parser.add_argument("--artist-file", type=Path, default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    out = args.output_dir or args.reports_dir / "v11_summaries" / args.dataset
    targets = [out / "mixed_hybrid.json", out / "mixed_hybrid.md"]
    if not args.overwrite and any(t.exists() for t in targets):
        parser.error(f"results already exist in {out}; use --overwrite to replace them")

    config, config_sha = load_experiment_config(args.config)
    reports = args.reports_dir
    val_params = json.loads(
        (reports / "t011_summaries" / args.dataset / "val_selected_params.json").read_text("utf-8")
    )
    reference = json.loads(
        (reports / "v10_summaries" / args.dataset / "ablation_summary.json").read_text("utf-8")
    )
    payload = run_mixed_hybrid_evaluation(
        load_split_pair(splits_dir=args.splits_dir, dataset=args.dataset, stage="final"),
        config,
        config_sha,
        val_params,
        seeds=args.seeds,
        n_bootstrap=args.n_bootstrap,
        lfm_acoustic_tsv=args.lfm_acoustic_tsv,
        m4a_content_dir=args.m4a_content_dir,
        artist_file=args.artist_file,
        reference=reference,
    )
    out.mkdir(parents=True, exist_ok=True)
    targets[0].write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    targets[1].write_text(format_markdown(payload), encoding="utf-8")
    print(f"Wrote {targets[0]} and {targets[1]}")
    print("Difference from v1.0 (should be ~0):", json.dumps(payload["difference_from_v10"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
