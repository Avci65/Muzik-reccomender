"""Build the offline demo data and the per-profile Top-10 table from the demo model.

    python -m scripts.build_demo_data data/demo_build <music4all_dir> [--playlist <tsv>]

Uses the v1.0 components with their validation-selected parameters and merges them with
``mixed_hybrid_round_robin``. The demo model has no held-out split, so the lists are
illustrations, not evaluation results. A playlist, when given, is written only to the
gitignored ``demo/playlist_data.js``.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

from src.ablation import UnifiedDiscoveryHybrid
from src.evaluator import select_top_k_deterministic
from src.knowledge_base import MusicKnowledgeBase
from src.metrics import compute_item_popularity
from src.models.content import (
    ContentHybridModel,
    load_music4all_tfidf_tsv_bz2,
    preprocess_content_features,
)
from src.models.repeat_discovery import mixed_hybrid_round_robin
from src.models.taste_extensions import compute_universal_taste_profile

K = 10
PARAMS = Path("docs/reports/t011_summaries/music4all_onion/val_selected_params.json")
LAMBDA1 = 0.2  # taste weight used in the v1.0 Music4All-Onion ablation
LAMBDAS = (0.0, 0.1, LAMBDA1, 0.4, 0.8)  # demo slider; only LAMBDA1 was evaluated
MOODS = ("any", "energetic_bright", "energetic_intense", "calm_bright", "calm_melancholic")
SOURCES = ("cf", "taste", "content", "repeat")


def fold_in_user(
    item_factors: np.ndarray, items: np.ndarray, confidence: np.ndarray, regularization: float
) -> np.ndarray:
    """Solve the ALS user step for one history with fixed item factors."""
    v = item_factors.astype(np.float64)
    vi = v[items]
    a = v.T @ v + (vi * (confidence - 1.0)[:, None]).T @ vi
    a += regularization * np.eye(v.shape[1])
    return np.linalg.solve(a, vi.T @ confidence)


def pick_profile_users(profile: dict[str, np.ndarray], n_tracks: np.ndarray) -> dict[str, int]:
    """Pick one user per type by rule: the user nearest the median of an extreme decile.

    Only users with 50-500 distinct tracks are considered. No list is inspected.
    """
    pool = np.flatnonzero((n_tracks >= 50) & (n_tracks <= 500))
    pop, rep = profile["mean_pop_pct_u"][pool], profile["repeat_intensity_u"][pool]
    groups = {
        "mainstream": (pop, pop >= np.quantile(pop, 0.9)),
        "niche": (pop, pop <= np.quantile(pop, 0.1)),
        "repeat_heavy": (rep, rep >= np.quantile(rep, 0.9)),
    }
    return {
        name: int(pool[mask][np.argmin(np.abs(values[mask] - np.median(values[mask])))])
        for name, (values, mask) in groups.items()
    }


def recommend(
    scores: dict[str, np.ndarray],
    seen: np.ndarray,
    mood_mask: np.ndarray,
    canonical_ids: np.ndarray,
    k: int = K,
) -> dict[str, list[int]]:
    """Return the four component lists and their round-robin merge for one user."""
    lists = {}
    for source in SOURCES:
        eligible = (seen if source == "repeat" else ~seen) & mood_mask
        row = scores["cf" if source == "repeat" else source]
        lists[source] = [
            int(i) for i in select_top_k_deterministic(row, eligible, canonical_ids, k)
        ]
    lists["mixed"] = mixed_hybrid_round_robin(*(lists[s] for s in SOURCES), k)
    return lists


def taste_scores(
    cf: np.ndarray, history: sp.csr_matrix, popularity: np.ndarray, mean_pop: float, lambda1: float
) -> np.ndarray:
    """Taste-aware scores of one user for one taste weight."""
    return UnifiedDiscoveryHybrid(
        lambda users: cf[None, :], history, popularity, np.array([mean_pop]), np.zeros(1), lambda1=lambda1
    ).score_batch(np.array([0]))[0]


def slot_sources(lists: dict[str, list[int]]) -> list[str]:
    """Name the component whose turn placed each track in the merged list."""
    pools = {s: iter(lists[s]) for s in SOURCES}
    placed: dict[int, str] = {}
    while pools and len(placed) < len(lists["mixed"]):
        for source in list(pools):
            item = next((i for i in pools[source] if i not in placed), None)
            if item is None:
                del pools[source]
            elif len(placed) < len(lists["mixed"]):
                placed[item] = source
    if list(placed) != lists["mixed"]:
        raise RuntimeError("source labels disagree with mixed_hybrid_round_robin")
    return list(placed.values())


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"\s*[\(\[].*?[\)\]]", "", text)
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"\s+-\s+.*$", "", text)).strip()


def match_playlist(path: Path, meta: pd.DataFrame) -> tuple[int, np.ndarray]:
    """Match a playlist TSV (spotify_id, title, artists, ...) to catalogue columns."""
    by_spotify = dict(zip(meta["spotify_id"], meta.index))
    by_name: dict[tuple[str, str], int] = {}
    for idx, artist, song in zip(meta.index, meta["artist"], meta["song"]):
        by_name.setdefault((_norm(artist.split(",")[0]), _norm(song)), idx)
    rows = [r for r in csv.reader(path.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE) if r]
    found = set()
    for spotify_id, title, artists, *_ in rows:
        first = artists.split(",")[0]
        idx = by_spotify.get(spotify_id)
        for name in (first, first.split("&")[0]):
            idx = by_name.get((_norm(name), _norm(title))) if idx is None else idx
        if idx is not None:
            found.add(int(idx))
    return len(rows), np.array(sorted(found), dtype=np.int64)


def load_metadata(music4all_dir: Path, item_ids: list[str]) -> pd.DataFrame:
    meta = pd.DataFrame({"id": item_ids})
    for name in ("id_information", "id_metadata", "id_genres"):
        table = pd.read_csv(music4all_dir / f"{name}.csv", sep="\t", quoting=csv.QUOTE_NONE)
        meta = meta.merge(table, on="id", how="left", validate="one_to_one")
    for column in ("artist", "song", "genres", "spotify_id"):
        meta[column] = meta[column].fillna("").astype(str)
    return meta


class DemoBuilder:
    def __init__(self, build_dir: Path, music4all_dir: Path) -> None:
        self.params = json.loads(PARAMS.read_text(encoding="utf-8"))
        self.item_ids = json.loads((build_dir / "item_ids.json").read_text(encoding="utf-8"))
        self.ids = np.asarray(self.item_ids)
        model = np.load(build_dir / "model.npz")
        self.factors = model["item_factors"]
        self.unit = self.factors / np.maximum(
            np.linalg.norm(self.factors, axis=1, keepdims=True), 1e-12
        )
        self.popularity = compute_item_popularity(model["listeners"])
        self.play_pct = pd.Series(model["plays"]).rank(pct=True).to_numpy()
        self.meta = load_metadata(music4all_dir, self.item_ids)
        self.genres = [
            list(dict.fromkeys(g.strip() for g in text.split(",") if g.strip()))
            for text in self.meta["genres"]
        ]
        self.moods = np.array(
            [
                MusicKnowledgeBase.derive_mood(e, v) or ""
                for e, v in zip(self.meta["energy"].astype(float), self.meta["valence"].astype(float))
            ]
        )
        index = {item: i for i, item in enumerate(self.item_ids)}
        genre_block = load_music4all_tfidf_tsv_bz2(music4all_dir / "id_genres_tf-idf.tsv.bz2", index)
        mfcc = (
            pd.read_csv(music4all_dir / "id_mfcc_stats.tsv.bz2", sep="\t", index_col="id")
            .reindex(self.item_ids)
            .to_numpy(np.float64)
        )
        # The evaluated hybrid also uses id_musicnn, which is not available locally.
        self.features, self.has_content = preprocess_content_features(
            [(mfcc, np.isfinite(mfcc).any(axis=1))], [genre_block]
        )

    def build_user(self, label: str, items: np.ndarray, plays: np.ndarray, *, known_plays: bool) -> dict:
        n_items = len(self.item_ids)
        history = sp.csr_matrix((plays.astype(np.float32), (np.zeros(len(items), int), items)), (1, n_items))
        als = self.params["best_rq1_als_hyperparams"]
        confidence = 1.0 + als["alpha"] * np.log1p(plays.astype(np.float64))
        user = fold_in_user(self.factors, items, confidence, als["regularization"])
        cf = (self.factors @ user).astype(np.float32)[None, :]
        cf_fn = lambda users: cf
        mean_pop = float(np.average(self.play_pct[items], weights=plays))
        one = np.array([0])
        taste = {w: taste_scores(cf[0], history, self.popularity, mean_pop, w) for w in LAMBDAS}
        scores = {
            "cf": cf[0],
            "taste": taste[LAMBDA1],
            "content": ContentHybridModel(
                cf_fn, history, self.features, self.has_content, self.params["rq3"]["gamma"]
            ).score_batch(one)[0],
        }
        seen = np.zeros(n_items, dtype=bool)
        seen[items] = True
        play_of = dict(zip(items.tolist(), plays.tolist()))
        artists, genre_plays = Counter(), Counter()
        for i, p in play_of.items():
            artists[self.meta.at[i, "artist"]] += p if known_plays else 1
            genre_plays.update({g: 1 for g in self.genres[i]})
        top_genres = [g for g, _ in genre_plays.most_common(10)]

        def describe(i: int, source: str, lambda1: float = LAMBDA1) -> dict:
            row = self.meta.iloc[i]
            if source == "repeat":
                reason = (
                    f"You already play this track ({int(play_of[i])} plays)."
                    if known_plays
                    else "Already in the playlist (play count unknown)."
                )
            elif source == "taste":
                penalty = lambda1 * (1 - mean_pop) * self.popularity[i]
                reason = "The taste step is off, so this is the collaborative order." if lambda1 == 0 else (
                    f"Still ranks high after the taste step, which took {penalty:.3f} off its score "
                    f"for popularity {self.popularity[i]:.2f}."
                )
            else:
                near = int(items[np.argmax(self.unit[items] @ self.unit[i])])
                reason = f"Its listening pattern is closest to {self.meta.at[near, 'song']} ({self.meta.at[near, 'artist']}) in the history."
                shared = [g for g in self.genres[i] if g in top_genres][:3]
                if source == "content" and shared:
                    reason = f"Shares genres with the history: {', '.join(shared)}."
            return {
                "title": row["song"], "artist": row["artist"], "genres": self.genres[i][:3],
                "spotify_id": row["spotify_id"], "reason": reason,
                "energy": None if pd.isna(row["energy"]) else round(float(row["energy"]), 2),
                "valence": None if pd.isna(row["valence"]) else round(float(row["valence"]), 2),
                "mood": self.moods[i] or None,
            }

        by_mood = {}
        taste_by_lambda: dict[str, dict] = {str(w): {} for w in LAMBDAS if w != LAMBDA1}
        for mood in MOODS:
            mask = np.ones(n_items, bool) if mood == "any" else self.moods == mood
            lists = recommend(scores, seen, mask, self.ids)
            by_mood[mood] = {
                s: [{**describe(i, s), "source": s} for i in lists[s]] for s in SOURCES
            }
            by_mood[mood]["mixed"] = [
                {**describe(i, s), "source": s, "in_lists": [c for c in SOURCES if i in lists[c]]}
                for i, s in zip(lists["mixed"], slot_sources(lists))
            ]
            # The other three lists do not depend on lambda, and the page redoes the merge.
            for w in LAMBDAS:
                if w != LAMBDA1:
                    top = select_top_k_deterministic(taste[w], ~seen & mask, self.ids, K)
                    taste_by_lambda[str(w)][mood] = [
                        {**describe(int(i), "taste", w), "source": "taste"} for i in top
                    ]
        return {
            "label": label,
            "profile": {
                "n_playlist": len(items), "n_matched": len(items), "known_plays": known_plays,
                "mean_popularity": round(mean_pop, 2),
                "penalty_per_lambda": round(1 - mean_pop, 4),
                "repeat_intensity": round(1 - len(items) / float(plays.sum()), 2) if known_plays else None,
                "top_artists": [{"name": a, "count": int(c)} for a, c in artists.most_common(10)],
                "top_genres": [{"name": g, "count": int(c)} for g, c in genre_plays.most_common(10)],
            },
            "lists": by_mood["any"],
            "moods": by_mood,
            "taste_by_lambda": taste_by_lambda,
        }


def _tex(text: str, limit: int) -> str:
    text = text if len(text) <= limit else text[: limit - 3].rstrip() + "..."
    return re.sub(r"([&%$#_{}])", r"\\\1", text).replace("~", r"\textasciitilde{}")


def topk_table(users: dict[str, dict]) -> str:
    """LaTeX body for the Top-10 mixed list of each listener profile."""
    tag = {"cf": "C", "taste": "T", "content": "A", "repeat": "R"}
    names = list(users)
    lines = [r"\begin{tabular}{@{}r" + "l@{\\hspace{3pt}}c" * len(names) + "@{}}", r"\toprule"]

    def header(cells: list[str]) -> str:
        return "& " + " & ".join(rf"\multicolumn{{2}}{{l}}{{{c}}}" for c in cells) + r" \\"

    profiles = [users[n]["profile"] for n in names]
    lines.append(header([rf"\textbf{{{users[n]['label']}}}" for n in names]))
    lines.append(header([
        f"Mean popularity {p['mean_popularity']:.2f}, repeat share {p['repeat_intensity']:.2f}" for p in profiles
    ]))
    lines.append(header([
        "Most played: " + _tex(", ".join(a["name"] for a in p["top_artists"][:2]), 38) for p in profiles
    ]))
    lines.append(r"\midrule")
    for rank in range(K):
        cells = []
        for n in names:
            item = users[n]["lists"]["mixed"][rank]
            cells.append(f"{_tex(item['title'], 30)} -- {_tex(item['artist'], 26)} & {tag[item['source']]}")
        lines.append(f"{rank + 1} & " + " & ".join(cells) + r" \\")
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("music4all_dir", type=Path)
    parser.add_argument("--playlist", type=Path)
    args = parser.parse_args()

    counts = sp.load_npz(args.build_dir / "counts.npz")
    picked = pick_profile_users(compute_universal_taste_profile(counts), np.diff(counts.indptr))
    builder = DemoBuilder(args.build_dir, args.music4all_dir)
    labels = {
        "mainstream": "Mainstream listener", "niche": "Niche listener",
        "repeat_heavy": "Repeat-heavy listener",
    }
    users = {}
    for name, u in picked.items():
        span = slice(counts.indptr[u], counts.indptr[u + 1])
        users[name] = builder.build_user(
            labels[name], counts.indices[span].astype(np.int64), counts.data[span], known_plays=True
        )
    first = users["mainstream"]
    payload = {"profile": first["profile"], "lists": first["lists"], "users": users}
    demo = Path("demo")
    (demo / "demo_data.js").write_text(
        "// Built by scripts/build_demo_data.py from Music4All-Onion. Illustrative lists, not evaluation results.\n"
        "window.DEMO_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")
    Path("report/tables/v11_topk_profiles.tex").write_text(topk_table(users), encoding="utf-8")

    if args.playlist:
        n_rows, items = match_playlist(args.playlist, builder.meta)
        user = builder.build_user("Playlist listener", items, np.ones(len(items)), known_plays=False)
        user["profile"]["n_playlist"] = n_rows
        (demo / "playlist_data.js").write_text(
            "// Local only. Never commit.\nwindow.DEMO_DATA.users.playlist = "
            + json.dumps(user, ensure_ascii=False) + ";\n", encoding="utf-8")
        print("playlist rows", n_rows, "matched", len(items))


if __name__ == "__main__":
    main()
