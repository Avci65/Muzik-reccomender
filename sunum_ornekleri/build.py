"""Builds the sample presentations as single offline HTML files.

Every number comes from docs/reports/*.json (through demo/results_data.js) and every
example track from the public Music4All-Onion profiles in demo/demo_data.js.
The professor's playlist (demo/playlist_data.js) is never read here.

Run from the repository root:  python sunum_ornekleri/build.py [deck ...]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SRC = HERE / "src"
DECKS = {
    "1_kokpit": "Cockpit",
    "2_miks_masasi": "Mixing desk",
    "3_metro": "Metro",
    "4_on_yer": "Ten places",
    "5_noktalar": "Every dot is a play",
    "6_partisyon": "Score for four voices",
    "7_plak": "Side A, Side B",
    "8_ada": "The island",
}
SETS = {"m4a": "music4all_onion", "lfm": "lfm_beyms", "yambda": "yambda"}


def js_object(path: Path, marker: str = "{") -> dict:
    text = path.read_text(encoding="utf-8")
    start = text.index("{", text.index(marker))
    return json.JSONDecoder().raw_decode(text[start:])[0]


def short(metrics: dict) -> dict:
    names = {"ndcg@10": "ndcg", "recall@10": "recall", "avg_norm_pop@10": "pop", "discovery_proportion@10": "disc"}
    return {v: round(metrics[k]["mean"], 6) for k, v in names.items() if k in metrics}


def dataset(name: str, res: dict) -> dict:
    verify = json.loads((ROOT / f"docs/reports/verify_{name}.json").read_text(encoding="utf-8"))["partitions"]
    fit, test = verify["trainval"], verify["test_final"]
    tuned = {k: verify[k]["total_events"] for k in ("train", "val", "test")}
    mixed = res["mixed"]
    out = {
        "name": res["label"], "listeners": fit["users"], "tracks": fit["items"], "plays": fit["total_events"],
        "test_plays": test["total_events"], "replay_share": round(fit["repeat_events"] / fit["total_events"], 4),
        "split": {k: round(v / sum(tuned.values()), 4) for k, v in tuned.items()},
        "eval_listeners": res["n_users"], "seeds": len(res["seeds"]),
        "rq1": {k: short(v) for k, v in res["rq1"].items()},
        "base": short(res["base"]) if "base" in res else None,
        "components": {k: short(v) for k, v in res["components"].items()},
        "taste_pop": {"base": short(res["popularity_taste"]["base"]), "taste": short(res["popularity_taste"]["taste"])},
        "delta": [{"d": float(k), **short(v)} for k, v in sorted(res["rq4"]["delta"].items(), key=lambda x: float(x[0]))],
        "favourites": short(res["rq4"]["personal_frequency"]),
        "mixed": {"listeners": mixed["n_users"], "order": mixed["merge_order"], "repeat_places": mixed["repeat_slots_at_10"],
                  **{k: short(v) for k, v in mixed["variants"].items()},
                  "tests": [{"a": t["a"], "b": t["b"], "diff": round(t["mean_diff"], 5), "significant": t["significant"]} for t in mixed["tests"]]},
        "gamma": res["params"].get("content_gamma"),
    }
    m = out["mixed"]
    m["gain"] = round(m["mixed_hybrid"]["ndcg"] / m["base_cf"]["ndcg"] - 1, 4)
    return out


def significance() -> list:
    """Three paired tests per dataset for the question board (docs/reports/v10_summaries)."""
    rows, want = [], {("als_log", "als_raw"), ("als_log", "als_binary"), ("item_knn", "als_log")}
    for key, name in SETS.items():
        data = json.loads((ROOT / f"docs/reports/v10_summaries/{name}/significance_discovery.json").read_text(encoding="utf-8"))
        tests = data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))
        for t in tests:
            a, b = t.get("model_a", t.get("a")), t.get("model_b", t.get("b"))
            if (a, b) in want and t["metric"] == "ndcg@10":
                rows.append({"set": key, "a": a, "b": b, "diff": t["mean_diff"], "p": t["p_holm_family"], "raw": {k: v for k, v in t.items() if not isinstance(v, (list, dict))}})
    return rows


def ablation() -> list:
    """Full hybrid against plain ALS (paired mean difference) for the question board."""
    rows = []
    for key, name in SETS.items():
        data = json.loads((ROOT / f"docs/reports/v10_summaries/{name}/significance_discovery.json").read_text(encoding="utf-8"))
        tests = data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))
        d = {t["metric"]: t["mean_diff"] for t in tests if (t["model_a"], t["model_b"]) == ("full_hybrid", "ablation_base_cf_only")}
        rows.append({"set": key, "ndcg": round(d["ndcg@10"], 5), "pop": round(d["avg_norm_pop@10"], 5)})
    return rows


def merge(lists: dict, familiar: int, k: int = 10) -> list:
    """Same rule as merge() in demo/recommend.html."""
    slots = {int(j * k / (familiar + .5) + .5) for j in range(1, familiar + 1)}
    at, seen, out, turn = dict.fromkeys(lists, 0), set(), [], 0
    def take(source):
        skipped = []
        while at[source] < len(lists[source]):
            t = lists[source][at[source]]; at[source] += 1
            if (t["title"], t["artist"]) in seen:
                skipped.append(t["title"]); continue
            seen.add((t["title"], t["artist"])); out.append({**t, "source": source, "skipped": skipped})
            return True
        return False
    order = ["cf", "taste", "content"]
    def new():
        nonlocal turn
        for _ in range(3):
            s = order[turn % 3]; turn += 1
            if take(s): return True
        return False
    for pos in range(1, k + 1):
        if not (take("repeat") or new() if pos in slots else new() or take("repeat")):
            break
    return out


def listener(user: dict) -> dict:
    p, moods = user["profile"], user["moods"]["any"]
    pick = lambda items: [{"title": t["title"], "artist": t["artist"], "at": [t["valence"], t["energy"]]} for t in items[:10]]
    lists = {s: pick(moods[s]) for s in ("cf", "taste", "content", "repeat")}
    mixed = merge(lists, 2)
    assert [t["title"] for t in mixed] == [t["title"] for t in moods["mixed"]], "merge differs from the demo"
    return {
        "label": user["label"], "tracks": p["n_playlist"], "plays": p["total_plays"], "artists": p["n_artists"],
        "popularity": p["mean_popularity"], "top": p["top_tracks"], "histogram": p["play_histogram"], "genres": p["top_genres"][:8],
        "lists": lists, "mixed": mixed, "merged": {str(n): merge(lists, n) for n in range(0, 11)},
        "taste_by_lambda": {k: pick(v["any"]) for k, v in user["taste_by_lambda"].items()},
        "history": user["history"],
    }


def data() -> dict:
    results = js_object(ROOT / "demo/results_data.js")["datasets"]
    demo = js_object(ROOT / "demo/demo_data.js", "DEMO_DATA =")["users"]
    d = {"sets": {k: dataset(v, results[v]) for k, v in SETS.items()}, "order": list(SETS), "tests": significance(), "ablation": ablation(),
         "listeners": {k: listener(v) for k, v in demo.items()}}
    # Table I of the report (report/v11_IEEE_REPORT.tex): counts, taste, content, repeat.
    d["studies"] = [
        {"who": "Hu et al.", "year": 2008, "data": "TV logs", "has": [1, 0, 0, 0]},
        {"who": "Sánchez-Moreno et al.", "year": 2016, "data": "Last.fm", "has": [1, 0, 0, 0]},
        {"who": "Schedl & Hauger", "year": 2015, "data": "Last.fm", "has": [0, 1, 0, 0]},
        {"who": "Kowald et al.", "year": 2021, "data": "LFM-BeyMS", "has": [0, 1, 1, 0]},
        {"who": "Moscati et al.", "year": 2022, "data": "Music4All-Onion", "has": [0, 0, 1, 0]},
        {"who": "Tamm et al.", "year": 2026, "data": "Yambda, Music4All", "has": [0, 0, 1, 0]},
        {"who": "Tran et al.", "year": 2024, "data": "Last.fm, Deezer", "has": [0, 0, 0, 1]},
    ]
    return d


def build(deck: str, payload: str) -> Path:
    read = lambda name: (SRC / name).read_text(encoding="utf-8")
    css = read("deck.css") + "\n" + read(f"{deck}.css")
    js = "\n".join(read(n) for n in ("deck.js", "content.js", "kit.js", "board.js", f"{deck}.js"))
    assert "</script" not in js.lower() and not re.search(r"https?://(?!www\.w3\.org)", js + css), f"{deck}: outside link"
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Beyond Listening Counts: {DECKS[deck]}</title>
<style>
{css}
</style>
</head>
<body>
<div id="stage"></div>
<script>
const DATA = {payload};
{js}
</script>
</body>
</html>
"""
    out = HERE / f"{deck}.html"
    out.write_text(html, encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    payload = json.dumps(data(), ensure_ascii=False, separators=(",", ":"))
    for deck in sys.argv[1:] or [d for d in DECKS if (SRC / f"{d}.js").exists()]:
        path = build(deck, payload)
        print(path.name, f"{path.stat().st_size / 1024:.0f} KB")
