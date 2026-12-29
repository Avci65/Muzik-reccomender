# Train the models again

This is optional. The stored results in `docs/reports/` are enough to check the report; see the [README](../README.md#check-the-numbers).

Run all commands from the root of the repository, after `pip install -r requirements.txt`.

## 1. Get the data

`scripts/get_data.py` downloads the public files and checks them (about 6 GB for all three datasets). See its options with:

```bash
python scripts/get_data.py --help
```

Sizes, features and limits are in the [dataset card](../cards/dataset_card.md).

## 2. Prepare the splits

The models start from splits by time for each listener. **The script that builds these splits (`make_splits_v2.py`) is not in this repository.** The rules are in section 3 of the [dataset card](../cards/dataset_card.md), and `python -m src.verify_splits --help` shows how to check your own splits. `python -m src.feature_inventory --help` does the same for the content features.

Expected folders:

```text
<DATA_ROOT>/
  splits_v2/{train,val,test,trainval,test_final}_{lfm_beyms,yambda,music4all_onion}.parquet
  lfm_beyms/dataset/events.csv
  lfm_beyms/creation/acoustic_features_lfm_id.tsv
  music4all_onion/id_musicnn.tsv.bz2
  music4all_onion/id_mfcc_stats.tsv.bz2
  music4all_onion/id_genres_tf-idf.tsv.bz2
```

## 3. Run everything

```bash
python scripts/run_all.py --data-root <DATA_ROOT>
```

For each dataset it checks the splits, runs the experiments with five seeds, the ablation with paired tests and the mixed hybrid, and builds the tables and figures. Then it compares the new results with the report. Settings come from `configs/experiment_v03.yaml`; nothing is tuned on test data. Music4All-Onion alone can take many hours.

A number counts as `close` when it differs by at most 0.002, because a new training on another computer is not bit-identical. The reported runs were started step by step; this one command was tested with small synthetic files.

| Option | Effect |
|---|---|
| `--datasets lfm_beyms yambda` | Run only some datasets. Figures need all three. |
| `--dry-run` | Print the commands without running them |
| `--out <dir>` | Change the output folder (default `runs/`) |
| `--from-raw <dir>` | Also download the data and build the splits; needs a folder with the split scripts in `--data-scripts` |

## 4. Find the results

Each run creates a new folder in `runs/` and never changes `docs/reports/`.

| Path in the run folder | Content |
|---|---|
| `note.md`, `run.log`, `commands.json`, `config.yaml` | What was run, with the exact settings |
| `comparison.md` | Every compared number: report, result and verdict |
| `reports/` | New JSON summaries (full runs only) |
| `tables/`, `figures/` | Rebuilt tables and figures |

## 5. Build the report

Needs a LaTeX installation with IEEEtran.

```bash
python scripts/build_v10_figures.py
cd report
pdflatex v11_IEEE_REPORT.tex
pdflatex v11_IEEE_REPORT.tex
```
