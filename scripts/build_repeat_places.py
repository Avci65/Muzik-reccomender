"""Where do two repeats land when one model orders the whole list by its score?

    python -m scripts.build_repeat_places [listeners]

The comparison ``repeat_delta_matched`` of the report gives plain CF the same number of repeats as the mix and sorts
the ten songs by the CF score. This script counts the places of the two repeats for a random sample of
Music4All-Onion listeners, with the demo model (fitted on all plays). It explains a result of the report and measures
no accuracy. It writes ``sunum_final_v3/src/places.json``.
"""

import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp

ROOT = Path(__file__).resolve().parents[1]
BUILD, OUT = ROOT / "data/demo_build", ROOT / "sunum_final_v3/src/places.json"


def places(scores: np.ndarray, known: np.ndarray, repeats: int = 2, k: int = 10) -> list[int]:
    """Places (1 to k) of the best known songs among them and the best new songs, ordered by score."""
    new = scores.copy()
    new[known] = -np.inf
    top_new = np.sort(np.partition(new, -(k - repeats))[-(k - repeats):])
    top_known = np.sort(scores[known])[::-1][:repeats]
    return [int(i + 1 + (top_new > s).sum()) for i, s in enumerate(top_known)]


def main(sample: int = 4000) -> None:
    info = json.loads((BUILD / "model_info.json").read_text(encoding="utf-8"))
    als = info["params"]
    y = np.load(BUILD / "model.npz")["item_factors"].astype(np.float64)
    counts = sp.load_npz(BUILD / "counts.npz").tocsr()
    users = np.flatnonzero(np.diff(counts.indptr) >= 2)
    users = np.random.default_rng(42).choice(users, min(sample, len(users)), replace=False)
    gram = y.T @ y + als["regularization"] * np.eye(y.shape[1])
    hist, first = np.zeros(10, dtype=int), 0
    for u in users:
        items = counts.indices[counts.indptr[u]: counts.indptr[u + 1]]
        plays = counts.data[counts.indptr[u]: counts.indptr[u + 1]].astype(np.float64)
        v, extra = y[items], als["alpha"] * np.log1p(plays)
        x = np.linalg.solve(gram + (v.T * extra) @ v, v.T @ (1 + extra))
        at = places(y @ x, items)
        first += at == [1, 2]
        for p in at:
            hist[p - 1] += 1
    out = {"listeners": len(users), "seed": 42, "both_on_top": round(float(first / len(users)), 4), "share": [round(float(h / len(users)), 4) for h in hist]}
    OUT.write_text(json.dumps(out) + "\n", encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main(*map(int, sys.argv[1:2]))
