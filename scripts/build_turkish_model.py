"""Fit the separate Turkish demo model. It never touches the Music4All-Onion model or the report's results.

    python -m scripts.build_turkish_model <pairs.pkl> <turkish_catalogue.csv> <tracks.zip> <output_dir>

``pairs.pkl``: one row per listener and track (user_id, k, a, playcount, tr, name, artist), already 5-core filtered.
``turkish_catalogue.csv``: Turkish tracks with their audio features; tier "core" is in the pairs, "rare" and
"content_only" are not. ``tracks.zip``: the Kaggle tracks.csv, used for the features of the other tracks.
The settings were selected on a random validation split of the same pairs (binary ALS). The demo model is then
fitted on all pairs, so it gives example lists only, never evaluation numbers.
"""

from __future__ import annotations

import argparse
import ast
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

from scripts.turkish_engine import ALS, FEATURES, name_key
from src.models.als import ImplicitALSModel


def foreign_features(path: Path, keys: set[str]) -> pd.DataFrame:
    table = pd.read_csv(
        zipfile.ZipFile(path).open("tracks.csv"), usecols=["id", "name", "popularity", "artists", *FEATURES],
        keep_default_na=False, na_values={c: [""] for c in FEATURES},
    )
    table["one"] = table["artists"].map(ast.literal_eval)
    table = table.explode("one").dropna(subset=["one"])
    table["k"] = [name_key(a, t) for a, t in zip(table["one"], table["name"])]
    table = table[table["k"].isin(keys)].sort_values("popularity", ascending=False)
    return table.drop_duplicates("k").set_index("k")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("pairs", "turkish_catalogue", "tracks", "output_dir"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()

    pairs = pd.read_pickle(args.pairs)
    keys = sorted(pairs["k"].unique())
    column = {k: i for i, k in enumerate(keys)}
    users = pairs["user_id"].astype("category").cat.codes.to_numpy()
    counts = sp.csr_matrix(
        (pairs["playcount"].to_numpy(np.float32), (users, pairs["k"].map(column).to_numpy())),
        shape=(users.max() + 1, len(keys)),
    )
    model = ImplicitALSModel(weighting="binary", iterations=15, seed=42, **ALS).fit(counts)

    known = pairs.drop_duplicates("k").set_index("k").loc[keys]
    base = pd.DataFrame({"k": keys, "artist": known["artist"].to_numpy(), "name": known["name"].to_numpy(),
                         "turkish": known["tr"].to_numpy(bool)})
    turkish = pd.read_csv(args.turkish_catalogue, keep_default_na=False, na_values={c: [""] for c in FEATURES})
    turkish = turkish.set_index("k")
    foreign = foreign_features(args.tracks, set(base.loc[~base["turkish"], "k"]))
    core = turkish[turkish["tier"] == "core"]
    if set(core.index) != set(base.loc[base["turkish"], "k"]):
        raise SystemExit("error: the Turkish catalogue and the pairs do not list the same core tracks")
    sources = pd.concat([core[["id", *FEATURES]], foreign[["id", *FEATURES]]]).reindex(keys)
    base["spotify_id"] = sources["id"].fillna("").to_numpy()
    base[list(FEATURES)] = sources[list(FEATURES)].to_numpy(float)
    base["tier"] = np.where(base["turkish"], "core", "other")
    extra = turkish[turkish["tier"] != "core"].reset_index().rename(columns={"id": "spotify_id"})
    extra["turkish"] = True
    catalogue = pd.concat([base, extra[[*base.columns, "popularity"]]], ignore_index=True)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    catalogue.to_csv(args.output_dir / "catalogue.csv", index=False, encoding="utf-8")
    np.savez(args.output_dir / "model.npz", item_factors=model.item_factors,
             listeners=np.diff(counts.tocsc().indptr).astype(np.int32), plays=np.asarray(counts.sum(axis=0)).ravel())
    info = {"params": {**ALS, "weighting": "binary", "iterations": 15}, "seed": 42, "users": model.n_users,
            "items": model.n_items, "pairs": model.nnz, "turkish_core": int(base["turkish"].sum()),
            "catalogue": len(catalogue), "tiers": catalogue["tier"].value_counts().to_dict(),
            "note": "Fitted on all pairs, no held-out split. Example lists only."}
    (args.output_dir / "model_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
