"""Builds the final presentation as one offline HTML file.

The numbers come from the same reader as the eight samples (sunum_ornekleri/build.py): docs/reports/*.json through
demo/results_data.js, and the public profiles of demo/demo_data.js. demo/playlist_data.js is never read.

Run from the repository root:  python sunum_final_v3/build.py [--demo URL] [--out FILE]
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from sunum_ornekleri.build import data  # noqa: E402

CSS = ("base.css", "style.css")
JS = ("engine.js", "content.js", "kit.js", "board.js", "scenes.js")


def build(demo: str, out: Path) -> Path:
    read = lambda name: (HERE / "src" / name).read_text(encoding="utf-8")
    payload = data()
    payload["plays"] = json.loads(read("plays.json"))["plays"]
    assert sum(payload["plays"]) == payload["listeners"]["repeat_heavy"]["plays"]
    # The names in the ring belong to the right songs: the five most played ones agree with the demo.
    payload["songs"] = json.loads(read("plays.json"))["songs"]
    for t in payload["tests"]:  # 0.12894971 is 0.1289, not 0.1290: take ItemKNN before it was rounded to six digits
        if t["a"] == "item_knn":
            old = payload["sets"][t["set"]]["rq1"]["item_knn"]
            assert abs(old["ndcg"] - t["raw"]["mean_a"]) < 1e-6
            old["ndcg"] = round(t["raw"]["mean_a"], 8)
    # Scene 12: where two repeats land when plain CF orders all ten songs (scripts/build_repeat_places.py).
    payload["places"] = json.loads(read("places.json"))
    assert abs(sum(payload["places"]["share"]) - 2) < 0.01 and min(payload["places"]["share"][:2]) > 0.5
    # Scene 10: popularity goes down with taste and with content, and no accuracy changes by more than 0.0005.
    for s in payload["sets"].values():
        pairs = [(s["taste_pop"]["base"], s["taste_pop"]["taste"]), *((s["base"], c) for c in s["components"].values())]
        assert all(b["pop"] < a["pop"] and abs(b["ndcg"] - a["ndcg"]) < 0.0005 for a, b in pairs)
    payload["niche"] = json.loads(read("plays.json"))["niche"]
    # Scene 10: the taste list of the same listener at the five strengths of the demo. 0.2 is the setting of the report.
    raw = (HERE.parent / "demo/demo_data.js").read_text(encoding="utf-8")
    user = json.loads(raw[raw.index("{"): raw.rindex("}") + 1])
    user = user.get("users", user)["niche"]
    lists = {**{k: v["any"] for k, v in user["taste_by_lambda"].items()}, "0.2": user["moods"]["any"]["taste"]}
    lists = {k: lists[k] for k in sorted(lists, key=float)}
    songs = lists["0.0"]
    assert [t["title"] for t in songs] == [t["title"] for t in user["moods"]["any"]["cf"]]  # strength 0 is the collaborative list
    order = {k: [[t["title"] for t in v].index(s["title"]) for s in songs] for k, v in lists.items()}  # the same ten songs at every strength
    payload["strength"] = {"steps": list(lists), "songs": [[s["title"], s["popularity"]] for s in songs], "order": order}
    who, names = payload["listeners"]["niche"], [s[0] for s in payload["niche"]["songs"]]
    assert sum(payload["niche"]["plays"]) == who["plays"] and len(names) == who["tracks"]
    for t in who["lists"]["repeat"]:  # a known song lies where the demo puts it
        assert max(abs(a - b) for a, b in zip(who["history"][names.index(t["title"])], t["at"])) < 0.006, t
    named = sorted(zip(payload["plays"], payload["songs"]), key=lambda x: -x[0])
    for t in payload["listeners"]["repeat_heavy"]["top"]:
        assert (t["count"], [t["name"], t["artist"]]) in named[:8], t
    # The spoken claims of the results scene must hold in the data.
    for s in payload["sets"].values():
        m = s["mixed"]
        assert abs(m["mixed_no_repeat"]["ndcg"] - m["base_cf"]["ndcg"]) < 0.0005 and all(t["significant"] for t in m["tests"])
        assert m["base_cf"]["ndcg"] < m["mixed_hybrid"]["ndcg"] < m["repeat_delta_matched"]["ndcg"]
    # 95% intervals of the paired differences, straight from the result files.
    for key, folder in {"m4a": "music4all_onion", "lfm": "lfm_beyms", "yambda": "yambda"}.items():
        rows = json.loads((HERE.parent / "docs/reports/v11_summaries" / folder / "mixed_hybrid.json").read_text(encoding="utf-8"))["significance"]["comparisons"]
        pick = {(r["model_a"], r["model_b"]): r for r in rows if r["metric"] == "ndcg@10"}
        for name, other in {"ci_repeat": "mixed_no_repeat", "ci_matched": "repeat_delta_matched"}.items():
            r = pick["mixed_hybrid", other]
            assert r["ci_excludes_zero"] and r["significant_family"]
            payload["sets"][key]["mixed"][name] = [round(r[q], 8) for q in ("mean_diff", "ci_low", "ci_high")]
    shot = base64.b64encode((HERE / "src/demo.jpg").read_bytes()).decode()
    css, js = "\n".join(map(read, CSS)), "\n".join(map(read, JS))
    assert "</script" not in js.lower() and not re.search(r"https?://(?!www\.w3\.org)", js + css), "outside link"
    out.write_text(f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Beyond Listening Counts</title>
<style>
{css}
</style>
</head>
<body data-tone="graphite">
<div id="stage"></div>
<script>
const DEMO_URL = {json.dumps(demo)}, DEMO_SHOT = "data:image/jpeg;base64,{shot}", DATA = {json.dumps(payload, ensure_ascii=False, separators=(",", ":"))};
{js}
</script>
</body>
</html>
""", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--demo", default="../demo/index.html", help="address of the demo, relative to the output file")
    p.add_argument("--out", type=Path, default=HERE / "index.html")
    a = p.parse_args()
    f = build(a.demo, a.out)
    print(f.name, f"{f.stat().st_size / 1024:.0f} KB")
