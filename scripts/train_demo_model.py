"""Fit the validation-selected Music4All-Onion ALS on the public listen counts for the demo.

Usage: python -m scripts.train_demo_model data/demo_build
Hyperparameters come from docs/reports (no tuning here). The demo has no held-out split,
so this model produces recommendations only, never evaluation numbers.
"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from src.models.als import ImplicitALSModel

PARAMS = Path("docs/reports/t011_summaries/music4all_onion/val_selected_params.json")


def main(build_dir: str) -> None:
    out = Path(build_dir)
    params = json.loads(PARAMS.read_text(encoding="utf-8"))["best_rq1_als_hyperparams"]
    counts = sp.load_npz(out / "counts.npz")
    popularity = np.bincount(counts.indices, minlength=counts.shape[1]).astype(np.int32)
    plays = np.asarray(counts.sum(axis=0)).ravel()
    model = ImplicitALSModel(seed=42, **params).fit(counts)
    np.savez(out / "model.npz", item_factors=model.item_factors, listeners=popularity, plays=plays)
    (out / "model_info.json").write_text(
        json.dumps({"params": params, "seed": 42, "fit_seconds": model.fit_seconds,
                    "users": model.n_users, "items": model.n_items, "nnz": model.nnz}, indent=2),
        encoding="utf-8")
    print("done", model.fit_seconds, model.peak_rss_mb)


if __name__ == "__main__":
    main(sys.argv[1])
