# Beyond Listening Counts

**A music recommender that combines how often you play a track, how mainstream your taste is, how the music sounds, and which tracks you like to hear again.**

![The demo: a listener's taste map, ten recommendations with reasons, and the measured results](docs/images/demo.gif)

Streaming services know what you played, not what you liked. This project compares four ways of using listening histories on three public datasets, merges them into one Top-10 list, and shows the result in an interactive demo.

**[Read the report (PDF, 8 pages)](report/Beyond_Listening_Counts.pdf)**

## Try the demo

1. Download the repository: **Code → Download ZIP**, then unpack it.
2. Open the `demo` folder and double-click `index.html`.

Nothing to install, and no internet connection is needed.

| Profile | Recommendations | Evidence |
|---|---|---|
| ![Profile screen](docs/images/demo-index.jpg) | ![Recommendations screen](docs/images/demo-recommend.jpg) | ![Evidence screen](docs/images/demo-results.jpg) |
| What a listener plays, as a map of mood and energy | Ten tracks, each with its method and the reason | The measured results behind each method |

The demo has three anonymous listeners from the Music4All-Onion dataset: mainstream, niche and repeat-heavy. Its lists are examples, not evaluation results. All controls are described in [demo/README.md](demo/README.md).

## How it works

Four methods rank the whole catalogue. The mixed hybrid takes one track from each in turn and skips duplicates until the list has ten tracks.

```mermaid
flowchart LR
    H["Listening<br/>history"] --> CF["Collaborative<br/>listeners with similar plays"]
    H --> T["Taste-aware<br/>adjusts for popular tracks"]
    H --> C["Content<br/>similar sound and genre"]
    H --> R["Repeat<br/>tracks you already know"]
    CF --> M["Take turns,<br/>skip duplicates"]
    T --> M
    C --> M
    R --> M
    M --> L["Top-10 list<br/>with reasons"]
```

The collaborative model is implicit ALS, which gives more weight to tracks that were played more often. Yambda-50M has no content features here, so its mix uses three rankings.

## What we found

| Question | Answer |
|---|---|
| Does counting plays help? | A little. Log-scaled counts score higher than raw counts on all three datasets, but the difference is significant only on Yambda-50M. |
| Does taste-aware ranking help? | It makes lists slightly less popular at the same accuracy. |
| Do audio and genre features help? | Hardly, for tracks that already have listening data. |
| What do repeats do? | Accuracy rises strongly, but the listener discovers less. |
| Is the mix better? | It scores higher than collaborative filtering alone, but the gain comes from its repeat places. |

NDCG@10 on test data, mean of five seeds (higher is better):

| List | Music4All-Onion | LFM-BeyMS | Yambda-50M |
|---|---:|---:|---:|
| Collaborative only | 0.0868 | 0.0798 | 0.1405 |
| Mix without repeats | 0.0869 | 0.0799 | 0.1406 |
| **Mixed hybrid** | **0.1323** | **0.1242** | **0.2198** |
| Collaborative with the same number of repeats | 0.1738 | 0.1664 | 0.2776 |

So the mix is a clear balance between familiar and new tracks, **not a more accurate model**. All tests are offline; no listeners were asked.

## Check the numbers

This compares 165 numbers in the report with the stored results. It needs only Python, no packages and no dataset:

```bash
python scripts/compare_with_report.py
```

To rebuild the tables and figures and run the tests (Python 3.13, still no dataset):

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/run_all.py
python -m pytest -q tests/
```

Training the models again is described in [docs/REPRODUCE.md](docs/REPRODUCE.md).

## Data

Raw data is not in this repository. Please follow the licences of the sources.

| Dataset | Source | Licence (as reported) |
|---|---|---|
| Music4All-Onion | [Zenodo 15394646](https://doi.org/10.5281/zenodo.15394646) | CC BY 4.0 |
| LFM-BeyMS | [Zenodo 3784765](https://doi.org/10.5281/zenodo.3784765) | CC BY 4.0 |
| Yambda-50M | [Hugging Face `yandex/yambda`](https://huggingface.co/datasets/yandex/yambda) | Apache-2.0 |

## What is where

| Path | Content |
|---|---|
| [`demo/`](demo/) | The offline demo |
| [`src/`](src/) | Models, metrics, evaluation and statistical tests |
| [`scripts/`](scripts/) | Commands that build the tables, the figures and the demo data |
| [`configs/`](configs/) | The settings of the experiments, fixed before the final runs |
| [`docs/reports/`](docs/reports/) | The results of every run, as JSON and Markdown |
| [`report/`](report/) | The [report](report/Beyond_Listening_Counts.pdf) (PDF, LaTeX source, tables, figures). Its `supplementary_material_v1.1/` is the submitted package; the same results are in `docs/reports/` and `report/tables/`. |
| [`cards/`](cards/) | [Datasets](cards/dataset_card.md), [metrics](cards/metric_card.md) and [design decisions](cards/decision_log.md) |
| [`tests/`](tests/) | Automated tests |

## Authors

M. Selçuk, A. Avci and A. Tercüman, Department of Computer Engineering, Eskişehir Osmangazi University. Term project of the recommender systems course, December 2026. The use of AI tools is described at the end of the [report](report/Beyond_Listening_Counts.pdf).
