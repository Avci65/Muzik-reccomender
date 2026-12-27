"""Build the offline demo data and the per-profile Top-10 table from the demo model.

    python -m scripts.build_demo_data data/demo_build <music4all_dir> [--playlist <tsv>] [--history <folder>] [--person <name>]

Uses the v1.0 components with their validation-selected parameters and merges them with
``mixed_hybrid_round_robin``. The demo model has no held-out split, so the lists are
illustrations, not evaluation results. A playlist or a Spotify streaming history, when given, is written only to the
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
SOUND_WEIGHTS = (0.5, 0.75, 1.0)  # experimental "Sound match" setting; none of these was evaluated
SOUND_POOL = 200  # candidates of each ranking that the setting may reorder
SOUND_NEIGHBOURS = 3
MIN_PLAY_MS = 30_000  # a shorter play is a skip, not a play
LISTS = 3  # demo setting: the page can show the next ten tracks; only the first list follows the report
PER_ARTIST = 2  # demo setting: optional limit per artist in one list; not evaluated
MOODS = ("any", "energetic_bright", "energetic_intense", "calm_bright", "calm_melancholic")
SOURCES = ("cf", "taste", "content", "repeat")


PLAY_BINS = ((1, 1), (2, 2), (3, 5), (6, 10), (11, 20), (21, None))


def history_weights(
    item_factors: np.ndarray, items: np.ndarray, confidence: np.ndarray, regularization: float
) -> np.ndarray:
    """Split the ALS user step into one column per history track (Hu et al. 2008, explanations).

    ``item_factors[i] @ history_weights(...)`` gives the part of the score of item i that comes
    from each history track. The parts add up to the score, and the columns to the user factors.
    """
    v = item_factors.astype(np.float64)
    vi = v[items]
    a = v.T @ v + (vi * (confidence - 1.0)[:, None]).T @ vi
    a += regularization * np.eye(v.shape[1])
    return np.linalg.solve(a, vi.T) * confidence


def fold_in_user(
    item_factors: np.ndarray, items: np.ndarray, confidence: np.ndarray, regularization: float
) -> np.ndarray:
    """Solve the ALS user step for one history with fixed item factors."""
    return history_weights(item_factors, items, confidence, regularization).sum(axis=1)


def shannon_entropy(counts: np.ndarray) -> float:
    """Shannon entropy in nats, the same formula as H_u in src/models/taste.py."""
    p = np.asarray(counts, dtype=np.float64)
    p = p[p > 0] / p.sum()
    return float(-np.dot(p, np.log(p)))


def play_histogram(plays: np.ndarray) -> list[dict]:
    """Number of tracks in each play-count bin."""
    return [
        {
            "label": f"{lo}" if lo == hi else f"{lo}+" if hi is None else f"{lo}\u2013{hi}",
            "tracks": int(((plays >= lo) & (plays <= (np.inf if hi is None else hi))).sum()),
        }
        for lo, hi in PLAY_BINS
    ]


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
    """Match a playlist TSV (spotify_id, title, artists, ...) to catalogue columns.

    Artist and title come first. The Spotify id counts only when the titles agree, because some
    Music4All rows carry the id of another song of the album (the row "Parachutes" has the id of "Yellow").
    """
    by_spotify = dict(zip(meta["spotify_id"], meta.index))
    by_name: dict[tuple[str, str], int] = {}
    for idx, artist, song in zip(meta.index, meta["artist"], meta["song"]):
        by_name.setdefault((_norm(artist.split(",")[0]), _norm(song)), idx)
    rows = [r for r in csv.reader(path.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE) if r]
    found = set()
    for spotify_id, title, artists, *_ in rows:
        first = artists.split(",")[0]
        idx = None
        for name in (first, first.split("&")[0]):
            idx = by_name.get((_norm(name), _norm(title))) if idx is None else idx
        same = by_spotify.get(spotify_id)
        if idx is None and same is not None and _norm(meta.at[same, "song"]) == _norm(title):
            idx = same
        if idx is not None:
            found.add(int(idx))
    return len(rows), np.array(sorted(found), dtype=np.int64)


def match_history(folder: Path, meta: pd.DataFrame, min_ms: int = MIN_PLAY_MS) -> dict:
    """Count plays in a Spotify export (StreamingHistory_music_*.json) and match them to catalogue columns by name."""
    by_name: dict[tuple[str, str], int] = {}
    for idx, artist, song in zip(meta.index, meta["artist"], meta["song"]):
        by_name.setdefault((_norm(artist.split(",")[0]), _norm(song)), idx)
    counts: Counter = Counter()
    for file in sorted(folder.glob("StreamingHistory_music_*.json")):
        for row in json.loads(file.read_text(encoding="utf-8")):
            if row["msPlayed"] >= min_ms:
                counts[(row["artistName"], row["trackName"])] += 1
    plays: Counter = Counter()
    for (artist, title), n in counts.items():
        song = _norm(title)
        idx = next((by_name[(a, song)] for a in (_norm(artist), _norm(artist.split("&")[0])) if a and song and (a, song) in by_name), None)
        if idx is not None:
            plays[int(idx)] += n
    items = np.array(sorted(plays), dtype=np.int64)
    return {"items": items, "plays": np.array([plays[int(i)] for i in items], dtype=np.int64),
            "all_tracks": len(counts), "all_plays": sum(counts.values())}


def usual_range(values: np.ndarray) -> list[float] | None:
    """First quartile, median and third quartile of the values that are present."""
    values = np.asarray(values, dtype=np.float64)
    values = values[np.isfinite(values)]
    return [round(float(q), 3) for q in np.percentile(values, [25, 50, 75])] if len(values) else None


def sound_space(mfcc_means: np.ndarray, tempo: np.ndarray, danceability: np.ndarray, energy: np.ndarray) -> np.ndarray:
    """Timbre (13 MFCC means) and rhythm (log tempo, danceability, energy), with equal weight for both groups."""
    blocks = []
    for block in (mfcc_means, np.column_stack([np.log(tempo), danceability, energy])):
        spread = np.nanstd(block, axis=0)
        z = (block - np.nanmean(block, axis=0)) / np.where(spread > 0, spread, 1.0)
        blocks.append(np.nan_to_num(z) / np.sqrt(block.shape[1]))
    return np.hstack(blocks)


def sound_neighbours(space: np.ndarray, items: np.ndarray, k: int = SOUND_NEIGHBOURS) -> tuple[np.ndarray, np.ndarray]:
    """Mean distance of every track to its k nearest known tracks, and which ones those are."""
    known = space[items]
    squared = (space**2).sum(1)[:, None] + (known**2).sum(1)[None, :] - 2 * space @ known.T
    distance = np.sqrt(np.clip(squared, 0.0, None))
    near = np.argsort(distance, axis=1, kind="stable")[:, :k]
    return np.take_along_axis(distance, near, axis=1).mean(axis=1), items[near]


def sound_match(
    scores: np.ndarray, distance: np.ndarray, eligible: np.ndarray, ids: np.ndarray, weight: float, k: int = K
) -> list[tuple[int, int]]:
    """Reorder the best candidates by sound. Returns (track, its rank before the reordering)."""
    pool = np.asarray(select_top_k_deterministic(scores, eligible, ids, min(SOUND_POOL, int(eligible.sum()))), dtype=int)

    def scaled(x: np.ndarray) -> np.ndarray:
        span = np.ptp(x)
        return (x - x.min()) / span if span > 0 else np.zeros(len(x))

    if not len(pool):
        return []
    mixed = (1 - weight) * scaled(scores[pool].astype(float)) - weight * scaled(distance[pool])
    return [(int(pool[r]), int(r) + 1) for r in np.argsort(-mixed, kind="stable")[:k]]


def deep_ranking(items: list[int], artists: np.ndarray, k: int = K) -> list[tuple[int, int]]:
    """Keep what the page needs of one ranking for LISTS lists, with and without the artist limit, as (track, rank)."""
    keep, left = set(range(min(LISTS * k, len(items)))), list(range(len(items)))
    for _ in range(LISTS):
        used: Counter = Counter()
        taken = set()
        for r in left:
            if len(taken) == k:
                break
            artist = artists[items[r]]
            if used[artist] < PER_ARTIST:
                used[artist] += 1
                taken.add(r)
        keep |= taken
        left = [r for r in left if r not in taken]
    return [(int(items[r]), r + 1) for r in sorted(keep)]


def deep_lists(cf, content, taste, distance, seen, masks, ids, artists, slot_new, slot_known) -> dict:
    """Longer rankings for every mood, taste weight and Sound match weight, as [slot of the track, rank].

    With Sound match the rank before the reordering comes third. ``slot_new`` and ``slot_known`` store a track once.
    """
    names = np.array([str(a).split(",")[0].strip().lower() for a in artists])

    def plain(scores: np.ndarray, eligible: np.ndarray, slot) -> list[list[int]]:
        ranked = select_top_k_deterministic(scores, eligible, ids, min(3000, int(eligible.sum())))
        return [[slot(i), rank] for i, rank in deep_ranking(ranked, names)]

    def by_sound(scores: np.ndarray, eligible: np.ndarray, weight: float) -> list[list[int]]:
        pairs = sound_match(scores, distance, eligible, ids, weight, k=SOUND_POOL)
        return [[slot_new(i), rank, pairs[rank - 1][1]] for i, rank in deep_ranking([i for i, _ in pairs], names)]

    out: dict[str, dict] = {"0": {}}
    for mood, mask in masks.items():
        new = ~seen & mask
        out["0"][mood] = {
            "cf": plain(cf, new, slot_new), "content": plain(content, new, slot_new),
            "taste": {str(w): plain(s, new, slot_new) for w, s in taste.items()},
            "repeat": plain(cf, seen & mask, slot_known),
        }
        for weight in SOUND_WEIGHTS:
            out.setdefault(str(weight), {})[mood] = {
                "cf": by_sound(cf, new, weight), "content": by_sound(content, new, weight),
                "taste": {str(w): by_sound(s, new, weight) for w, s in taste.items()},
            }
    return out


def load_metadata(music4all_dir: Path, item_ids: list[str]) -> pd.DataFrame:
    meta = pd.DataFrame({"id": item_ids})
    for name in ("id_information", "id_metadata", "id_genres"):
        table = pd.read_csv(music4all_dir / f"{name}.csv", sep="\t", quoting=csv.QUOTE_NONE)
        meta = meta.merge(table, on="id", how="left", validate="one_to_one")
    for column in ("artist", "song", "genres", "spotify_id"):
        meta[column] = meta[column].fillna("").astype(str)
    meta["tempo"] = meta["tempo"].astype(float).where(meta["tempo"].astype(float) > 0)  # 0 means not detected
    return meta


class DemoBuilder:
    def __init__(self, build_dir: Path, music4all_dir: Path) -> None:
        self.params = json.loads(PARAMS.read_text(encoding="utf-8"))
        self.item_ids = json.loads((build_dir / "item_ids.json").read_text(encoding="utf-8"))
        self.ids = np.asarray(self.item_ids)
        model = np.load(build_dir / "model.npz")
        self.factors = model["item_factors"]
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
        audio = self.meta[["tempo", "danceability", "energy"]].astype(float).to_numpy()
        self.sound = sound_space(mfcc[:, :13], *audio.T)
        # The evaluated hybrid also uses id_musicnn, which is not available locally.
        self.features, self.has_content = preprocess_content_features(
            [(mfcc, np.isfinite(mfcc).any(axis=1))], [genre_block]
        )

    def position(self, i: int) -> list[float] | None:
        """Valence and energy of one track, or None when either is missing."""
        valence, energy = float(self.meta.at[i, "valence"]), float(self.meta.at[i, "energy"])
        return None if np.isnan(valence) or np.isnan(energy) else [round(valence, 3), round(energy, 3)]

    def build_user(self, label: str, items: np.ndarray, plays: np.ndarray, *, known_plays: bool) -> dict:
        n_items = len(self.item_ids)
        history = sp.csr_matrix((plays.astype(np.float32), (np.zeros(len(items), int), items)), (1, n_items))
        als = self.params["best_rq1_als_hyperparams"]
        confidence = 1.0 + als["alpha"] * np.log1p(plays.astype(np.float64))
        weights = history_weights(self.factors, items, confidence, als["regularization"])
        user = weights.sum(axis=1)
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
        # Rank of every new track in the plain collaborative order, without a mood filter.
        order = np.lexsort((self.ids, -np.where(seen, -np.inf, cf[0])))
        cf_rank = np.empty(n_items, dtype=np.int64)
        cf_rank[order] = np.arange(1, n_items + 1)
        play_of = dict(zip(items.tolist(), plays.tolist()))
        artists, genre_plays = Counter(), Counter()
        for i, p in play_of.items():
            artists[self.meta.at[i, "artist"]] += p if known_plays else 1
            genre_plays.update({g: 1 for g in self.genres[i]})
        top_genres = [g for g, _ in genre_plays.most_common(10)]

        def describe(i: int, source: str, lambda1: float = LAMBDA1) -> dict:
            row = self.meta.iloc[i]
            extra = {"popularity": round(float(self.popularity[i]), 3)}
            if source != "repeat":
                # Taste and content start from the collaborative score, so these tracks explain them too.
                parts = self.factors[i].astype(np.float64) @ weights
                top = items[np.argsort(-parts, kind="stable")[:3]]
                extra["because"] = [f"{self.meta.at[j, 'song']} ({self.meta.at[j, 'artist']})" for j in top]
                extra["because_at"] = [self.position(j) for j in top]
                extra["because_id"] = [self.meta.at[j, "spotify_id"] for j in top]
            if source == "repeat":
                reason = (
                    f"You already play this track ({int(play_of[i])} plays)."
                    if known_plays
                    else "Already in the playlist (play count unknown)."
                )
                extra["plays"] = int(play_of[i]) if known_plays else None
            elif source == "taste":
                penalty = lambda1 * (1 - mean_pop) * self.popularity[i]
                reason = "The taste step is off, so this is the collaborative order." if lambda1 == 0 else (
                    f"Still ranks high after the taste step, which took {penalty:.3f} off its score "
                    f"for popularity {self.popularity[i]:.2f}."
                )
            else:
                reason = f"These tracks in the history add most to its score: {', '.join(extra['because'])}."
                shared = [g for g in self.genres[i] if g in top_genres][:3]
                if source == "content" and shared:
                    extra["shared_genres"] = shared
                    reason = f"Shares genres with the history: {', '.join(shared)}."
            if source != "repeat":
                extra["cf_rank"] = int(cf_rank[i])
            return {
                **extra,
                "title": row["song"], "artist": row["artist"], "genres": self.genres[i][:3],
                "spotify_id": row["spotify_id"], "reason": reason,
                "energy": None if pd.isna(row["energy"]) else round(float(row["energy"]), 2),
                "valence": None if pd.isna(row["valence"]) else round(float(row["valence"]), 2),
                # Only the experimental Sound match setting reads these two.
                "danceability": None if pd.isna(row["danceability"]) else round(float(row["danceability"]), 2),
                "tempo": None if pd.isna(row["tempo"]) else round(float(row["tempo"])),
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
        # Experimental: the same rankings, reordered by closeness in sound. Tracks are stored once.
        distance, nearest = sound_neighbours(self.sound, items)
        sound_tracks: list[dict] = []
        slot: dict[int, int] = {}

        def store(pairs: list[tuple[int, int]]) -> list[list[int]]:
            for i, _ in pairs:
                if i not in slot:
                    slot[i] = len(sound_tracks)
                    track = describe(i, "content")
                    del track["reason"]
                    track["sound_like"] = [
                        {"title": self.meta.at[j, "song"], "artist": self.meta.at[j, "artist"],
                         "spotify_id": self.meta.at[j, "spotify_id"],
                         "tempo": None if pd.isna(self.meta.at[j, "tempo"]) else round(float(self.meta.at[j, "tempo"])),
                         "at": self.position(j)}
                        for j in nearest[i]
                    ]
                    sound_tracks.append(track)
            return [[slot[i], before] for i, before in pairs]

        sound_lists: dict[str, dict] = {}
        for weight in SOUND_WEIGHTS:
            sound_lists[str(weight)] = {}
            for mood in MOODS:
                eligible = ~seen & (np.ones(n_items, bool) if mood == "any" else self.moods == mood)
                pick = lambda s: store(sound_match(s, distance, eligible, self.ids, weight))
                sound_lists[str(weight)][mood] = {
                    "cf": pick(scores["cf"]), "content": pick(scores["content"]),
                    "taste": {str(w): pick(taste[w]) for w in LAMBDAS},
                }
        known_tracks: list[dict] = []
        known_slot: dict[int, int] = {}

        def store_known(i: int) -> int:
            if i not in known_slot:
                known_slot[i] = len(known_tracks)
                known_tracks.append({**describe(i, "repeat"), "source": "repeat"})
            return known_slot[i]

        deep = deep_lists(
            scores["cf"], scores["content"], taste, distance, seen,
            {m: np.ones(n_items, bool) if m == "any" else self.moods == m for m in MOODS},
            self.ids, self.meta["artist"].to_numpy(), lambda i: store([(i, 0)])[0][0], store_known,
        )
        artist_counts = np.array(list(artists.values()), dtype=np.float64)
        entropy = shannon_entropy(artist_counts)
        track_moods = self.moods[items]
        audio = self.meta.loc[items, ["energy", "valence"]].astype(float).dropna()
        most_played = sorted(play_of, key=lambda i: (-play_of[i], self.item_ids[i]))[:5]
        return {
            "label": label,
            "profile": {
                "n_playlist": len(items), "n_matched": len(items), "known_plays": known_plays,
                "mean_popularity": round(mean_pop, 2),
                "penalty_per_lambda": round(1 - mean_pop, 4),
                "repeat_intensity": round(1 - len(items) / float(plays.sum()), 2) if known_plays else None,
                "total_plays": int(plays.sum()) if known_plays else None,
                "n_artists": len(artists),
                "artist_entropy": round(entropy, 2),
                "artist_evenness": round(entropy / np.log(len(artists)), 2) if len(artists) > 1 else 0.0,
                "mean_energy": round(float(audio["energy"].mean()), 2),
                "mean_valence": round(float(audio["valence"].mean()), 2),
                # Usual range of the known tracks, every track counted once, on the same scale as a single track.
                "usual": {
                    "popularity": usual_range(self.popularity[items]),
                    **{c: usual_range(self.meta.loc[items, c].astype(float).to_numpy())
                       for c in ("energy", "valence", "danceability", "tempo")},
                },
                "mood_tracks": {m: int((track_moods == m).sum()) for m in MOODS[1:]},
                "play_histogram": play_histogram(plays) if known_plays else None,
                "top_tracks": [
                    {"name": self.meta.at[i, "song"], "artist": self.meta.at[i, "artist"], "count": int(play_of[i])}
                    for i in most_played
                ] if known_plays else None,
                "top_artists": [{"name": a, "count": int(c)} for a, c in artists.most_common(10)],
                "top_genres": [{"name": g, "count": int(c)} for g, c in genre_plays.most_common(10)],
            },
            "lists": by_mood["any"],
            "moods": by_mood,
            # [valence, energy] of every known track, for the contour map in the demo.
            "history": [p for p in (self.position(i) for i in items) if p is not None],
            "taste_by_lambda": taste_by_lambda,
            "sound": {"tracks": sound_tracks, "lists": sound_lists},
            "deep": {"known": known_tracks, "lists": deep},
        }


def _tex(text: str, limit: int) -> str:
    text = text if len(text) <= limit else text[: limit - 3].rstrip() + "..."
    return re.sub(r"([&%$#_{}])", r"\\\1", text).replace("~", r"\textasciitilde{}")


def topk_table(users: dict[str, dict]) -> str:
    """LaTeX body for the Top-10 mixed list of each listener profile."""
    tag = {"cf": "C", "taste": "T", "content": "A", "repeat": "R"}
    names = list(users)
    lines = [r"\begin{tabular}{r" + "lc" * len(names) + "}", r"\toprule"]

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
        lines.append((r"\zb " if rank % 2 else "") + f"{rank + 1} & " + " & ".join(cells) + r" \\")
    return "\n".join(lines + [r"\bottomrule", r"\end{tabular}"]) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", type=Path)
    parser.add_argument("music4all_dir", type=Path)
    parser.add_argument("--playlist", type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--person", help="name shown for the local playlist and history profiles")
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
    table, text = Path("report/tables/v11_topk_profiles.tex"), topk_table(users)
    if not table.exists() or table.read_text(encoding="utf-8") != text:
        table.write_text(text, encoding="utf-8")
        print("updated", table)

    local = []
    if args.playlist:
        n_rows, items = match_playlist(args.playlist, builder.meta)
        user = builder.build_user(f"{args.person}: playlist" if args.person else "Playlist listener", items, np.ones(len(items)), known_plays=False)
        user["profile"]["n_playlist"] = n_rows
        user["person"] = args.person
        local.append("window.DEMO_DATA.users.playlist = " + json.dumps(user, ensure_ascii=False) + ";\n")
        print("playlist rows", n_rows, "matched", len(items))
    if args.history:
        found = match_history(args.history, builder.meta)
        user = builder.build_user(f"{args.person}: Spotify history" if args.person else "Streaming listener", found["items"], found["plays"], known_plays=True)
        user["profile"].update(n_playlist=found["all_tracks"], all_plays=found["all_plays"])
        user["person"] = args.person
        local.append("window.DEMO_DATA.users.history = " + json.dumps(user, ensure_ascii=False) + ";\n")
        print("history tracks", found["all_tracks"], "matched", len(found["items"]), "plays", found["all_plays"], "matched", int(found["plays"].sum()))
    if local:
        (demo / "playlist_data.js").write_text("// Local only. Never commit.\n" + "".join(local), encoding="utf-8")


if __name__ == "__main__":
    main()
