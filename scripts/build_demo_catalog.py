"""Build the optional track catalogue behind "Add a song" in the demo.

    python -m scripts.build_demo_catalog data/demo_build <music4all_dir> [--playlist <tsv>] [--tracks 30000]

Writes ``demo/catalog_data.js`` (gitignored, about 10 MB): the most listened tracks of the demo
model with their factors in 8 bits, so that ``demo/features/live.js`` can fold in a changed history
in the browser. The model is not retrained and nothing here was evaluated. With ``--playlist``, the
track numbers of the private playlist are added to the gitignored ``demo/playlist_data.js``.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from scripts.build_demo_data import MOODS, DemoBuilder, _norm, match_history, match_playlist, pick_profile_users
from src.models.taste_extensions import compute_universal_taste_profile

AUDIO_DIMS = 40  # main directions of the 104 MFCC columns; the content weight is only 0.1
LIVE_LINE = "window.DEMO_DATA.users.playlist.live = "
HISTORY_LINE = "window.DEMO_DATA.users.history.live = "


def to_int8(rows: np.ndarray, axis: int) -> tuple[np.ndarray, np.ndarray]:
    """Scale each row (axis=1) or column (axis=0) to -127..127 and return the scales."""
    scale = np.abs(rows).max(axis=axis) / 127
    scale[scale == 0] = 1
    return np.rint(rows / (scale[:, None] if axis == 1 else scale)).astype(np.int8), scale.astype(np.float32)


def pick_tracks(listeners: np.ndarray, histories: list[np.ndarray], ids: np.ndarray, n: int) -> np.ndarray:
    """The n tracks with most listeners plus every track of the shown histories, in id order."""
    top = np.argsort(-listeners, kind="stable")[:n]
    chosen = np.unique(np.concatenate([top, *histories]))
    return chosen[np.argsort(ids[chosen], kind="stable")]


def catalogue(builder: DemoBuilder, listeners: np.ndarray, chosen: np.ndarray, n_genres: int) -> dict:
    meta = builder.meta.iloc[chosen]
    factors, factor_scale = to_int8(builder.factors[chosen].astype(np.float64), axis=1)
    features = builder.features.tocsr()
    n_audio = features.shape[1] - n_genres
    audio = features[:, :n_audio].toarray()
    _, axes = np.linalg.eigh(audio.T @ audio)
    audio, audio_scale = to_int8((audio @ axes[:, -AUDIO_DIMS:])[chosen], axis=1)
    genre = features[:, n_audio:][chosen].tocsr()
    sound, sound_scale = to_int8(builder.sound[chosen], axis=0)
    names = sorted({g for i in chosen for g in builder.genres[i]})
    place = {g: i for i, g in enumerate(names)}
    shown = [[place[g] for g in builder.genres[i]] for i in chosen]
    number = lambda c: meta[c].astype(float).to_numpy()
    milli = lambda c: np.where(np.isnan(number(c)), 65535, np.rint(number(c) * 1000)).astype(np.uint16)
    mood = {m: i for i, m in enumerate(MOODS)}
    y = builder.factors.astype(np.float64)
    parts = [  # the same order as in demo/features/live.js, the wide types first
        (y.T @ y).astype(np.float32).ravel(), factor_scale, audio_scale, sound_scale,
        builder.popularity[chosen].astype(np.float32), builder.play_pct[chosen].astype(np.float32),
        genre.indptr.astype(np.uint32), np.cumsum([0] + [len(s) for s in shown]).astype(np.uint32), genre.data.astype(np.float32),
        milli("valence"), milli("energy"), genre.indices.astype(np.uint16), np.concatenate([np.array(s, dtype=np.uint16) for s in shown]),
        np.where(np.isnan(number("danceability")), 255, np.rint(np.nan_to_num(number("danceability")) * 100)).astype(np.uint8),
        np.nan_to_num(np.rint(number("tempo"))).clip(0, 255).astype(np.uint8),
        np.array([mood.get(m, 0) for m in builder.moods[chosen]], dtype=np.uint8), builder.has_content[chosen].astype(np.uint8),
        factors.ravel(), audio.ravel(), sound.ravel(),
    ]
    text = "\n".join("\t".join(str(v).replace("\t", " ").replace("\n", " ") for v in row) for row in zip(meta["song"], meta["artist"], meta["spotify_id"]))
    als = builder.params["best_rq1_als_hyperparams"]
    return {
        "n": len(chosen), "dims": factors.shape[1], "audio": AUDIO_DIMS, "sound": sound.shape[1],
        "genre_nnz": int(genre.nnz), "shown_nnz": sum(map(len, shown)), "genres": names,
        "alpha": als["alpha"], "regularization": als["regularization"], "gamma": builder.params["rq3"]["gamma"],
        "all_tracks": len(builder.item_ids), "text": text,
        # Rows named like their album often carry the Spotify id of another song, so the page searches for these by name.
        "album": [k for k, (song, album) in enumerate(zip(meta["song"], meta["album_name"].fillna("").astype(str))) if _norm(song) and _norm(song) == _norm(album)],
        "data": base64.b64encode(b"".join(p.tobytes() for p in parts)).decode(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("music4all_dir", type=Path)
    parser.add_argument("--playlist", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--tracks", type=int, default=30000)
    args = parser.parse_args()

    counts = sp.load_npz(args.build_dir / "counts.npz")
    picked = pick_profile_users(compute_universal_taste_profile(counts), np.diff(counts.indptr))
    history = {n: slice(counts.indptr[u], counts.indptr[u + 1]) for n, u in picked.items()}
    items = {n: (counts.indices[s].astype(np.int64), counts.data[s]) for n, s in history.items()}
    builder = DemoBuilder(args.build_dir, args.music4all_dir)
    write(builder, np.load(args.build_dir / "model.npz")["listeners"], items, args.playlist, args.tracks, args.history)


def write(builder: DemoBuilder, listeners: np.ndarray, items: dict, playlist: Path | None, n: int, streaming: Path | None = None) -> None:
    private = match_playlist(playlist, builder.meta)[1] if playlist else np.zeros(0, np.int64)
    played = match_history(streaming, builder.meta) if streaming else {"items": np.zeros(0, np.int64), "plays": []}
    chosen = pick_tracks(listeners, [i for i, _ in items.values()] + [private, played["items"]], builder.ids, n)
    where = {int(i): k for k, i in enumerate(chosen)}
    n_genres = builder.features.shape[1] - 104
    out = catalogue(builder, listeners, chosen, n_genres)
    out["listeners"] = {name: {"items": [where[int(i)] for i in it], "plays": [int(p) for p in plays]} for name, (it, plays) in items.items()}
    target = Path("demo/catalog_data.js")
    target.write_text("// Local only, built by scripts/build_demo_catalog.py from Music4All-Onion and the demo model.\n"
                      "window.DEMO_CATALOG = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(target, f"{target.stat().st_size / 1e6:.1f} MB", len(chosen), "tracks")
    if len(private) or len(played["items"]):
        page = Path("demo/playlist_data.js")
        lines = [l for l in page.read_text(encoding="utf-8").splitlines() if not l.startswith((LIVE_LINE, HISTORY_LINE))]
        if len(private):
            lines.append(LIVE_LINE + json.dumps({"items": [where[int(i)] for i in private]}, separators=(",", ":")) + ";")
        if len(played["items"]):
            live = {"items": [where[int(i)] for i in played["items"]], "plays": [int(p) for p in played["plays"]]}
            lines.append(HISTORY_LINE + json.dumps(live, separators=(",", ":")) + ";")
        page.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(page, "live playlist", len(private), "live history", len(played["items"]))


if __name__ == "__main__":
    main()
