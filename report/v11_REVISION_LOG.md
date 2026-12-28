# Revision Log: v1.0 to v1.1

## Answers to the feedback on v1.0

| # | Feedback | What changed | Where |
|---|---|---|---|
| 1 | Fig. 5 stacks two charts; separate them with captions (a) and (b) so that it is easier to read. | The two rows now have their own headings, (a) accuracy and (b) popularity, with more space between them. Variant names are written in plain words. The caption explains (a) and (b). | Fig. 5 |
| 2 | Use (a), (b) labels wherever a figure holds more than one chart. | Every multi-chart figure is lettered: Fig. 3 (a)-(b), Fig. 4 (a)-(c), Fig. 5 (a)-(b), Fig. 6 (a)-(d). Fig. 2 already had (a)-(b). | Figs. 3-6 |
| 3 | Show the Top-K output for a user type as a table: what list each user profile receives. | New Top-10 table for a mainstream, a niche and a repeat-heavy listener, with the list that supplied each track. Users were picked by a fixed rule before any list was seen. | Section IV-G, Table VI |
| 4 | In the demo, changing the mood must change the recommendations, and the system must explain why and how they changed. | The demo has four moods. It marks new and moved tracks, lists the removed ones, and gives the energy and valence values behind each change. The tracks are drawn on an energy-valence map, where the mood is selected and removed tracks stay visible. A second control sets how many of the ten tracks are familiar ones, which is the RQ4 trade-off. A third control changes the taste strength (RQ2); values other than the reported 0.2 are marked as illustrative. | `demo/recommend.html` |
| 5 | Support with materials where needed. | The demo, its data builder and the Top-10 table source are in the package. | `demo/`, `scripts/build_demo_data.py` |

## Other changes since v1.0

| Change | Reason | Where |
|---|---|---|
| Added the mixed hybrid as a method (Eq. 8) and evaluated it offline on all three datasets (5 seeds, settings reused from RQ1-RQ4, no new tuning). NDCG@10 rises over CF alone (0.0868 to 0.1323 on Music4All-Onion, 0.0798 to 0.1242 on LFM-BeyMS, 0.1405 to 0.2198 on Yambda-50M) and DiscoveryProp@10 falls to 0.80, 0.80 and 0.70. Without repeats the mix scores almost the same as CF (differences of about 0.0001), and CF with the same repeat quota scores higher (0.1738; 0.1664; 0.2776), so the report does not call the mix a more accurate model. CF and personal-frequency results match v1.0 exactly. | The demo should match what the report evaluates. | Abstract, Sections III-C (v), IV-F, V-A, VI, Table V; `src/mixed_hybrid_eval.py`, `docs/reports/v11_summaries/` |
| Fig. 1 now shows the mixed hybrid; the box of the two unevaluated code extensions was removed. | The figure should show what is evaluated. | Fig. 1, Section III-C |
| ItemKNN and ALS-Log are now described as tied on Music4All-Onion (difference 0.000007, 95% interval -0.0010 to 0.0009), and the text says that the rank test is still significant. It also says that the higher mean Recall@10 of ItemKNN is supported by the user-level test only on LFM-BeyMS. | v1.0 called the first one a lead, which was stronger than the data. | Abstract, Section IV-B, Table IV note, Section VI |
| "Not linked" became "not in release" for the Music4All-Onion artist names. | The Zenodo release has no artist file; Table VI takes the names from the base Music4All dataset. | Section III-B, Table III |
| Section IV-A states that Music4All-Onion ran on a second computer with Python 3.14, the others with Python 3.10. | Comparability of the runs. | Section IV-A |
| Removed the equation of two descriptors that no reported result uses (tail ratio, repeat intensity) and the self-information metric, which the report does not discuss. Shortened the abstract, the split and ablation explanations, the discussion and the conclusion. The v0.3 against v1.0 subsection became one sentence. | Space for the mixed hybrid within eight pages. | Abstract, Sections II, III, V, VI |
| Shaded every second row in all six tables; Table IV now has the same rules as the others. | Rows are easier to follow. | Tables I-VI |
| The surname of the second author is spelled Avci. | Requested by the author. | Author block, statements |
| Added Methodology and Software to the contributions of Selçuk. | Requested by the author. | Author Contributions |
| Updated the AI Usage Statement. | It described v1.0. | AI Usage Statement |
| Added a one-command runner. It can start from the raw downloads, and it compares the results with 165 numbers printed in the report. | v1.1 asks for reproduction with one command. | `scripts/run_all.py`, `scripts/compare_with_report.py` |
| Added a decision log, `references.bib`, exact package versions and a folder for each run. | v1.1 asks for the complete package. | `cards/`, `paper_source/`, `code/requirements.txt`, `runs/` |
| Defined symbols that were used without explanation (artist counts, track listeners, content score) and removed the unreported effect size d_z from the contributions. | Found in a final check of the report. | Sections I, III-C |
| The dataset card names the source, licence, size and limits of the data behind the optional Turkish songs in the demo. It no longer says that the demo uses only Music4All-Onion. | Every data source should be named, also when it is used only in the demo. | `cards/dataset_card.md`, Sections 1 and 9 |
| Added a revision log for v0.2, written afterwards from the submitted reports. | v0.2 was submitted without one, and v1.1 asks for it. | `history/v0.2/` |
| Added a script that downloads the public raw data and checks it. | v1.1 asks for the script that obtains the data. | `data/get_data.py` |
| Pointers to supplementary material now read `supplementary_material_v1.1/`; Fig. 3 and Fig. 4 captions name panels (a), (b), (c). | The package name and the lettered panels changed. | Table IV note, Figs. 3-6 captions |
