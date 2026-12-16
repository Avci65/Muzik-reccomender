# v10_SECTION_V_VI_DRAFT.md — V10-S1 & V10-S2 çalışma taslağı

> **Sahip:** Aslıgül Tercüman (`asligultercuman`) · **Dal:** `asligul/v10-writing-review` · **Görevler:** `V10-S1`, `V10-S2`
> **Taban:** `report/v03_IEEE_REPORT_DRAFT.tex` (v0.3) + `docs/reports/t011_summaries/` (LFM-BeyMS, Music4All-Onion, Yambda-50M `summary_table.md` ve `val_selected_params.json`)
> **Kural:** Yeni deney sayısı yoktur. Her sayı Bölüm 5'teki izlenebilirlik tablosunda kaynağıyla listelidir. Henüz var olmayan sonuçlar (IV.D ablasyon, IV.E anlamlılık, Music4All `[7, 999]` seed'leri) `[[TODO-S3: ...]]` işaretidir; uydurma değer konmamıştır.
> **Dil:** Makaleye girecek metinler İngilizce, ekip notları Türkçedir. Metinler `.tex`'e Abdullah (`V10-A2`) tarafından işlenecektir; bu dosya `.tex`'e dokunmaz.

---

## 1. V10-S1 — Bölüm V.D (Limitations & Threats to Validity)

### 1.1 Tam sürüm (485 kelime)

**D. Limitations and Threats to Validity**

*Missing data and the unobserved-equals-negative assumption.* Our data are implicit logs in which $r_{ui}=0$ means only that a play was not observed, not that the track was disliked. Whether a track is unplayed depends on what the platform exposed, on catalog availability, and on the listener's own taste, so the missingness is plausibly missing-not-at-random (MNAR). ALS treats every unobserved pair as a low-confidence negative ($p_{ui}=0$, $c_{ui}=1$), and the evaluator counts only held-out plays as relevant, so relevant but never-exposed tracks are scored as misses. Our metrics therefore measure agreement with future logged plays, not preference. We did not model exposure (e.g., with propensity weighting), so absolute scores may favor familiar and popular items, and method rankings could change under an exposure-aware protocol.

Feature missingness is small but not zero. On LFM-BeyMS, the acoustic file is incomplete (3,595 rows in the full file); in the active catalog 181 items have partially missing values and 18 are unusable, leaving 99.995% of the 393,374 items usable. RQ3 imputes partial gaps with the fit-only mean (when the missing ratio is below 0.5) and falls back to CF scores for missing content, so the affected items are few; however, we did not test whether they are missing at random or measure their share of plays. On Music4All-Onion, the artist file \texttt{id\_information.tsv.bz2} was not linked to our runs, so $\tau_u$ and $H_u$ could not be computed and RQ2 was evaluated on LFM-BeyMS only; the tag TF-IDF block is missing for 19.22% of items and was excluded from RQ3. Taste conclusions therefore rest on one Last.fm-derived corpus whose 4,148 users are split evenly into 2,074 mainstream and 2,074 beyond-mainstream listeners. [[IF V10-M1 RAN RQ2 ON M4A: replace the artist-file sentence with the result or with the data-constraint note recorded in Merve's manifest]]

*Limits of offline evaluation.* NDCG@10, Recall@10, and AvgNormPop@10 are computed against logged future plays, which may themselves have been shaped by the platform's interface and recommenders. They do not capture satisfaction, listening duration (we use play events only, without completion or reactions), or long-term discovery, so a higher offline score does not guarantee that a user is better served. Our own results show this: in RQ4, NDCG@10 increases with every step of $\delta$ (0.2308 to 0.3170 from $\delta=0.5$ to $\delta=1.0$ on LFM-BeyMS), consistent with held-out plays being dominated by repeats (PersonalFreq reaches 0.4723--0.6267), yet DiscProp@10 falls from 0.5002 to 0.0008, so the accuracy-optimal list almost never introduces a new track. Likewise, the AvgNormPop@10 reduction from taste-aware reranking (0.7452 to 0.7273) is a list-level proxy, and we have no evidence that listeners perceive these lists as more relevant or diverse. We ran no user study or online test.

*Other threats.* Time cutoffs are per user rather than global; LFM-BeyMS warm-start pruning removed 16.5% of \texttt{test\_final} rows, so results apply to warm users and items; Music4All-Onion and LFM-BeyMS share Last.fm lineage, so agreement between them is sampling-period replication rather than independent confirmation; and reported standard deviations reflect seed variation only (deterministic baselines show 0.0000) and not user sampling. [[TODO-S3: replace the last clause with the IV.E significance statement (Wilcoxon + Holm-Bonferroni, effect sizes)]]

### 1.2 Kısa sürüm (160 kelime) — sayfa bütçesi taşarsa

**D. Limitations and Threats to Validity.** Implicit logs record plays, not dislikes: an unplayed track may simply never have been exposed, so missingness is plausibly MNAR. ALS treats unobserved pairs as low-confidence negatives and the evaluator counts only held-out plays as relevant, so our metrics measure agreement with logged future behavior, not preference, and we did not model exposure. Feature gaps are small: on LFM-BeyMS, 181 active items have partial acoustic NaNs and 18 are unusable (99.995% usable); on Music4All-Onion the artist file was not linked, so $\tau_u$ and $H_u$ and hence RQ2 are available on LFM-BeyMS only, and the tag block (19.22% missing) was excluded from RQ3. Offline NDCG@10, Recall@10, and AvgNormPop@10 do not capture satisfaction, listening duration, or long-term discovery; in RQ4, NDCG@10 rises with $\delta$ (0.2308 to 0.3170 on LFM-BeyMS) while DiscProp@10 falls from 0.5002 to 0.0008. Further threats: per-user time cutoffs, 16.5% \texttt{test\_final} pruning on LFM-BeyMS, shared Last.fm lineage of two corpora, and seed-only standard deviations. [[TODO-S3: significance clause]]

> **Sayfa notu:** Tam sürüm iki sütunlu IEEE düzeninde yaklaşık 0,4–0,5 sayfa tutar. `V10-A2` sırasında 8 sayfa sınırı sıkışırsa kısa sürüme geçilmelidir. İkisi de aynı iddiaları taşır, kısa olan örnekleri azaltır.

---

## 2. V10-S1 — Giriş–Sonuç Tutarlılık Denetimi

Ölçüt (Altın Kural): *Giriş, sonuçların vaat ettiğini söylemeli, fazlasını değil.* Satır numaraları `v03_IEEE_REPORT_DRAFT.tex` içindir (482 satır). Önem: **Y** = yüksek (hatalı veya kanıtsız iddia), **O** = orta (vaat/sonuç uyumsuzluğu), **D** = düşük (üslup/hedge).

| # | Satır | Metindeki ifade | Durum | Kanıt | Öneri | Önem |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | 37 (Abstract) | "NDCG@10/Recall@10 std ≤ 0.0002" (tüm veri setleri için) | **Yanlış** | NDCG@10 std: LFM-BeyMS en çok 0.0008 (ALS-Log), Yambda 0.0003, Music4All 0.0002. Recall@10 std en çok 0.0002. | Cümleyi çıkar. Gerekirse "Recall@10 std ≤ 0.0002; NDCG@10 std ≤ 0.0008" yaz. Yeni Abstract'ta çıkarıldı. | Y |
| 2 | 37 (Abstract) | "universal taste, β>0, KB, weighted engine are implemented with evaluation deferred to v1.0" | **Vaat var, sonuç yok.** Nihai raporun kendisi v1.0'dır, "v1.0'a ertelendi" diyemez. | Bu dört bileşen için hiçbir sonuç tablosu yok. `V10_TEAM_PLAN` ablasyonu yalnızca `-Entropy (β=0)` ile β>0'ı kapsayabilir. | Abstract'tan çıkar. β>0 yalnızca Abdullah'ın IV.D ablasyonu sayı üretirse kalsın. Universal taste, KB ve weighted engine tek cümleyle V.D'ye ya da hiç. | Y |
| 3 | 37 (Abstract) | Yalnızca "ALS-Log, ALS-Raw'u geçer" öne çıkarılıyor | **Eksik çerçeve** | ItemKNN, 3 veri setinin hepsinde en yüksek Recall@10, LFM-BeyMS'te en yüksek NDCG@10 (0.0880). | Yeni Abstract ve Conclusion'da ItemKNN açıkça var. | O |
| 4 | 37, 434 | "smooth accuracy–novelty Pareto frontiers across all three corpora" | **Abartılı (Music4All)** | Music4All'da Unconstrained (NDCG 0.2687; DiscProp 0.3328), δ=0.7'yi (0.2675; 0.3061) iki metrikte de domine ediyor. LFM ve Yambda'da domine eden yok. NDCG@10, 3 veri setinde δ ile monoton artıyor (doğrulandı). | "Monoton bir doğruluk–yenilik ödünleşimi" yaz. Pareto kelimesini kullanacaksan Music4All istisnasını belirt. Yeni metinde "monotonically" kullanıldı. | O |
| 5 | 41 (Keywords) | "knowledge base", "hybrid recommender", "taste diversity" | **Kanıtsız anahtar sözcük** | KB değerlendirilmedi. Weighted hybrid engine değerlendirilmedi. H_u yalnızca alt grup katmanlaması için kullanıldı. | "knowledge base" çıkar. "hybrid recommender" yerine "content-based filtering". Yeni liste Bölüm 3.3'te. | O |
| 6 | 48 (Giriş) | "…hurting beyond-mainstream listeners" | **Atıfsız, sonuçla desteklenmiyor** | Giriş'te atıf yok (Kowald yalnızca Bölüm II'de). Fig. 2 yalnızca Popularity ile karşılaştırıyor, ALS alt grup sonucu yok (Bölüm V "cannot tell" diyor). | `\cite{kowald2021}` ekle veya "prior work reports" diye çerçevele. | O |
| 7 | 48 (Giriş) | "equating unplayed tracks with dislike" | Motivasyon, test edilmiyor | MNAR varsayımı hiçbir yerde tartışılmıyordu. | V.D'nin ilk paragrafı bunu karşılıyor. Girişe "(see Section V-D)" yönlendirmesi eklenebilir. | D |
| 8 | 50 | "as a comparative architectural study" | **Uyumsuz etiket** | Mimari karşılaştırma yok. Karşılaştırılan şey ağırlıklandırma, yeniden sıralama, içerik ve tekrar kotası. | "comparative empirical study". | D |
| 9 | 55 (RQ2) | "…across user groups defined by diversity (H_u) and mainstreaminess (τ_u)" | **Kısmen yanıtlı** | Yalnızca LFM-BeyMS. Tablo ve yorum τ_u üzerinden. H_u tertilleri yalnızca Fig. 2'de. Karşılaştırma Popularity'ye karşı, ALS alt grubu yok. | RQ2'yi daralt: "On LFM-BeyMS, how does taste-aware reranking affect accuracy and popularity, and how does accuracy differ across τ_u groups?" ALS alt grubu eklenecekse yeni koşu gerekir ve V10 planında yok. | Y |
| 10 | 56 (RQ3) | "…how consistent are the findings across datasets?" | **Zayıf vaat** | İçerik özelliği yalnızca LFM-BeyMS ve Music4All'da var. Yambda'da yok. | "across the two datasets with content features". | O |
| 11 | 62 (Katkı 1) | "3 seeds Music4All-Onion, [7, 999] in v1.0" | Güncellenecek | Merve `V10-M1`'i bitirirse 5 seed olur. | `V10-M1` sonucuna göre yaz. 3 seed kalırsa kısıt olarak belirt. | O |
| 12 | 63–65 (Katkı 2–4) | Her biri "…implemented with evaluation deferred to v1.0" ile bitiyor (universal taste/β>0, KB, weighted engine) | **Kanıtsız katkı** | Hiçbirinin sonucu yok. | Katkı listesinden çıkar. Katkılar yalnızca ölçülenler olsun: protokol, RQ1 karşılaştırması, taste-aware reranking, content hybrid, δ-quota, IV.D/IV.E (gelirse). | Y |
| 13 | 68 | "Section V discusses findings, threats to validity, and the v1.0 roadmap" | Güncellenecek | IV.D ve IV.E eklenecek. Roadmap bölümü kalkacak. | Yol haritası cümlesini V.D (limitations) ve VI (future work) olarak güncelle. | O |
| 14 | 87, 101, 103, 107 (Tablo I) | "(KB v1.0)", "univ./β>0 v1.0", "+KB impl., v1.0", "eval. deferred to v1.0" | **Kanıtsız yetenek** | "Content/KB" sütununda KB için ✓ var. | Sütunu "Content" yap. "deferred" ifadelerini sil. | Y |
| 15 | 165, 177, 260, 289, 319, 386 | "Deferred to v1.0", "In v0.3, only β=0…", "(v) Knowledge Base and Weighted Hybrid Engine (v1.0)… Neither module was run", "no demo was built" | **Sürüm dili bayat** | v1.0 teslimde bunlar kendi kendini yalanlıyor. Bölüm III.D(v) ve Fig. 1'deki KB ve Engine kutuları değerlendirilmemiş bileşenlere yer harcıyor. | III.D(v) → tek cümlelik "implemented, not evaluated" ya da sil. Fig. 1'de kutuları kaldır veya kesikli çiz. 8 sayfa bütçesine katkısı olur. | Y |
| 16 | 405, 422–430 | "Discussion and v1.0 Roadmap", 4 maddelik roadmap | Güncellenecek | Madde 4 (anlamlılık) → IV.E. Madde 2 (ablasyon) → IV.D. Madde 1 → `V10-M1`. Madde 3 (KB, engine, demo) → ya kalkar ya Future Work. | Başlık "Discussion". V.D bu dosyadaki metinle. Roadmap kaldırılır, kalan maddeler VI Future Work'e. | Y |
| 17 | 423 | "no significance tests were run in v0.3" | Güncellenecek | IV.E gelince doğru değil. | IV.E sonuçlarına göre yeniden yaz. Bölüm V'teki "outperforms" ifadeleri anlamlılığa bağlanmalı. | O |
| 18 | 434 | Conclusion: "3 seeds in v0.3", sonunda `% TEAM TO REVIEW`, Future Work yok | Yenilenecek | — | Bölüm 4'teki Conclusion ile değiştir. `% TEAM TO REVIEW` işareti silinir. | O |
| 19 | ~410–414 | "raw counts let a few heavily repeated tracks dominate…", "content appears to act mainly as a tie-breaker", "item co-occurrence suits catalogs where users return…" | Mekanizma yorumu, doğrudan kanıtı yok | İfadeler zaten "suggesting/appears" ile hedge'li. | Hedge kalsın. IV.D'de `-Content (γ=0)` sonucu gelirse tie-breaker yorumu doğrulanabilir. | D |
| 20 | Tablo II başlığı | "Dataset Statistics … (Reported v0.2)" | Doğrulanamadı | Tablo II'deki Yambda 9,232 kullanıcı ile RQ4 `N_users` 9,211 farklı (aktif eval kullanıcı tanımı, büyük olasılıkla tutarlı). Kaynak JSON elimde değil. | Abdullah, `docs/reports/` altındaki split doğrulama JSON'larıyla kontrol etsin. | D |

**Ayrıca doğrulandı (tutarlı):** Abstract ve Conclusion'daki RQ1 NDCG@10 değerleri, ItemKNN iddiaları, RQ2 popülerlik düşüşü (0.7452 → 0.7273), RQ3 hibrit eşleşmesi ve RQ4 monotonluğu özet tablolarla uyuşuyor.

---

## 3. V10-S2 — Final Başlık, Abstract, Index Terms

### 3.1 Başlık önerisi

**Önerilen:** Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation

Neden: "Taste-Aware Hybrid" başlığı, yalnızca LFM-BeyMS'te ve kısmen değerlendirilen iki bileşeni öne çıkarıyordu (içerik hibriti CF'yi geçmiyor). Yeni başlık, gerçekten ölçülen dört etkeni sıralıyor.

Alternatifler:
- Beyond Listening Counts: A Multi-Dataset Offline Study of Frequency Weighting, Taste-Aware Reranking, and Repeat Consumption in Music Recommendation
- Listening Counts, Taste, Content, and Repeats: A Leakage-Free Comparison on Three Music Listening Corpora

### 3.2 Abstract (204 kelime, `[[TODO]]` hariç)

Implicit music logs record play counts instead of ratings, so it is unclear how listening frequency, taste, audio content, and repeat consumption should be combined in a recommender. We compare these factors on Music4All-Onion, LFM-BeyMS, and Yambda-50M under one leakage-free protocol: train-only 5-core filtering, per-user temporal splits, full-catalog ranking, and a fixed 12-trial tuning budget (5 test seeds for LFM-BeyMS and Yambda-50M, 3 for Music4All-Onion). Four research questions are studied: play-count weighting in implicit ALS (RQ1), mainstreaminess-aware popularity reranking on LFM-BeyMS (RQ2), block-normalized acoustic and genre content features (RQ3), and a repeat-versus-discovery quota (RQ4). Logarithmic ALS beats raw-count ALS in NDCG@10 on all three datasets (0.0807 vs. 0.0785, 0.1419 vs. 0.1372, 0.0932 vs. 0.0919), but is within one standard deviation of binary ALS on LFM-BeyMS and only marginally above it on Yambda-50M; among the RQ1 models, ItemKNN attains the highest Recall@10 on every dataset and the highest NDCG@10 on LFM-BeyMS (0.0880). Taste-aware reranking lowers average normalized popularity on LFM-BeyMS (0.7452 to 0.7273) without an NDCG@10 loss, content hybrids match but do not exceed collaborative filtering, and raising the repeat quota from 0.5 to 1.0 lifts NDCG@10 on LFM-BeyMS from 0.2308 to 0.3170 while discovery proportion falls from 0.5002 to 0.0008. [[TODO-S3: one sentence with the IV.D ablation / IV.E significance results once Merve's JSONs arrive]] All results are offline.

**Neden tek başına ayakta durur:** problem, yaklaşım, üç veri seti, protokol, seed sayıları, dört RQ'nun sayılı sonuçları ve "offline" sınırı tek paragrafta. `[[TODO-S3]]` cümlesi (IV.D/IV.E) dolunca kelime sayısı yaklaşık 230'a çıkar.

### 3.3 IEEE Index Terms

beyond-accuracy evaluation, collaborative filtering, content-based filtering, implicit feedback, mainstreaminess, music recommendation, popularity bias, repeat consumption.

IEEE geleneğine uygun olarak alfabetik. "knowledge base" ve "hybrid recommender" çıkarıldı (bkz. denetim #5).

---

## 4. V10-S2 — Bölüm VI. Conclusion (253 kelime, hedef ≤ 0,5 sayfa)

This study compared frequency weighting, taste-aware reranking, content-enhanced collaborative filtering, and repeat-versus-discovery control on LFM-BeyMS, Yambda-50M, and Music4All-Onion under one leakage-free, full-catalog protocol.

**RQ1.** Logarithmic weighting beat raw counts in NDCG@10 on all three datasets (0.0807, 0.1419, 0.0932), yet binary ALS is within one standard deviation on LFM-BeyMS (0.0806) and close on Yambda-50M (0.1416), so most of the signal lies in whether a track was played. ItemKNN led Recall@10 everywhere and NDCG@10 on LFM-BeyMS (0.0880). **RQ2.** On LFM-BeyMS, taste-aware reranking cut average normalized popularity from 0.7452 to 0.7273 with no NDCG@10 loss (0.0810 vs. 0.0806). **RQ3.** Content hybrids matched collaborative filtering (0.0803 vs. 0.0806 on LFM-BeyMS; 0.0932 vs. 0.0932 on Music4All-Onion), while content alone was weak (0.0025 and 0.0148), so in our setting content adds little accuracy on warm catalogs. **RQ4.** NDCG@10 rose monotonically with the repeat quota on every dataset, and the pure-repeat PersonalFreq baseline reached 0.6084, 0.6267, and 0.4723, but only by almost never recommending new tracks (DiscProp@10 at most 0.0179); offline accuracy alone therefore favors familiarity. [[TODO-S3: one sentence on ablation / significance]] All findings are offline, and taste results rest on a single corpus (Section V-D).

**Future work** follows from these findings: (i) combine ItemKNN and ALS, since ItemKNN leads Recall@10 while ALS-Log leads NDCG@10 on two datasets; (ii) report ALS subgroup results to test whether reranking narrows the gap between low- and high-mainstream listeners; (iii) learn a per-user repeat quota, because the best global quota maximizes accuracy but removes discovery; and (iv) move to exposure-aware or online evaluation with richer signals such as listening completion.

**Sayfa tahmini:** 253 kelime ≈ iki sütunlu IEEE'de yaklaşık 0,3 sayfa. Future Work, her biri bir bulguya bağlı 4 maddedir: (i) ItemKNN–ALS metrik ayrışması, (ii) ALS alt grup sonucu eksikliği, (iii) δ'nın global olması ve keşfi yok etmesi, (iv) offline sınırı.

---

## 5. Sayı İzlenebilirliği (kaynak → metin)

Kaynak kısaltmaları: **LFM** = `summary_table.md` + `val_selected_params.json` (lfm_beyms). **M4A** = `summary_table (1).md` + `val_selected_params (1).json` (music4all_onion). **YAM** = `summary_table (2).md` + `val_selected_params (2).json` (yambda). **TEX** = `v03_IEEE_REPORT_DRAFT.tex`.

| Sayı | Anlamı | Kaynak |
| :-- | :-- | :-- |
| 0.0807 / 0.0785 | LFM ALS-Log / ALS-Raw NDCG@10 | LFM rq1 |
| 0.1419 / 0.1372 | YAM ALS-Log / ALS-Raw NDCG@10 | YAM rq1 |
| 0.0932 / 0.0919 | M4A ALS-Log / ALS-Raw NDCG@10 | M4A rq1 |
| 0.0806, 0.1416 | LFM, YAM ALS-Binary NDCG@10 | LFM, YAM rq1 |
| 0.0880 | LFM ItemKNN NDCG@10 | LFM rq1 |
| 0.7452 → 0.7273 | LFM AvgNormPop@10: ALS-Binary → Taste-Aware | LFM rq1, rq2 |
| 0.0810 | LFM Taste-Aware NDCG@10 (std 0.0006) | LFM rq2 |
| λ1* = 0.2 (LFM), γ* = 0.2 (LFM), γ* = 0.1 (M4A) | Doğrulama seçimleri | `val_selected_params` |
| 0.0803, 0.0932 / 0.0025, 0.0148 | Content hybrid ve content-only NDCG@10 (LFM, M4A) | LFM, M4A rq3 |
| 0.2308 → 0.3170 | LFM RQ4 NDCG@10, δ=0.5 → δ=1.0 | LFM rq4 |
| 0.5002 → 0.0008 | LFM RQ4 DiscProp@10, δ=0.5 → δ=1.0 | LFM rq4 |
| 0.6084 / 0.6267 / 0.4723 | PersonalFreq NDCG@10 (LFM / YAM / M4A) | rq4 |
| ≤ 0.0179 | PersonalFreq DiscProp@10 en yüksek (M4A) | M4A rq4 |
| 0.0008 (std LFM ALS-Log NDCG@10), 0.0003 (YAM) | Denetim #1 | LFM, YAM rq1 |
| 0.2687 / 0.3328 vs 0.2675 / 0.3061 | M4A Unconstrained vs δ=0.7 (NDCG@10 / DiscProp@10) | M4A rq4 |
| 12 deneme, 5 seed (LFM, YAM), 3 seed (M4A) | Protokol | summary tabloları + `val_selected_params` (`max_trials: 12`) |
| 3,595; 181; 18; 99.995%; 393,374 | LFM akustik eksikliği | **Yalnızca TEX** (Tablo IV.F: `dataset_feature_inventory.json`'dan alıntı olduğu belirtilmiş) |
| 19.22% (M4A tags); 16.5% (LFM `test_final` budama); 2,074 / 2,074 | Veri/split istatistikleri | **Yalnızca TEX** |

---

## 6. Açık Noktalar (ekip kararı gerekir)

1. **3,595 ne demek?** TEX'te "181 partial-NaN, 18 unusable (3,595 full-file)" yazıyor. Metinde "3,595 rows in the full file" dedim. Abdullah, `dataset_feature_inventory.json` ile bu cümleyi doğrulasın. Bu ve diğer "Yalnızca TEX" sayıları için kaynak JSON'a erişemedim.
2. **Music4All seed sayısı.** Merve `[7, 999]`'u bitirirse Abstract ve Conclusion'daki tüm M4A sayıları (0.0932, 0.0919, 0.0932, 0.0148, 0.4723, 0.0179) yeniden doğrulanmalı. Metinler şimdilik 3 seed'e göre.
3. **Music4All RQ2.** Merve `id_information.tsv.bz2`'yi bulursa V.D'deki `[[IF V10-M1 RAN RQ2…]]` cümlesi ve RQ2 daraltması (#9) değişir.
4. **β>0 kararı (#2).** Abdullah'ın ablasyonu `-Entropy (β=0)`'ı gerçekten koşuyorsa β>0 Abstract'a girebilir. Koşmuyorsa girmez.
5. **RQ2 kapsamı (#9).** Daraltma mı, ALS alt grup koşusu mu? İkincisi yeni deney demek, V10 planında yok. Önerim daraltma.
6. **Sayfa bütçesi.** V.D tam sürümü sığmazsa kısa sürüm. KB/Engine bölümü ve Fig. 1 kutuları kalkarsa yer açılır (#15).
