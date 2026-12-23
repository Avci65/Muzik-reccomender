# Suggestions for Sections IV and V (M4) — checked against the JSON summaries

Source files: `docs/reports/v10_summaries/<dataset>/significance_discovery.json` and
`docs/reports/t011_summaries/<dataset>/summary_mean_std.json`. Line numbers refer to
`report/v11_IEEE_REPORT.tex`. The mixed-hybrid result will be added once the run finishes.

## 1. Conclusion, RQ1 sentence (line 453): the ItemKNN claim is stronger than the data

Current text: "ItemKNN leads by 0.000007 ($p_{\text{holm}}<0.001$) and also leads Recall@10
everywhere and NDCG@10 on LFM-BeyMS (0.0880, $p_{\text{holm}}=0.003$)."

What the paired tests show (ItemKNN minus ALS-Log, `significance_discovery.json`):

| Dataset | Metric | Mean diff | 95% CI | Wilcoxon p | r |
|---|---|---|---|---|---|
| Music4All-Onion | NDCG@10 | +0.000007 | [-0.0010, +0.0009] | tiny | -0.054 |
| Music4All-Onion | Recall@10 | +0.0091 | [+0.0084, +0.0098] | 0.416 | -0.004 |
| Yambda-50M | Recall@10 | +0.0013 | [+0.0004, +0.0023] | tiny | -0.122 |
| LFM-BeyMS | NDCG@10 | +0.0074 | [+0.0019, +0.0131] | 0.0002 | +0.085 |
| LFM-BeyMS | Recall@10 | +0.0032 | [+0.0020, +0.0044] | tiny | +0.148 |

- On Music4All-Onion the NDCG@10 difference is 0.000007 with an interval around zero and
  |r| = 0.05. It is a tie, not a lead.
- "Leads Recall@10 everywhere" is true for the means. The direction is consistent across users
  only on LFM-BeyMS. On Music4All-Onion the Wilcoxon test is not significant (p = 0.416), and on
  Yambda-50M r is negative although the mean is higher.

Suggested wording: "ItemKNN and ALS-Log are tied on Music4All-Onion NDCG@10 (difference 0.000007,
95% CI [-0.0010, 0.0009]). ItemKNN has the higher mean Recall@10 on all three corpora, and the
user-level direction is consistent only on LFM-BeyMS; on LFM-BeyMS it also leads NDCG@10
(0.0880, $p_{\text{holm}}=0.003$)."

The Table IV caption note ("Only ItemKNN wins NDCG@10 on Music4All") should say "by 0.000007,
a tie" for the same reason.

## 2. Section IV-A: the Music4All-Onion environment is not described

Line 444 only says "separate Music4All-Onion hardware". The 5-seed Music4All-Onion run was made
on a different machine and Python stack (Python 3.14, pandas 3.1, a different CPU) from the other
two datasets (Python 3.10, pandas 2.3, Ryzen 7 5800H). Its splits also differ slightly
(112,358 versus 112,354 active users). Suggest one sentence in IV-A stating this, with the CPU
and RAM of that machine once Tercüman sends them.

## 3. Table II and the Music4All-Onion row

The user and item counts in Table II should come from the same splits as the reported
Music4All-Onion results. Ask Tercüman for the `verify_splits` output of her splits and compare it
with the table.

## 4. Wording: "Not linked" for the artist file (Table III row "Artist names", and the dataset paragraph at line 121)

`id_information.tsv.bz2` was not available to the team, which is different from "not linked".
Suggest "not available to us" in the table and in the dataset paragraph.

## 5. What is already correct and should stay

- Table IV values, the bold marks, the abstract numbers, and the ablation range
  ($\Delta\in[-0.0149,-0.0025]$, $|r|\in[0.671,0.999]$) match the JSON summaries.
- The sentence under Table V (CF and taste lists share the same ten tracks for all three users,
  content changes at most two) matches `demo/demo_data.js`: for the niche user the taste list is
  the CF list with two tracks swapped, and content adds 0, 1 and 2 new tracks for the three users.

## 6. Mixed-hybrid result (LFM-BeyMS and Yambda-50M done; Music4All-Onion pending)

Source: `docs/reports/v11_summaries/<dataset>/mixed_hybrid.json`. Same frozen config, 5 seeds,
validation-selected settings, no new tuning. The CF and personal-frequency rows differ from v1.0 by
exactly 0.0, so the run reproduces the v1.0 numbers. Users: 4,147 (LFM-BeyMS), 9,211 (Yambda-50M).
Merge order: cf, taste, content, repeat on LFM-BeyMS; cf, taste, repeat on Yambda-50M (no content
features). Repeat slots at K=10: 2 on LFM-BeyMS, 3 on Yambda-50M.

| Dataset | CF only | Mixed without repeat | Mixed hybrid | CF with same repeat share | DiscoveryProp@10 (mixed) |
|---|---|---|---|---|---|
| LFM-BeyMS NDCG@10 | 0.0798 | 0.0799 | 0.1242 | 0.1664 | 0.800 |
| Yambda-50M NDCG@10 | 0.1405 | 0.1406 | 0.2198 | 0.2776 | 0.700 |

What the numbers support (all Holm-corrected, paired Wilcoxon):
- Mixed hybrid vs CF only: NDCG@10 +0.0444 (LFM-BeyMS) and +0.0793 (Yambda-50M), significant.
- Mixed without the repeat list is the same as CF (+0.0001), so taste and content in the mix add
  nothing to accuracy. This agrees with the ablation.
- The gain comes from the repeat list. A CF list with the same share of familiar songs is more
  accurate than the mixed list (NDCG@10 -0.0422 and -0.0578, significant), while Recall@10 does not
  differ (p_holm = 1.0 on both). So the mixed list is not a more accurate model; it is a balance of
  goals. Avoid writing that it "improves" recommendations without saying what it trades.

Short wording that can be adapted (not final text):
- "On LFM-BeyMS and Yambda-50M the mixed hybrid reaches NDCG@10 of 0.1242 and 0.2198, against 0.0798 and
  0.1405 for CF alone. The gain comes from the repeat slots: without them the mix equals CF
  (0.0799; 0.1406), and a CF list with the same share of familiar songs scores higher (0.1664;
  0.2776) at the same DiscoveryProp@10 (0.80; 0.70)."
- Add one row to Table V's note or a sentence in IV-F saying the demo's mixed list is evaluated
  offline on two datasets and that Music4All-Onion is pending.

Open: Music4All-Onion mixed-hybrid result (Tercüman). Until then, do not state a three-dataset claim.
