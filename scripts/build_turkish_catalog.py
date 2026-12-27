"""Pack the separate Turkish demo model for the browser.

    python -m scripts.build_turkish_catalog data/turkish_engine

Reads ``catalogue.csv`` and ``model.npz`` (written by scripts/build_turkish_model.py) and the track names in
``demo/catalog_data.js``, and writes ``demo/turkish_data.js`` (gitignored). ``demo/features/turkish-model.js`` uses it.
The model is a demo feature. It was not evaluated with the report's protocol and is not part of the report.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

import numpy as np

from scripts.build_demo_catalog import to_int8
from scripts.build_demo_data import MOODS
from scripts.turkish_engine import ALS, GAMMA, TurkishEngine, name_key


def main_names(path: Path) -> list[list[str]]:
    """Title, artists and Spotify id of the tracks in the browser's Music4All-Onion catalogue, in its own order."""
    text = path.read_text(encoding="utf-8")
    data = json.loads(text[text.index("{"): text.rindex("}") + 1])
    return [line.split("\t") for line in data["text"].split("\n")]


def pair_catalogues(engine: TurkishEngine, names: list[list[str]]) -> tuple[np.ndarray, list[list[int]], list[int]]:
    """Which tracks are in both catalogues, by the rules of ``MixedBuilder``.

    Returns the main number of every row of the Turkish engine (-1 without one), the pairs [main number, row], and
    the main tracks without a row whose artist counts as Turkish.
    """
    keys = [name_key(artist.split(",")[0], title) for title, artist, _ in names]
    index: dict[str, int] = {}
    for i, k in enumerate(keys):
        if not k.startswith("|") and not k.endswith("|"):
            index.setdefault(k, i)
    main_of = np.array([index.get(k, -1) for k in engine.keys], dtype=np.int32)
    pairs, artists = [], []
    for i, (k, (_, _, spotify)) in enumerate(zip(keys, names)):
        row = engine.index.get(k)
        if row is None and spotify:
            row = engine.by_spotify.get(spotify)
        if row is None:
            if k.split("|")[0] in engine.turkish_artists:
                artists.append(i)
            continue
        row = int(engine.same[row])
        pairs.append([i, row])
        if main_of[row] < 0:
            main_of[row] = i
    return main_of, pairs, artists


def pack(engine: TurkishEngine, names: list[list[str]]) -> dict:
    main_of, pairs, artists = pair_catalogues(engine, names)
    # Tracks that only this engine knows get the first numbers after the main catalogue; the others follow.
    own = main_of < 0
    number = np.empty(len(own), dtype=np.uint16)
    number[np.concatenate([np.flatnonzero(own), np.flatnonzero(~own)])] = np.arange(len(own))
    y = engine.factors.astype(np.float64)
    factors, factor_scale = to_int8(y, axis=1)
    audio, audio_scale = to_int8(engine.features.toarray(), axis=1)
    sound, sound_scale = to_int8(engine.sound, axis=0)
    column = lambda c: engine.meta[c].astype(float).to_numpy()
    milli = lambda c: np.where(np.isnan(column(c)), 65535, np.rint(column(c) * 1000)).astype(np.uint16)
    byte = lambda c, by: np.where(np.isnan(column(c)), 255, np.rint(np.nan_to_num(column(c)) * by).clip(0, 254)).astype(np.uint8)
    mood = {m: i for i, m in enumerate(MOODS)}
    parts = [  # the same order as in demo/features/turkish-model.js, the wide types first
        (y.T @ y).astype(np.float32).ravel(), factor_scale, audio_scale, sound_scale,
        engine.popularity[: engine.n].astype(np.float32), engine.play_pct[: engine.n].astype(np.float32),
        main_of, engine.same.astype(np.int32), number, milli("valence"), milli("energy"),
        byte("danceability", 100), byte("tempo", 1), byte("popularity", 1),
        np.array([mood.get(m, 0) for m in engine.moods], dtype=np.uint8), engine.has_content.astype(np.uint8),
        engine.turkish.astype(np.uint8), engine.style.astype(np.uint8), factors.ravel(), audio.ravel(), sound.ravel(),
    ]
    clean = lambda v: str(v).replace("\t", " ").replace("\n", " ")
    rows = zip(engine.meta["name"], engine.meta["artist"], engine.meta["spotify_id"])
    return {
        "main_tracks": len(names), "n": engine.n, "rows": len(own), "own": int(own.sum()), "dims": factors.shape[1],
        "audio": audio.shape[1], "sound": sound.shape[1], "alpha": ALS["alpha"], "regularization": ALS["regularization"],
        "gamma": GAMMA, "pairs": pairs, "artists": artists, "text": "\n".join("\t".join(map(clean, r)) for r in rows),
        "data": base64.b64encode(b"".join(p.tobytes() for p in parts)).decode(),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("turkish_dir", type=Path)
    parser.add_argument("--catalogue", type=Path, default=Path("demo/catalog_data.js"))
    parser.add_argument("--output", type=Path, default=Path("demo/turkish_data.js"))
    args = parser.parse_args()
    out = pack(TurkishEngine(args.turkish_dir), main_names(args.catalogue))
    args.output.write_text("// Local only, built by scripts/build_turkish_catalog.py. A demo feature, not in the report.\n"
                           "window.DEMO_TURKISH = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(args.output, f"{args.output.stat().st_size / 1e6:.1f} MB", out["rows"], "rows,", out["own"], "only here,",
          len(out["pairs"]), "in both,", len(out["artists"]), "more by Turkish artists")


if __name__ == "__main__":
    main()
