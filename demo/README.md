# Demo

Three offline screens that illustrate the method. The lists are examples, not evaluation results.

## Open it

1. Open the `demo` folder.
2. Double-click `index.html`.
3. Move between the screens with the menu: **Profile**, **Recommendations**, **Evidence**.

No installation, server or internet connection is needed. Keep all files of the folder together. Spotify links on tracks need an internet connection.

## The screens

| Screen | File | What it shows |
|---|---|---|
| Profile | `index.html` | The listening history of the selected listener: a map of valence and energy, mainstreaminess, artist diversity, repeat share, top artists, tracks and genres |
| Recommendations | `recommend.html` | The Top-10 mixed list (collaborative, taste, content, repeat), with the reason for each track |
| Evidence | `results.html` | Measured results for RQ1 to RQ4 and the mixed hybrid, with limits |

There are three built-in listeners: mainstream, niche and repeat-heavy.

## Controls on the Recommendations screen

| Control | Effect |
|---|---|
| Mood area on the map | Limits the list to one mood. **Show all moods** removes the limit. |
| Familiar tracks | Number of places for tracks the listener already knows |
| Taste strength | How strongly popular tracks are penalised for this listener |
| Sound match | Experimental and not evaluated; off by default |
| Reset | Returns to the default settings |
| 2D map / 3D | 3D needs WebGL2. Without it the 2D map is used. |

With 2 familiar tracks, taste strength 0.2, Sound match off and no mood limit, the list is the mixed hybrid described in the report. Lists made with other settings were not evaluated.

## Before a presentation

- Try the screens once on the computer and projector that will be used.
- If 3D is slow, open `recommend.html?view=2d`.
- The demo remembers the selected listener in the browser. Use **Reset** to restore the list settings.

## Data files

| File | Built by |
|---|---|
| `demo_data.js` | `scripts/build_demo_data.py` (Music4All-Onion) |
| `results_data.js` | `scripts/build_results_data.py` (summaries in `docs/reports/`) |
| `playlist_data.js` | Optional, local only, never committed |

A missing `playlist_data.js` is normal; the three built-in listeners still work.

## Rebuild the data (optional)

The committed data files are enough to run the demo. To rebuild them from the repository root:

```powershell
python -m scripts.build_results_data
```

Rebuilding the listener data needs local Music4All-Onion files: `userid_trackid_count.tsv.bz2`, `id_information.csv`, `id_metadata.csv`, `id_genres.csv`, `id_genres_tf-idf.tsv.bz2` and `id_mfcc_stats.tsv.bz2`.

```powershell
python scripts/build_demo_counts.py <userid_trackid_count.tsv.bz2> data/demo_build
python -m scripts.train_demo_model data/demo_build
python -m scripts.build_demo_data data/demo_build <MUSIC4ALL_DIR>
```

The last command also updates `report/tables/v11_topk_profiles.tex` when the Top-10 lists change.

## Limits

- The demo model was trained without a held-out test set.
- The demo content features use genre and MFCC; the evaluated model also used MusiCNN features.
