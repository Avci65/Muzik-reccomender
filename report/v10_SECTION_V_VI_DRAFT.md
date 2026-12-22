# v10_SECTION_V_VI_DRAFT.md — V10-S1 & V10-S2 çalışma taslağı

> **Sahip:** Aslıgül Tercüman (`asligultercuman`) · **Dal:** `asligul/v10-writing-review` · **Görevler:** `V10-S1`, `V10-S2`
> **Taban:** `report/v03_IEEE_REPORT_DRAFT.tex` (v0.3) + `docs/reports/t011_summaries/` (LFM-BeyMS, Music4All-Onion 5-seed, Yambda-50M `summary_table.md`, `summary_mean_std.json` ve `val_selected_params.json`) + `docs/reports/v10_summaries/` (IV.D ablasyon ve IV.E anlamlılık JSON'ları) + `docs/reports/verify_*.json` & `docs/reports/dataset_feature_inventory.json`
> **Kural:** Her sayı Bölüm 5'teki izlenebilirlik tablosunda gerçek repo yoluyla listelidir; hiçbir sayı uydurulmamıştır. v1.0 entegrasyonunda M4A 5-seed ve IV.D/IV.E değerleri JSON kaynaklarından güncellenmiştir.
> **Dil:** Makaleye girecek metinler İngilizce, ekip notları Türkçedir. Metinler `.tex`'e Abdullah (`V10-A2`) tarafından işlenecektir; bu dosya `.tex`'e dokunmaz.

---

## 1. V10-S1 — Bölüm V.D (Limitations & Threats to Validity)

### 1.1 Tam sürüm (485 kelime)

**D. Limitations and Threats to Validity**

*Missing data and the unobserved-equals-negative assumption.* Our data are implicit logs in which $r_{ui}=0$ means only that a play was not observed, not that the track was disliked. Whether a track is unplayed depends on what the platform exposed, on catalog availability, and on the listener's own taste, so the missingness is plausibly missing-not-at-random (MNAR). ALS treats every unobserved pair as a low-confidence negative ($p_{ui}=0$, $c_{ui}=1$), and the evaluator counts only held-out plays as relevant, so relevant but never-exposed tracks are scored as misses. Our metrics therefore measure agreement with future logged plays, not preference. We did not model exposure (e.g., with propensity weighting), so absolute scores may favor familiar and popular items, and method rankings could change under an exposure-aware protocol.

Feature missingness is small but not zero. On LFM-BeyMS, 3,595 of the 3,471,884 rows (0.10%) in the full acoustic file contain non-finite values; in the active \texttt{trainval} catalog, 181 items have partially missing values and 18 are unusable, leaving 99.995% of the 393,374 items usable. RQ3 imputes partial gaps with the fit-only mean (when the missing ratio is below 0.5) and falls back to CF scores for missing content, so the affected items are few; however, we did not test whether they are missing at random or measure their share of plays. On Music4All-Onion, the artist file \texttt{id\_information.tsv.bz2} was not linked to our runs, so artist-based $\tau_u$ and $H_u$ subgroup analyses (RQ2) cover LFM-BeyMS only (4,148 users split evenly into 2,074 mainstream and 2,074 beyond-mainstream listeners), whereas our v1.0 ablation (Section IV-D) evaluates the universal interaction-only taste profile (\texttt{mean\_pop\_pct\_u}) and entropy modulation across all three datasets; the tag TF-IDF block is missing for 19.22% of Music4All-Onion items and was excluded from RQ3.

*Limits of offline evaluation.* NDCG@10, Recall@10, and AvgNormPop@10 are computed against logged future plays, which may themselves have been shaped by the platform's interface and recommenders. They do not capture satisfaction, listening duration (we use play events only, without completion or reactions), or long-term discovery, so a higher offline score does not guarantee that a user is better served. Our own results show this: in RQ4, NDCG@10 increases with every step of $\delta$ (0.2308 to 0.3170 from $\delta=0.5$ to $\delta=1.0$ on LFM-BeyMS), consistent with held-out plays being dominated by repeats (PersonalFreq reaches 0.4723--0.6267), yet DiscProp@10 falls from 0.5002 to 0.0008, so the accuracy-optimal list almost never introduces a new track. Likewise, the AvgNormPop@10 reduction from taste-aware reranking (0.7452 to 0.7273) is a list-level proxy, and we have no evidence that listeners perceive these lists as more relevant or diverse. We ran no user study or online test.

*Other threats.* Time cutoffs are per user rather than global; LFM-BeyMS warm-start pruning removed 16.5% of \texttt{test\_final} rows, so results apply to warm users and items; Music4All-Onion and LFM-BeyMS share Last.fm lineage, so agreement between them is sampling-period replication rather than independent confirmation; the 5-seed Music4All-Onion evaluation ran in a newer Python 3.14 / pandas 3.1 environment than the 3-seed preliminary run (112,358 vs.\ 112,354 active discovery users, shifting means by at most 0.0003); and while reported table standard deviations reflect seed variation only, Section IV-E supplements them with user-level paired Wilcoxon signed-rank tests (Holm--Bonferroni corrected), 2,000-resample paired bootstrap 95% CIs, rank-biserial $r$, and Cohen's $d_z$.

### 1.2 Kısa sürüm (168 kelime) — sayfa bütçesi taşarsa

**D. Limitations and Threats to Validity.** Implicit logs record plays, not dislikes: an unplayed track may simply never have been exposed, so missingness is plausibly MNAR. ALS treats unobserved pairs as low-confidence negatives and the evaluator counts only held-out plays as relevant, so our metrics measure agreement with logged future behavior, not preference, and we did not model exposure. Feature gaps are small: on LFM-BeyMS, 3,595 of 3,471,884 full-file acoustic rows (0.10%) are non-finite, with 181 active items partially missing and 18 unusable (99.995% usable); on Music4All-Onion the artist file was not linked, so artist-based RQ2 subgroups cover LFM-BeyMS only (universal taste is ablated across all three corpora), and the tag block (19.22% missing) was excluded from RQ3. Offline NDCG@10, Recall@10, and AvgNormPop@10 do not capture satisfaction, listening duration, or long-term discovery; in RQ4, NDCG@10 rises with $\delta$ (0.2308 to 0.3170 on LFM-BeyMS) while DiscProp@10 falls from 0.5002 to 0.0008. Further threats: per-user time cutoffs, 16.5% \texttt{test\_final} pruning on LFM-BeyMS, shared Last.fm lineage of two corpora, and offline-only inference (supplemented by paired Wilcoxon/Holm--Bonferroni tests in Section IV-E).

> **Sayfa notu:** Tam sürüm iki sütunlu IEEE düzeninde yaklaşık 0,4–0,5 sayfa tutar. `V10-A2` sırasında 8 sayfa sınırı sıkışırsa kısa sürüme geçilmelidir. İkisi de aynı iddiaları taşır, kısa olan örnekleri azaltır.

---

## 2. V10-S1 — Giriş–Sonuç Tutarlılık Denetimi

Ölçüt (Altın Kural): *Giriş, sonuçların vaat ettiğini söylemeli, fazlasını değil.* Satır numaraları `v03_IEEE_REPORT_DRAFT.tex` içindir (482 satır). Önem: **Y** = yüksek (hatalı veya kanıtsız iddia), **O** = orta (vaat/sonuç uyumsuzluğu), **D** = düşük (üslup/hedge).

| # | Satır | Metindeki ifade | Durum | Kanıt | Öneri | Önem |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | 37 (Abstract) | "NDCG@10/Recall@10 std ≤ 0.0002" (parantez içinde 3-seed Music4All-Onion'ın yanında) | **Kısmen doğru** | İfade v0.3 Abstract'ta `3 seeds Music4All-Onion` parantezinin içindeydi ve Music4All-Onion için doğrudur (en çok 0.0002); ancak üç veri setinin tamamını kapsadığı izlenimini verebilir (LFM-BeyMS NDCG@10 std 0.0008, Yambda 0.0003). | Belirsizliği gidermek için Abstract'tan çıkarıldı; 5-seed tamamlandığı için gerek kalmadı. | O |
| 2 | 37 (Abstract) | "universal taste, β>0, KB, weighted engine are implemented with evaluation deferred to v1.0" | **Vaat var, sonuç yok (KB/engine); univ. taste & β>0 IV.D'de değerlendirildi.** | v1.0'da `universal_mean_pop_pct_u` ve `β=0.5` IV.D ablasyonunda üç veri setinde ölçüldü; `MusicKnowledgeBase` ve `MultiDatasetHybridEngine` değerlendirilmedi. | Abstract'tan "deferred to v1.0" çıkarıldı; yalnızca ölçülen IV.D ablasyonu ve IV.E anlamlılığı eklendi. | Y |
| 3 | 37 (Abstract) | Yalnızca "ALS-Log, ALS-Raw'u geçer" öne çıkarılıyor | **Eksik çerçeve** | ItemKNN, 3 veri setinin hepsinde en yüksek Recall@10 (LFM 0.0113, Yambda 0.0141, M4A 5-seed 0.0405), LFM-BeyMS'te en yüksek NDCG@10 (0.0880) ve M4A 5-seed'de ALS-Log ile 0.0933'te eşit (0.093259 vs 0.093252). | Yeni Abstract ve Conclusion'da ItemKNN açıkça var. | O |
| 4 | 37, 434 | "smooth accuracy–novelty Pareto frontiers across all three corpora" | **Abartılı (Music4All)** | Music4All 5-seed'de Unconstrained (NDCG 0.2690; DiscProp 0.3327), δ=0.7'yi (0.2678; 0.3061) iki metrikte de domine ediyor (3-seed'de 0.2687/0.3328 vs 0.2675/0.3061 idi). LFM ve Yambda'da domine eden yok. NDCG@10, 3 veri setinde δ ile monoton artıyor (doğrulandı). | "Monoton bir doğruluk–yenilik ödünleşimi" yaz. Pareto kelimesini kullanacaksan Music4All istisnasını belirt. Yeni metinde "monotonically" kullanıldı. | O |
| 5 | 41 (Keywords) | "knowledge base", "hybrid recommender", "taste diversity" | **Kanıtsız anahtar sözcük** | KB değerlendirilmedi. Weighted hybrid engine değerlendirilmedi. H_u yalnızca alt grup katmanlaması için kullanıldı. | "knowledge base" çıkar. "hybrid recommender" yerine "content-based filtering". Yeni liste Bölüm 3.3'te. | O |
| 6 | 48 (Giriş) | "…hurting beyond-mainstream listeners" | **Atıfsız, sonuçla desteklenmiyor** | Giriş'te atıf yok (Kowald yalnızca Bölüm II'de). Fig. 2 yalnızca Popularity ile karşılaştırıyor, ALS alt grup sonucu yok (Bölüm V "cannot tell" diyor). | `\cite{kowald2021}` ekle veya "prior work reports" diye çerçevele. | O |
| 7 | 48 (Giriş) | "equating unplayed tracks with dislike" | Motivasyon, test edilmiyor | MNAR varsayımı hiçbir yerde tartışılmıyordu. | V.D'nin ilk paragrafı bunu karşılıyor. Girişe "(see Section V-D)" yönlendirmesi eklenebilir. | D |
| 8 | 50 | "as a comparative architectural study" | **Uyumsuz etiket** | Mimari karşılaştırma yok. Karşılaştırılan şey ağırlıklandırma, yeniden sıralama, içerik ve tekrar kotası. | "comparative empirical study". | D |
| 9 | 55 (RQ2) | "…across user groups defined by diversity (H_u) and mainstreaminess (τ_u)" | **Kısmen yanıtlı** | Yalnızca LFM-BeyMS. Tablo ve yorum τ_u üzerinden. H_u tertilleri yalnızca Fig. 2'de. Karşılaştırma Popularity'ye karşı, ALS alt grubu yok. | RQ2'yi daralt: "On LFM-BeyMS, how does taste-aware reranking affect accuracy and popularity, and how does accuracy differ across τ_u groups?" ALS alt grubu eklenecekse yeni koşu gerekir ve V10 planında yok. | Y |
| 10 | 56 (RQ3) | "…how consistent are the findings across datasets?" | **Zayıf vaat** | İçerik özelliği yalnızca LFM-BeyMS ve Music4All'da var. Yambda'da yok. | "across the two datasets with content features". | O |
| 11 | 62 (Katkı 1) | "3 seeds Music4All-Onion, [7, 999] in v1.0" | **Güncellendi (5 seed)** | `docs/reports/t011_summaries/music4all_onion/summary_mean_std.json` artık 5 seed (`[42, 123, 2026, 7, 999]`, `n_users=112,358`). | 3 veri setinin tamamında 5 seed olarak güncellendi; 112,354→112,358 ortam farkı şeffafça belirtildi. | O |
| 12 | 63–65 (Katkı 2–4) | Her biri "…implemented with evaluation deferred to v1.0" ile bitiyor (universal taste/β>0, KB, weighted engine) | **Kanıtsız katkı** | Hiçbirinin sonucu yok. | Katkı listesinden çıkar. Katkılar yalnızca ölçülenler olsun: protokol, RQ1 karşılaştırması, taste-aware reranking, content hybrid, δ-quota, IV.D/IV.E (gelirse). | Y |
| 13 | 68 | "Section V discusses findings, threats to validity, and the v1.0 roadmap" | Güncellenecek | IV.D ve IV.E eklenecek. Roadmap bölümü kalkacak. | Yol haritası cümlesini V.D (limitations) ve VI (future work) olarak güncelle. | O |
| 14 | 87, 101, 103, 107 (Tablo I) | "(KB v1.0)", "univ./β>0 v1.0", "+KB impl., v1.0", "eval. deferred to v1.0" | **Kanıtsız yetenek** | "Content/KB" sütununda KB için ✓ var. | Sütunu "Content" yap. "deferred" ifadelerini sil. | Y |
| 15 | 165, 177, 260, 289, 319, 386 | "Deferred to v1.0", "In v0.3, only β=0…", "(v) Knowledge Base and Weighted Hybrid Engine (v1.0)… Neither module was run", "no demo was built" | **Sürüm dili bayat** | v1.0 teslimde bunlar kendi kendini yalanlıyor. Bölüm III.D(v) ve Fig. 1'deki KB ve Engine kutuları değerlendirilmemiş bileşenlere yer harcıyor. | III.D(v) → tek cümlelik "implemented, not evaluated" ya da sil. Fig. 1'de kutuları kaldır veya kesikli çiz. 8 sayfa bütçesine katkısı olur. | Y |
| 16 | 405, 422–430 | "Discussion and v1.0 Roadmap", 4 maddelik roadmap | Güncellenecek | Madde 4 (anlamlılık) → IV.E. Madde 2 (ablasyon) → IV.D. Madde 1 → `V10-M1`. Madde 3 (KB, engine, demo) → ya kalkar ya Future Work. | Başlık "Discussion". V.D bu dosyadaki metinle. Roadmap kaldırılır, kalan maddeler VI Future Work'e. | Y |
| 17 | 423 | "no significance tests were run in v0.3" | Güncellenecek | IV.E gelince doğru değil. | IV.E sonuçlarına göre yeniden yaz. Bölüm V'teki "outperforms" ifadeleri anlamlılığa bağlanmalı. | O |
| 18 | 434 | Conclusion: "3 seeds in v0.3", sonunda `% TEAM TO REVIEW`, Future Work yok | Yenilenecek | — | Bölüm 4'teki Conclusion ile değiştir. `% TEAM TO REVIEW` işareti silinir. | O |
| 19 | ~410–414 | "raw counts let a few heavily repeated tracks dominate…", "content appears to act mainly as a tie-breaker", "item co-occurrence suits catalogs where users return…" | Mekanizma yorumu, doğrudan kanıtı yok | İfadeler zaten "suggesting/appears" ile hedge'li. | Hedge kalsın. IV.D'de `-Content (γ=0)` sonucu gelirse tie-breaker yorumu doğrulanabilir. | D |
| 20 | Tablo II başlığı | "Dataset Statistics … (Reported v0.2)" | **Kapatıldı (doğrulandı)** | `docs/reports/verify_yambda.json` doğrulaması: `trainval` = `9,232` kullanıcı (Tablo II), `test_final` = `9,211` aktif kullanıcı (`docs/reports/t011_summaries/yambda/summary_table.md` RQ4 `N_users=9,211`; RQ1 Discovery `9,154` çünkü 57 kullanıcının görünmemiş test öğesi yok). `verify_lfm_beyms.json` ve `verify_music4all_onion.json` da Tablo II sayılarını birebir doğrular. | Tablo II başlığındaki "(Reported v0.2)" kaldırıldı; `verify_*.json` ile doğrulanmış istatistikler olarak güncellendi. | D |

**Ayrıca doğrulandı (tutarlı):** Abstract ve Conclusion'daki RQ1 NDCG@10 değerleri, ItemKNN iddiaları, RQ2 popülerlik düşüşü (0.7452 → 0.7273), RQ3 hibrit eşleşmesi ve RQ4 monotonluğu özet tablolarla uyuşuyor.

---

## 3. V10-S2 — Final Başlık, Abstract, Index Terms

### 3.1 Başlık önerisi (`F-1` — `PENDING-DECISION`)

> **Durum:** `PENDING-DECISION` (Ekip onayı bekleniyor; onaylanana kadar `report/v10_IEEE_REPORT.tex` mevcut başlığı korur. Not: v1.0 IV.D ablasyonu artık evrensel zevk + entropi + içerik hibritini üç veri setinin tamamında değerlendirmektedir.)

**Önerilen (`F-1`):** Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation

Neden: "Taste-Aware Hybrid" başlığı, v0.3'te yalnızca LFM-BeyMS'te ve kısmen değerlendirilen iki bileşeni öne çıkarıyordu (içerik hibriti CF'yi geçmiyor). Yeni başlık, ölçülen dört etkeni sıralıyor; ekip nihai başlığı `PENDING-DECISION` olarak karara bağlamalıdır.

Alternatifler:
- Beyond Listening Counts: A Multi-Dataset Offline Study of Frequency Weighting, Taste-Aware Reranking, and Repeat Consumption in Music Recommendation
- Listening Counts, Taste, Content, and Repeats: A Leakage-Free Comparison on Three Music Listening Corpora

### 3.2 Abstract (234 kelime — 5-seed M4A + IV.D/IV.E entegre)

Implicit music logs record play counts instead of ratings, so it is unclear how listening frequency, taste, audio content, and repeat consumption should be combined in a recommender. We compare these factors on Music4All-Onion, LFM-BeyMS, and Yambda-50M under one leakage-free protocol: train-only 5-core filtering, per-user temporal splits, full-catalog ranking, a fixed 12-trial tuning budget, and 5 test seeds across all three corpora. Four research questions are studied: play-count weighting in implicit ALS (RQ1), mainstreaminess-aware popularity reranking on LFM-BeyMS (RQ2), block-normalized acoustic and genre content features (RQ3), and a repeat-versus-discovery quota (RQ4), complemented by a leave-one-out hybrid ablation using universal interaction-only taste and entropy modulation and user-level paired significance tests (Wilcoxon signed-rank with Holm--Bonferroni correction and 95% bootstrap CIs). Logarithmic ALS achieves higher mean NDCG@10 than raw-count ALS on all three datasets (0.0807 vs. 0.0785, 0.1419 vs. 0.1372, 0.0933 vs. 0.0920; significant on Yambda-50M, $p_{\text{holm}}<0.001$), stays within one standard deviation of binary ALS on LFM-BeyMS, and ties ItemKNN on Music4All-Onion (0.0933); ItemKNN leads Recall@10 everywhere and NDCG@10 on LFM-BeyMS (0.0880, $p_{\text{holm}}=0.0026$). Taste-aware reranking lowers popularity on LFM-BeyMS (0.7452 to 0.7273) without NDCG@10 loss, content hybrids match CF, and raising the repeat quota from 0.5 to 1.0 lifts NDCG@10 on LFM-BeyMS from 0.2308 to 0.3170 while discovery proportion drops from 0.5002 to 0.0008. In ablation, hybrid components preserve accuracy while consistently reducing AvgNormPop@10 across all three datasets ($\Delta \in [-0.0149, -0.0025]$, $p_{\text{holm}}<0.001$, $|r| \in [0.671, 0.999]$). All results are offline.

**Neden tek başına ayakta durur:** problem, yaklaşım, üç veri seti, protokol, 5-seed kapsamı, dört RQ'nun sayılı sonuçları, IV.D ablasyon / IV.E anlamlılık bulguları ve "offline" sınırı tek paragrafta.

### 3.3 IEEE Index Terms

beyond-accuracy evaluation, collaborative filtering, content-based filtering, implicit feedback, mainstreaminess, music recommendation, popularity bias, repeat consumption.

IEEE geleneğine uygun olarak alfabetik. "knowledge base" ve "hybrid recommender" çıkarıldı (bkz. denetim #5).

---

## 4. V10-S2 — Bölüm VI. Conclusion (278 kelime, hedef ≤ 0,5 sayfa)

This study compared frequency weighting, taste-aware reranking, content-enhanced collaborative filtering, and repeat-versus-discovery control on LFM-BeyMS, Yambda-50M, and Music4All-Onion under one leakage-free, 5-seed full-catalog protocol.

**RQ1.** Logarithmic weighting achieved higher mean NDCG@10 than raw counts on all three datasets (0.0807 vs. 0.0785, 0.1419 vs. 0.1372, 0.0933 vs. 0.0920; significant under Holm-corrected Wilcoxon on Yambda-50M, $p_{\text{holm}}<0.001$), yet binary ALS is indistinguishable on LFM-BeyMS (0.0806) and Yambda-50M (0.1416; both $p_{\text{holm}}=1.000$), confirming that most of the signal lies in whether a track was played. ItemKNN led Recall@10 everywhere (0.0113, 0.0141, 0.0405), led NDCG@10 on LFM-BeyMS (0.0880, $p_{\text{holm}}=0.0026$), and tied ALS-Log on Music4All-Onion (0.0933). **RQ2.** On LFM-BeyMS, artist-based taste-aware reranking cut AvgNormPop@10 from 0.7452 to 0.7273 with no NDCG@10 loss (0.0810 vs. 0.0806). **RQ3.** Content hybrids matched collaborative filtering (0.0803 vs. 0.0806 on LFM-BeyMS; 0.0933 vs. 0.0933 on Music4All-Onion), while content alone was weak (0.0025 and 0.0148), so on warm catalogs content acts mainly as a tie-breaker. **RQ4.** NDCG@10 rose monotonically with the repeat quota on every dataset ($p_{\text{holm}}<0.001$), and PersonalFreq reached 0.6084, 0.6267, and 0.4723, but only at near-zero discovery (DiscProp@10 $\le 0.0179$); offline accuracy alone therefore favors familiarity. **Ablation & Significance.** Combining universal taste, entropy modulation ($\beta=0.5$), and content preserves NDCG@10 and Recall@10 while consistently lowering AvgNormPop@10 across all three datasets ($\Delta=-0.0149$, $-0.0025$, $-0.0034$; all $p_{\text{holm}}<0.001$, large directional $|r| \in [0.671, 0.999]$). All findings are offline, and artist-based subgroup results rest on LFM-BeyMS only (Section V-D).

**Future work** follows from these findings: (i) combine ItemKNN and ALS, since ItemKNN leads Recall@10 while ALS-Log leads NDCG@10 on Yambda-50M; (ii) report ALS subgroup results to test whether reranking narrows the gap between low- and high-mainstream listeners; (iii) learn a per-user repeat quota, because the best global quota maximizes accuracy but removes discovery; and (iv) move to exposure-aware or online evaluation with richer signals such as listening completion.

**Sayfa tahmini:** ~278 kelime ≈ iki sütunlu IEEE'de yaklaşık 0,35 sayfa. Future Work, her biri bir bulguya bağlı 4 maddedir: (i) ItemKNN–ALS metrik ayrışması, (ii) ALS alt grup sonucu eksikliği, (iii) δ'nın global olması ve keşfi yok etmesi, (iv) offline sınırı.

---

## 5. Sayı İzlenebilirliği (kaynak → metin)

Kaynak kısaltmaları:
- **LFM** = `docs/reports/t011_summaries/lfm_beyms/summary_table.md` + `docs/reports/t011_summaries/lfm_beyms/val_selected_params.json`
- **M4A** = `docs/reports/t011_summaries/music4all_onion/summary_table.md` + `docs/reports/t011_summaries/music4all_onion/summary_mean_std.json` + `docs/reports/t011_summaries/music4all_onion/val_selected_params.json` (5 seed: `[42, 123, 2026, 7, 999]`, `n_users=112,358` discovery / `116,322` full-warm)
- **YAM** = `docs/reports/t011_summaries/yambda/summary_table.md` + `docs/reports/t011_summaries/yambda/val_selected_params.json`
- **V10** = `docs/reports/v10_summaries/{lfm_beyms,yambda,music4all_onion}/{ablation_summary.json,significance_discovery.json,significance_full_warm.json}`
- **VER** = `docs/reports/verify_{lfm_beyms,yambda,music4all_onion}.json` + `docs/reports/dataset_feature_inventory.json`

| Sayı | Anlamı | Kaynak |
| :-- | :-- | :-- |
| 0.0807 / 0.0785 | LFM ALS-Log / ALS-Raw NDCG@10 | LFM rq1 |
| 0.1419 / 0.1372 | YAM ALS-Log / ALS-Raw NDCG@10 | YAM rq1 |
| 0.0933 / 0.0920 | M4A (5s) ALS-Log / ALS-Raw NDCG@10 (0.093252 / 0.092035) | M4A rq1 |
| 0.0806, 0.1416, 0.0926 | LFM, YAM, M4A (5s) ALS-Binary NDCG@10 | LFM, YAM, M4A rq1 |
| 0.0880 (LFM), 0.0933 (M4A 5s: 0.093259) | ItemKNN NDCG@10 | LFM, M4A rq1 |
| 0.0113 / 0.0141 / 0.0405 | ItemKNN Recall@10 (LFM / YAM / M4A 5s) | LFM, YAM, M4A rq1 |
| 0.7452 → 0.7273 | LFM AvgNormPop@10: ALS-Binary → Taste-Aware | LFM rq1, rq2 |
| 0.0810 | LFM Taste-Aware NDCG@10 (std 0.0006) | LFM rq2 |
| λ1* = 0.2 (LFM), γ* = 0.2 (LFM), γ* = 0.1 (M4A) | Doğrulama seçimleri | `val_selected_params.json` |
| 0.0803, 0.0933 / 0.0025, 0.0148 | Content hybrid ve content-only NDCG@10 (LFM, M4A 5s) | LFM, M4A rq3 |
| 0.2308 → 0.3170 | LFM RQ4 NDCG@10, δ=0.5 → δ=1.0 | LFM rq4 |
| 0.5002 → 0.0008 | LFM RQ4 DiscProp@10, δ=0.5 → δ=1.0 | LFM rq4 |
| 0.6084 / 0.6267 / 0.4723 | PersonalFreq NDCG@10 (LFM / YAM / M4A 5s) | rq4 |
| ≤ 0.0179 | PersonalFreq DiscProp@10 en yüksek (M4A 5s) | M4A rq4 |
| 0.0008 (LFM ALS-Log), 0.0003 (YAM), 0.0002 (M4A ALS-Raw) | Denetim #1 NDCG@10 std | LFM, YAM, M4A rq1 |
| 0.2690 / 0.3327 vs 0.2678 / 0.3061 | M4A (5s) Unconstrained vs δ=0.7 (NDCG@10 / DiscProp@10) | M4A rq4 |
| 12 deneme, 5 seed (LFM, YAM, M4A) | Protokol | `summary_table.md` + `val_selected_params.json` (`max_trials: 12`) |
| 3,595 / 3,471,884 (%0.10); 181; 18; 99.995%; 393,374 | LFM akustik non-finite / eksikliği | `docs/reports/verify_lfm_beyms.json` + `docs/reports/dataset_feature_inventory.json` |
| 9,232 (`trainval`) / 9,211 (`test_final` RQ4) / 9,154 (RQ1) | Yambda kullanıcı sayıları (Denetim #20) | `docs/reports/verify_yambda.json` + YAM `summary_table.md` |
| 19.22% (M4A tags); 2,074 / 2,074 (LFM beyms/ms) | Veri envanteri istatistikleri | `docs/reports/dataset_feature_inventory.json` |
| Δ AvgNormPop@10: -0.0149 (LFM, r=-0.783), -0.0025 (YAM, r=-0.999), -0.0034 (M4A, r=-0.671) | `full_hybrid` vs `ablation_base_cf_only` (`p_holm<0.001`) | V10 `significance_discovery.json` |

---

## 6. Açık Noktalar (ekip kararı gerekir)

1. ~~**3,595 ne demek?**~~ **Çözüldü:** `docs/reports/verify_lfm_beyms.json` ve `docs/reports/dataset_feature_inventory.json` ile doğrulandı — tam akustik dosyadaki `3,471,884` satırın `3,595`'i (`%0.10`) non-finite değer içerir (`400` satır kullanılamaz); aktif `trainval` kataloğunda (`393,374` öğe) `181` öğede kısmi NaN ve `18` kullanılamaz öğe vardır (`%99.995` kullanılabilir).
2. ~~**Music4All seed sayısı.**~~ **Çözüldü:** 5 seed (`[42, 123, 2026, 7, 999]`, `n_users=112,358`) tamamlandı (`docs/reports/t011_summaries/music4all_onion/summary_mean_std.json`); bu taslaktaki ve `v10_IEEE_REPORT.tex` içindeki tüm M4A sayıları 5-seed değerleriyle güncellendi.
3. **Music4All RQ2.** `id_information.tsv.bz2` final koşulara bağlanmadı; sanatçı tabanlı RQ2 alt grup analizi yalnızca LFM-BeyMS içindir, ancak v1.0 IV.D ablasyonu evrensel zevk profilini (`universal_mean_pop_pct_u`) üç veri setinin tamamında değerlendirmektedir.
4. ~~**β>0 kararı (#2).**~~ **Çözüldü:** `src/ablation.py` üç veri setinin tamamında `β=0.5` ile `full_hybrid` ve `ablation_no_entropy` (`β=0`) varyantlarını üretti (`docs/reports/v10_summaries/*/ablation_summary.json`).
5. **F-1 Başlık Değişikliği (`PENDING-DECISION`).** Bölüm 3.1'deki başlık değişikliği önerisi (`Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation`) ekip kararı beklemektedir (`PENDING-DECISION`). Onaylanana kadar `report/v10_IEEE_REPORT.tex` mevcut başlığı korur.
6. **RQ2 kapsamı (#9).** Daraltma (yalnızca LFM-BeyMS sanatçı alt grupları + 3 veri setinde evrensel zevk ablasyonu) uygulandı; yeni ALS alt grup koşusu V10 kapsamı dışındadır.
7. **Sayfa bütçesi.** Nihai PDF derlemesinde 8 sayfa / IV+V ≤ 3 sayfa sınırı sıkışırsa V.D kısa sürümüne (Bölüm 1.2) geçilebilir.
