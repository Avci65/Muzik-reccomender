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

There are three built-in listeners: mainstream, niche and repeat-heavy. With the optional file `playlist_data.js`, listeners built from a playlist or a listening history appear too.

## Controls on the Recommendations screen

| Control | Effect |
|---|---|
| Mood area on the map | Limits the list to one mood. **Show all moods** removes the limit. |
| Familiar tracks | Number of places for tracks the listener already knows |
| Taste strength | How strongly popular tracks are penalised for this listener |
| Sound match | Experimental and not evaluated; off by default |
| List 1, 2, 3 | The next ten tracks of the same ranking |
| Max 2 per artist | Limits how often one artist appears |
| Not for me | Removes a track and fills its place |
| Rank by | Orders the list by one method alone |
| Reset | Returns to the default settings |
| 2D map / 3D | Flat or tilted map. "Enter the track" needs WebGL2. |
| Mouse wheel on the map | Zooms towards the pointer, up to 5 times. Dragging turns the map, **Reset view** brings it back. |
| Stars on the map | Each star is a recommended track. Its arms, clockwise from the top, are energy, popularity, tempo (200 BPM is full length), danceability and valence; longer is higher. A value that is not in the data has no arm. Its colour goes from sad to happy. The selected star, and the one under the pointer, shows each arm in its own colour. The numbered badge shows the method. Zoom in to read the values. |

With 2 familiar tracks, taste strength 0.2, Sound match off and no mood limit, the list is the mixed hybrid described in the report. Lists made with other settings were not evaluated.

## Add songs or a listener (optional)

These functions need the local file `catalog_data.js`.

- **Add a song:** on the Recommendations screen, search for a track and add it. The list is computed again in the browser. The model is not retrained.
- **Play:** opens the track in the Spotify app, which needs an internet connection and the app.
- **Add a listener:** on the Profile screen, choose a Spotify history file or a playlist file. The file is read in the browser only and is forgotten when the tab is closed.
- **A playlist link:** the demo cannot read a link, because that needs a Spotify key. Upload a table (TSV or CSV) with the columns `spotify_id`, `title` and `artist`, or copy the songs in the Spotify desktop app and paste them. A table finds more songs, because it also holds names.
- **Turkish songs:** with `turkish_data.js`, a second, separate model adds Turkish tracks for listeners who play Turkish music. The two rankings take turns; their scores are not mixed. Rows from this model are marked. The data sources are in Section 9 of the dataset card.

None of these functions was evaluated, and none is part of the report. Each can be switched off in `fx_config.js`.

## Before a presentation

- Try the screens once on the computer and projector that will be used.
- If 3D is slow, open `recommend.html?map=flat`.
- The demo remembers the selected listener in the browser. Use **Reset** to restore the list settings.

## Data files

| File | Built by |
|---|---|
| `demo_data.js` | `scripts/build_demo_data.py` (Music4All-Onion) |
| `results_data.js` | `scripts/build_results_data.py` (summaries in `docs/reports/`) |
| `playlist_data.js` | `scripts/build_demo_data.py --playlist`; optional, not in the repository |
| `catalog_data.js` | `scripts/build_demo_catalog.py`; optional, about 20 MB, not in the repository |
| `turkish_data.js` | `scripts/build_turkish_catalog.py`; optional, needs `catalog_data.js`, not in the repository |

Missing optional files are normal; the three built-in listeners still work.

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
