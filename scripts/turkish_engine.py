"""Optional second engine for Turkish tracks, and the merge of both engines into one listener.

    python -m scripts.turkish_engine <build_dir> <music4all_dir> <turkish_dir> --playlist <tsv>

A playlist goes to two separate models: the Music4All-Onion demo model (``DemoBuilder``, unchanged) and a small ALS
on a Turkish listening dataset. Scores of two models are not comparable, so they are never mixed. Each of the four
rankings is woven from the two engines by rank, and the share of Turkish places is the share of Turkish tracks among
the recognised playlist tracks. The page then merges the four rankings as it does for every other listener.
This is a demo feature. It was not evaluated and is not part of the report's results.
"""

from __future__ import annotations

import argparse
import csv
import functools
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

from scripts import build_demo_data as demo
from scripts.build_demo_data import K, LAMBDA1, LAMBDAS, MOODS, SOUND_WEIGHTS, SOURCES, DemoBuilder
from src.evaluator import select_top_k_deterministic
from src.knowledge_base import MusicKnowledgeBase
from src.metrics import compute_item_popularity
from src.models.content import ContentHybridModel, preprocess_content_features
from src.models.repeat_discovery import mixed_hybrid_round_robin

FEATURES = ("danceability", "energy", "key", "loudness", "mode", "speechiness", "acousticness", "instrumentalness",
            "liveness", "valence", "tempo")
SOUND = ("danceability", "energy", "loudness", "speechiness", "acousticness", "instrumentalness", "valence", "tempo")
ALS = {"factors": 128, "regularization": 0.01, "alpha": 10.0}  # selected on a random validation split
GAMMA = 0.2  # content weight, selected on the same split
STYLE_PLACES = (2, 5, 8)  # places of the Turkish content ranking for tracks known only by their sound
STYLE_MIN_POPULARITY = 30  # Spotify popularity (0-100) that such a track needs when nobody in the dataset plays it


def norm(text: str) -> str:
    text = str(text).replace("İ", "i").replace("I", "i").casefold().replace("ı", "i")
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    return re.sub(r"[^\w]+", " ", text).strip()


def norm_title(text: str) -> str:
    version = r"remaster|version|versiyon|edit|mix|mono|stereo|bonus"
    text = re.sub(rf"[\(\[][^\)\]]*(feat|ft\.|with |live|canl|deluxe|{version})[^\)\]]*[\)\]]", "", str(text), flags=re.I)
    text = re.sub(rf"\s-\s.*({version}).*$", "", text, flags=re.I)
    return norm(re.sub(r"\s(feat\.?|ft\.?)\s.*$", "", text, flags=re.I))


def name_key(artist: str, title: str) -> str:
    return f"{norm(artist)}|{norm_title(title)}"


def name_keys(artists: str, title: str) -> list[str]:
    """Keys to try for a playlist row: every listed artist, and the first name of a pair such as "A & B"."""
    names = [n for part in re.split(r"[,;]", artists) for n in (part, *part.split("&"))]
    keys = [name_key(n, title) for n in names]
    return [k for k in dict.fromkeys(keys) if not k.startswith("|") and not k.endswith("|")]


@dataclass
class Track:
    """One known track of the listener, with its column in each engine (None when an engine lacks it)."""
    main: int | None
    turkish: int | None
    plays: float


class TurkishEngine:
    def __init__(self, folder: Path) -> None:
        model = np.load(folder / "model.npz")
        self.factors = model["item_factors"]
        self.n = len(self.factors)  # tracks with collaborative factors; the others are known by their sound only
        text = ["k", "artist", "name", "spotify_id", "tier"]
        self.meta = pd.read_csv(folder / "catalogue.csv", dtype={c: str for c in text}, keep_default_na=False,
                                na_values={c: [""] for c in (*FEATURES, "popularity")})
        self.keys = self.meta["k"].to_numpy(str)
        self.index = {k: i for i, k in enumerate(self.keys)}
        self.by_spotify = {s: i for i, s in enumerate(self.meta["spotify_id"]) if s}
        # A duet can be listed once under each artist. Rows with one title and the same audio values are one recording,
        # and the first of them (a row with factors, if there is one) stands for all.
        title = self.meta["k"].str.partition("|")[2]
        full = self.meta[list(FEATURES)].notna().all(axis=1)
        rows = pd.Series(np.arange(len(self.meta)))
        first = rows.groupby([title, *(self.meta[c] for c in FEATURES)]).transform("min")
        self.same = np.where(full, first, rows).astype(np.int64)
        self.turkish = self.meta["turkish"].to_numpy(bool)
        self.turkish_artists = {k.split("|")[0] for k in self.keys[self.turkish]}
        self.meta["tempo"] = self.meta["tempo"].where(self.meta["tempo"] > 0)  # 0 means not detected
        popularity = compute_item_popularity(model["listeners"])
        # The other tracks have too few listeners in the dataset for a popularity value, so it stays unknown.
        unknown = np.full(len(self.meta) - self.n, np.nan)
        self.popularity = np.concatenate([popularity, unknown])
        self.play_pct = np.concatenate([pd.Series(model["plays"]).rank(pct=True).to_numpy(), unknown])
        values = self.meta[list(FEATURES)].to_numpy(float)
        self.features, self.has_content = preprocess_content_features(
            [(values, np.isfinite(values).mean(axis=1) > 0.5)], None, np.arange(len(self.meta)) < self.n)
        sound = self.meta[list(SOUND)].astype(float).assign(tempo=np.log(self.meta["tempo"])).to_numpy()
        spread = np.nanstd(sound, axis=0)
        self.sound = np.nan_to_num((sound - np.nanmean(sound, axis=0)) / spread) / np.sqrt(len(SOUND))
        self.moods = np.array([MusicKnowledgeBase.derive_mood(e, v) or "" for e, v in
                               zip(self.meta["energy"].astype(float), self.meta["valence"].astype(float))])
        heard = (self.meta["tier"] == "rare").to_numpy()
        liked = self.meta["popularity"].fillna(0).to_numpy(float) >= STYLE_MIN_POPULARITY
        self.style = self.turkish & self.has_content & (heard | liked)
        self.style[: self.n] = False

    def position(self, i: int) -> list[float] | None:
        valence, energy = float(self.meta.at[i, "valence"]), float(self.meta.at[i, "energy"])
        return None if np.isnan(valence) or np.isnan(energy) else [round(valence, 3), round(energy, 3)]

    def listener(self, items: np.ndarray, plays: np.ndarray, depth: int) -> dict | None:
        """The four rankings of Turkish tracks for one listener, as catalogue columns. None without a usable history."""
        fitted = items < self.n
        if not fitted.any() and not self.has_content[items].any():
            return None
        core, core_plays = items[fitted], plays[fitted]
        history = sp.csr_matrix((core_plays.astype(np.float32), (np.zeros(len(core), int), core)), (1, self.n))
        seen = np.zeros(self.n, bool)
        seen[core] = True
        known = np.isin(self.same, self.same[items])  # also under the name of the other artist
        new = self.turkish[: self.n] & ~seen & ~known[: self.n]
        ids = self.keys
        out = {"core": core, "weights": None, "mean_pop": None, "cf_rank": {}, "near": None}
        cf = np.zeros(self.n, np.float32)
        if len(core):
            # Binary weighting: every known track counts once, as in the setting that was selected.
            weights = demo.history_weights(self.factors, core, np.full(len(core), 1.0 + ALS["alpha"]), ALS["regularization"])
            cf = (self.factors @ weights.sum(axis=1)).astype(np.float32)
            out["weights"], out["mean_pop"] = weights, float(np.average(self.play_pct[core], weights=core_plays))
            order = select_top_k_deterministic(cf, new, ids[: self.n], int(new.sum()))
            out["cf_rank"] = {int(i): r for r, i in enumerate(order, 1)}
        mean_pop = 1.0 if out["mean_pop"] is None else out["mean_pop"]
        taste = {w: demo.taste_scores(cf, history, self.popularity[: self.n], mean_pop, w) for w in LAMBDAS}
        content = ContentHybridModel(
            lambda users: cf[None, :], history, self.features[: self.n], self.has_content[: self.n], GAMMA
        ).score_batch(np.array([0]))[0] if len(core) else cf

        # Tracks without factors are ranked by the same content profile alone: the log-weighted mean of known tracks.
        described = items[self.has_content[items]]
        weight = np.log1p(plays[self.has_content[items]])
        style = np.full(len(self.keys), -np.inf)
        if len(described):
            profile = np.asarray(self.features[described].multiply(weight[:, None]).sum(axis=0)).ravel()
            style = self.features @ profile
            distance, near = demo.sound_neighbours(self.sound, described, min(demo.SOUND_NEIGHBOURS, len(described)))
            out["near"] = near
        unheard = self.style & ~known & (self.same == np.arange(len(self.same)))
        unheard[items] = False

        def top(scores: np.ndarray, eligible: np.ndarray, k: int = depth) -> list[int]:
            return [int(i) for i in select_top_k_deterministic(scores, eligible, ids[: len(scores)], k)] if len(core) or len(scores) > self.n else []

        def with_style(ranking: list[int], extra: list[int]) -> list[int]:
            ranking, extra, merged = list(ranking), list(extra), []
            while ranking or extra:
                turn = len(merged) % 10 + 1 in STYLE_PLACES
                merged.append((extra if extra and (turn or not ranking) else ranking).pop(0))
            return merged[:depth]

        out["moods"], out["taste"], out["sound"] = {}, {}, {}
        for mood in MOODS:
            every = np.ones(len(self.keys), bool) if mood == "any" else self.moods == mood
            area = every[: self.n]
            extra = top(style, unheard & every, max(3, depth // 3))
            out["moods"][mood] = {
                "cf": top(cf, new & area), "taste": top(taste[LAMBDA1], new & area),
                "content": with_style(top(content, new & area), extra),
                "repeat": top(cf, seen & self.turkish[: self.n] & area),
            }
            for w in LAMBDAS:
                out["taste"].setdefault(w, {})[mood] = top(taste[w], new & area)
            for w in SOUND_WEIGHTS:
                able = new & area & self.has_content[: self.n]
                pick = (lambda s: demo.sound_match(s, distance[: self.n], able, ids[: self.n], w)) if len(core) and len(described) else (lambda s: [])
                out["sound"].setdefault(w, {})[mood] = {
                    "cf": pick(cf), "content": pick(content), "taste": {v: pick(taste[v]) for v in LAMBDAS}}
        return out

    def describe(self, i: int, source: str, run: dict, plays: dict[int, float], known_plays: bool) -> dict:
        row = self.meta.iloc[i]
        value = lambda c, digits=2: None if pd.isna(row[c]) else round(float(row[c]), digits)
        name = lambda j: f"{self.meta.at[j, 'name']} ({self.meta.at[j, 'artist']})"
        extra: dict = {"engine": "tr", "popularity": None if i >= self.n else round(float(self.popularity[i]), 3)}
        if source == "repeat":
            extra["plays"] = int(plays[i]) if known_plays else None
            reason = (f"You already play this track ({int(plays[i])} plays)." if known_plays
                      else "Already in the playlist (play count unknown).")
        elif i >= self.n:
            near = [int(j) for j in run["near"][i]]
            extra.update(style=True, because=[name(j) for j in near], because_at=[self.position(j) for j in near])
            reason = f"Chosen by its sound only. It sounds closest to: {', '.join(extra['because'])}."
        else:
            parts = self.factors[i].astype(np.float64) @ run["weights"]
            top = run["core"][np.argsort(-parts, kind="stable")[:3]]
            extra.update(because=[name(j) for j in top], because_at=[self.position(j) for j in top], cf_rank=run["cf_rank"][i])
            reason = f"These tracks in the history add most to its score: {', '.join(extra['because'])}."
        return {
            **extra, "title": row["name"], "artist": row["artist"], "genres": [], "spotify_id": row["spotify_id"],
            "reason": reason, "energy": value("energy"), "valence": value("valence"),
            "danceability": value("danceability"), "tempo": None if pd.isna(row["tempo"]) else round(float(row["tempo"])),
            "mood": self.moods[i] or None,
        }


def weave(main: list, turkish: list, share: float, same, limit: int) -> list:
    """Interleave two rankings by rank, so that about ``share`` of every prefix is Turkish. Repeated tracks are dropped."""
    queues, out, seen, placed = (list(main), list(turkish)), [], set(), 0
    while len(out) < limit and (queues[0] or queues[1]):
        want = int(np.floor((len(out) + 1) * share + 0.5 * (0 < share < 1))) > placed
        queue = queues[1] if (want and queues[1]) or not queues[0] or (share == 1 and queues[1]) else queues[0]
        if queue is queues[1] and not share:
            break  # no Turkish track in the playlist, so the second engine stays silent
        item = queue.pop(0)
        if same(item) in seen:
            continue
        seen.add(same(item))
        placed += queue is queues[1]
        out.append(item)
    return out


class MixedBuilder:
    """One listener from two engines, in the format that ``DemoBuilder.build_user`` gives to the page."""

    def __init__(self, main: DemoBuilder, turkish: TurkishEngine) -> None:
        self.main, self.turkish = main, turkish
        meta = main.meta
        self.main_keys = [name_key(a.split(",")[0], s) for a, s in zip(meta["artist"], meta["song"])]
        self.main_index: dict[str, int] = {}
        for i, k in enumerate(self.main_keys):
            if not k.startswith("|") and not k.endswith("|"):
                self.main_index.setdefault(k, i)

    # ---- Which tracks of the playlist each engine knows
    def locate(self, spotify_id: str, title: str, artists: str, main: int | None) -> tuple[int | None, int | None]:
        keys = name_keys(artists, title)
        turkish = self.turkish.by_spotify.get(spotify_id) if spotify_id else None
        if turkish is None:
            turkish = next((self.turkish.index[k] for k in keys if k in self.turkish.index), None)
        if main is None:
            main = next((self.main_index[k] for k in keys if k in self.main_index), None)
        return self.pair(main, turkish)

    def pair(self, main: int | None, turkish: int | None) -> tuple[int | None, int | None]:
        """Fill in the other engine's column. A track of the main catalogue always gets the same partner, however it
        was found, so that the lab (which sends only the track id back) and the static demo agree."""
        if main is None and turkish is not None:
            main = self.main_index.get(str(self.turkish.keys[turkish]))
        if main is not None:
            turkish = self.partner(main)
        return main, None if turkish is None else int(self.turkish.same[turkish])

    def partner(self, main: int) -> int | None:
        by_name = self.turkish.index.get(self.main_keys[main])
        return self.turkish.by_spotify.get(self.main.meta.at[main, "spotify_id"]) if by_name is None else by_name

    def is_turkish(self, track: Track) -> bool:
        if track.turkish is not None:
            return bool(self.turkish.turkish[track.turkish])
        return self.main_keys[track.main].split("|")[0] in self.turkish.turkish_artists

    @staticmethod
    def unite(tracks: list[Track]) -> list[Track]:
        """Rows that point to the same track are added together."""
        out: list[Track] = []
        by_main: dict[int, Track] = {}
        by_turkish: dict[int, Track] = {}
        for t in tracks:
            old = by_main.get(t.main) if t.main is not None else None
            old = old or (by_turkish.get(t.turkish) if t.turkish is not None else None)
            if old is None:
                old = Track(t.main, t.turkish, 0.0)
                out.append(old)
            old.plays += t.plays
            old.main = t.main if old.main is None else old.main
            old.turkish = t.turkish if old.turkish is None else old.turkish
            if old.main is not None:
                by_main[old.main] = old
            if old.turkish is not None:
                by_turkish[old.turkish] = old
        return out

    # ---- The listener
    def build_user(self, label: str, tracks: list[Track], *, known_plays: bool, depth: int = K) -> dict:
        tracks = self.unite(tracks)
        turkish_known = [t for t in tracks if self.is_turkish(t)]
        share = len(turkish_known) / len(tracks)

        def columns(name: str) -> tuple[np.ndarray, np.ndarray]:
            pairs = sorted((getattr(t, name), t.plays) for t in tracks if getattr(t, name) is not None)
            return np.array([i for i, _ in pairs], dtype=np.int64), np.array([p for _, p in pairs], dtype=np.float64)

        items, plays = columns("main")
        user = self._main_user(label, items, plays, known_plays, depth) if len(items) else None
        second, second_plays = columns("turkish")
        run = self.turkish.listener(second, second_plays, depth) if share and len(second) else None
        play_of = dict(zip(second.tolist(), second_plays.tolist()))
        if user is None and run is None:
            raise ValueError("None of these tracks is known to the demo models.")

        def same(track: dict) -> str:
            return track["_key"]

        known_keys = {self.main_keys[t.main] for t in tracks if t.main is not None}
        known_keys |= {str(self.turkish.keys[t.turkish]) for t in tracks if t.turkish is not None}

        def main_tracks(rows: list[dict], source: str) -> list[dict]:
            rows = [{**t, "engine": "m4a", "_key": name_key(t["artist"].split(",")[0], t["title"])} for t in rows]
            return [t for t in rows if source == "repeat" or t["_key"] not in known_keys]

        @functools.lru_cache(maxsize=None)
        def turkish_track(i: int, source: str) -> dict:
            t = self.turkish.describe(i, source, run, play_of, known_plays)
            key = str(self.turkish.keys[i])
            if key in self.main_index:  # one address per track, so that the page can see a duplicate
                t["spotify_id"] = self.main.meta.at[self.main_index[key], "spotify_id"] or t["spotify_id"]
            return {**t, "_key": key}

        def blend(rows: list[dict], columns_: list[int], source: str) -> list[dict]:
            mixed = weave(main_tracks(rows, source), [turkish_track(i, source) for i in columns_], share, same, depth)
            return [{**{k: v for k, v in t.items() if k != "_key"}, "source": source} for t in mixed]

        none = {s: [] for s in SOURCES}
        moods = {}
        for mood in MOODS:
            a = user["moods"][mood] if user else none
            b = run["moods"][mood] if run else none
            moods[mood] = {s: blend(a[s], b[s], s) for s in SOURCES}
            moods[mood]["mixed"] = self._merge(moods[mood])
        taste = {str(w): {m: blend(user["taste_by_lambda"][str(w)][m] if user else [], run["taste"][w][m] if run else [], "taste")
                          for m in MOODS} for w in LAMBDAS if w != LAMBDA1}
        # What each engine used, for the texts that explain one track.
        engines = {
            "share": round(share, 4), "n_known": len(tracks), "n_turkish": len(turkish_known),
            "m4a": {"n_known": len(items), **{k: user["profile"][k] for k in ("mean_popularity", "penalty_per_lambda")}} if user else None,
            "tr": {"n_known": len(second), "n_catalogue": int(self.turkish.turkish.sum()),
                   "mean_popularity": None if run["mean_pop"] is None else round(run["mean_pop"], 2),
                   "penalty_per_lambda": None if run["mean_pop"] is None else round(1 - run["mean_pop"], 4)} if run else None,
        }
        profile = self._profile(tracks, user, known_plays)
        steps = [e["penalty_per_lambda"] for e in (engines["m4a"], engines["tr"]) if e and e["penalty_per_lambda"] is not None]
        if steps:  # the page says "at most", so this is the engine with the larger taste step
            profile["penalty_per_lambda"] = max(steps)
        return {
            "label": label,
            "profile": profile,
            "lists": moods["any"], "moods": moods, "taste_by_lambda": taste,
            "history": [p for p in (self._position(t) for t in tracks) if p is not None],
            "sound": self._sound(user, run, share, known_keys, turkish_track, depth),
            "engines": engines,
        }

    def _main_user(self, label: str, items: np.ndarray, plays: np.ndarray, known_plays: bool, depth: int) -> dict:
        ten = demo.recommend
        demo.recommend = functools.partial(ten, k=max(depth, 2 * K))  # spare tracks for the duplicates that are dropped
        try:
            return self.main.build_user(label, items, plays, known_plays=known_plays)
        finally:
            demo.recommend = ten

    @staticmethod
    def _merge(lists: dict[str, list[dict]]) -> list[dict]:
        address = lambda t: t["spotify_id"] or t["title"] + "|" + t["artist"]
        number: dict[str, int] = {}
        ids = {s: [number.setdefault(address(t), len(number)) for t in lists[s][:K]] for s in SOURCES}
        ids["mixed"] = mixed_hybrid_round_robin(*(ids[s] for s in SOURCES), K)
        return [{**lists[s][ids[s].index(i)], "in_lists": [c for c in SOURCES if i in ids[c]]}
                for i, s in zip(ids["mixed"], demo.slot_sources(ids))]

    def _sound(self, user, run, share, known_keys, turkish_track, depth) -> dict:
        tracks: list[dict] = []
        slot: dict[str, int] = {}

        def main_pair(pair):
            t = user["sound"]["tracks"][pair[0]]
            return name_key(t["artist"].split(",")[0], t["title"]), {**t, "engine": "m4a"}, pair[1]

        def turkish_pair(pair):
            i, before = pair
            t = {k: v for k, v in turkish_track(i, "content").items() if k not in ("_key", "reason")}
            t["sound_like"] = [
                {"title": self.turkish.meta.at[j, "name"], "artist": self.turkish.meta.at[j, "artist"],
                 "tempo": None if pd.isna(self.turkish.meta.at[j, "tempo"]) else round(float(self.turkish.meta.at[j, "tempo"])),
                 "at": self.turkish.position(int(j))} for j in run["near"][i]]
            return str(self.turkish.keys[i]), t, before

        def store(a, b):
            a = [p for p in map(main_pair, a) if p[0] not in known_keys]
            out = []
            for key, t, before in weave(a, list(map(turkish_pair, b)), share, lambda p: p[0], K):
                if key not in slot:
                    slot[key] = len(tracks)
                    tracks.append(t)
                out.append([slot[key], before])
            return out

        lists: dict = {}
        for w in SOUND_WEIGHTS:
            for mood in MOODS:
                a = user["sound"]["lists"][str(w)][mood] if user else {"cf": [], "content": [], "taste": {str(v): [] for v in LAMBDAS}}
                b = run["sound"][w][mood] if run else {"cf": [], "content": [], "taste": {v: [] for v in LAMBDAS}}
                lists.setdefault(str(w), {})[mood] = {
                    "cf": store(a["cf"], b["cf"]), "content": store(a["content"], b["content"]),
                    "taste": {str(v): store(a["taste"][str(v)], b["taste"][v]) for v in LAMBDAS}}
        return {"tracks": tracks, "lists": lists}

    # ---- The profile of all recognised tracks
    def _cell(self, t: Track, column: str):
        if t.main is not None:
            return self.main.meta.at[t.main, column]
        return self.turkish.meta.at[t.turkish, "name" if column == "song" else column]

    def _position(self, t: Track) -> list[float] | None:
        at = self.main.position(t.main) if t.main is not None else None
        return at or (self.turkish.position(t.turkish) if t.turkish is not None else None)

    def _profile(self, tracks: list[Track], user: dict | None, known_plays: bool) -> dict:
        plays = np.array([t.plays for t in tracks])
        artists, shown, genres, moods = Counter(), {}, Counter(), Counter()
        for t in tracks:
            name = str(self._cell(t, "artist"))
            artists[norm(name)] += t.plays if known_plays else 1
            shown.setdefault(norm(name), name)
            if t.main is not None:
                genres.update(self.main.genres[t.main])
            at = self._position(t)
            if at:
                moods[MusicKnowledgeBase.derive_mood(at[1], at[0])] += 1
        numbers = np.array(list(artists.values()), dtype=float)
        entropy = demo.shannon_entropy(numbers)
        column = lambda c: np.array([float(self._cell(t, c)) for t in tracks])
        # Popularity is measured inside the catalogue that knows the track; the Turkish-only tracks use their own.
        popularity = np.array([self.main.popularity[t.main] if t.main is not None else self.turkish.popularity[t.turkish] for t in tracks])
        percentile = np.array([self.main.play_pct[t.main] if t.main is not None
                               else self.turkish.play_pct[t.turkish] for t in tracks])
        rated = np.isfinite(percentile)
        mean_pop = float(np.average(percentile[rated], weights=plays[rated])) if rated.any() else 0.0
        energy, valence = column("energy"), column("valence")
        order = sorted(range(len(tracks)), key=lambda i: (-plays[i], str(self._cell(tracks[i], "song"))))[:5]
        return {
            "n_playlist": len(tracks), "n_matched": len(tracks), "known_plays": known_plays,
            "mean_popularity": round(mean_pop, 2), "penalty_per_lambda": round(1 - mean_pop, 4),
            "repeat_intensity": round(1 - len(tracks) / float(plays.sum()), 2) if known_plays else None,
            "total_plays": int(plays.sum()) if known_plays else None,
            "n_artists": len(artists), "artist_entropy": round(entropy, 2),
            "artist_evenness": round(entropy / np.log(len(artists)), 2) if len(artists) > 1 else 0.0,
            "mean_energy": round(float(np.nanmean(energy)), 2), "mean_valence": round(float(np.nanmean(valence)), 2),
            "usual": {"popularity": demo.usual_range(popularity), "energy": demo.usual_range(energy),
                      "valence": demo.usual_range(valence), "danceability": demo.usual_range(column("danceability")),
                      "tempo": demo.usual_range(column("tempo"))},
            "mood_tracks": {m: moods[m] for m in MOODS[1:]},
            "play_histogram": demo.play_histogram(plays) if known_plays else None,
            "top_tracks": [{"name": self._cell(tracks[i], "song"), "artist": self._cell(tracks[i], "artist"),
                            "count": int(plays[i])} for i in order] if known_plays else None,
            "top_artists": [{"name": shown[a], "count": int(c)} for a, c in artists.most_common(10)],
            "top_genres": [{"name": g, "count": int(c)} for g, c in genres.most_common(10)],
        }


def read_playlist(path: Path, builder: MixedBuilder) -> tuple[int, list[Track], bool]:
    """Rows of a playlist TSV (spotify_id, title, artists, play_count) as known tracks of either engine."""
    rows = [r for r in csv.reader(path.open(encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE) if r]
    by_spotify = {s: i for i, s in enumerate(builder.main.meta["spotify_id"]) if s}
    tracks, counted = [], True
    for spotify_id, title, artists, *rest in rows:
        main, turkish = builder.locate(spotify_id, title, artists, by_spotify.get(spotify_id) if spotify_id else None)
        if main is None and turkish is None:
            continue
        plays = demo._play_count(rest)
        counted = counted and plays is not None
        tracks.append(Track(main, turkish, plays or 1.0))
    if not counted:
        tracks = [Track(t.main, t.turkish, 1.0) for t in tracks]
    return len(rows), tracks, counted and bool(tracks)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("build_dir", "music4all_dir", "turkish_dir"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--playlist", type=Path, required=True)
    args = parser.parse_args()
    builder = MixedBuilder(DemoBuilder(args.build_dir, args.music4all_dir), TurkishEngine(args.turkish_dir))
    n_rows, tracks, known_plays = read_playlist(args.playlist, builder)
    if not tracks:
        raise SystemExit("error: no track of the playlist is known to the demo models")
    user = builder.build_user("Playlist with Turkish tracks", tracks, known_plays=known_plays)
    user["profile"]["n_playlist"] = n_rows
    from scripts.lab_server import clean

    Path("demo/mixed_data.js").write_text(
        "// Local only. Never commit. Built by scripts/turkish_engine.py: two engines, not evaluated.\n"
        "if ((window.DemoFxConfig || {}).turkish) window.DEMO_DATA.users.playlist_mix = "
        + json.dumps(clean(user), ensure_ascii=False, allow_nan=False) + ";\n", encoding="utf-8")
    e = user["engines"]
    print(f"playlist rows {n_rows}, recognised {e['n_known']}, Turkish {e['n_turkish']} ({e['share']:.0%})")


if __name__ == "__main__":
    main()
