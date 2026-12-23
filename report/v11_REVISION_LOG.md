# Revision Log: v1.0 to v1.1

## Answers to the feedback on v1.0

| # | Feedback | What changed | Where |
|---|---|---|---|
| 1 | Fig. 5 stacks two charts; separate them with captions (a) and (b) so that it is easier to read. | The two rows now have their own headings, (a) accuracy and (b) popularity, with more space between them. Variant names are written in plain words. The caption explains (a) and (b). | Fig. 5 |
| 2 | Use (a), (b) labels wherever a figure holds more than one chart. | Every multi-chart figure is lettered: Fig. 3 (a)-(b), Fig. 4 (a)-(c), Fig. 5 (a)-(b), Fig. 6 (a)-(d). Fig. 2 already had (a)-(b). | Figs. 3-6 |
| 3 | Show the Top-K output for a user type as a table: what list each user profile receives. | New Top-10 table for a mainstream, a niche and a repeat-heavy listener, with the list that supplied each track. Users were picked by a fixed rule before any list was seen. | Section IV-F, Table V |
| 4 | In the demo, changing the mood must change the recommendations, and the system must explain why and how they changed. | The demo has four moods. It marks new and moved tracks, lists the removed ones, and gives the energy and valence values behind each change. A second control sets how many of the ten tracks are familiar ones, which is the RQ4 trade-off. A third control changes the taste strength (RQ2); values other than the reported 0.2 are marked as illustrative. | `demo/recommend.html` |
| 5 | Support with materials where needed. | The demo, its data builder and the Top-10 table source are in the package. | `demo/`, `scripts/build_demo_data.py` |

## Other changes since v1.0

| Change | Reason | Where |
|---|---|---|
| Added an offline evaluation of the mixed hybrid (code ready, results pending). | The demo should match what the report evaluates. | `src/mixed_hybrid_eval.py` |
| Added a one-command runner. | v1.1 asks for reproduction with one command. | `scripts/run_all.py` |
