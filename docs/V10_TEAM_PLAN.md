# I2RS 2627F Group A — v1.0 [beta] İş Bölümü ve Çakışmasız Çalışma Planı

> **Teslim Tarihi:** 22 Aralık 2026 Salı, **13:59** (`LAB-364`, tek `.zip`, ekip başına tek yükleme)  
> **Temel Kural:** Tüm rapor (**Başlık + Özet + Index Terms + Bölümler I–VI + CRediT + AI Usage + Kaynakça**) **≤ 8 sayfa**, **Bölüm VI ≤ 0.5 sayfa**.  
> **Altın Kural:** *"Introduction should promise what the results deliver, and no more."* v0.3 → v1.0 arası Bölüm I–V'te yapılan **her değişiklik** *(Bölüm / Ne değişti / Neden)* `report/v10_REVISION_LOG.md` içinde açıklanmalıdır.

---

## 1. Çakışmasız 3 Kişilik Sorumluluk Matrisi

| Üye (`GitHub`) | Ajan / Araç | Git Dalı (Branch) | Sadece Kendi Düzenlediği Dosyalar | Ana Çıktı |
| :--- | :--- | :--- | :--- | :--- |
| **Abdullah Avcı** (`Avci65`) | Antigravity + Codex CLI (`codex_cross_checker`) | `antigravity/v10-*` | `src/significance.py`, `src/ablation.py`, `src/evaluator.py`, `src/run_experiment.py`, `tests/test_*.py`, `report/v03_IEEE_REPORT_DRAFT.tex` → `v10`, `report/build_ieee_docx.py`, `report/generate_ieee_assets.py`, `report/I2RS_2627F_GroupA_v10_AI_LOG.md` | `IV.D` & `IV.E` altyapı kodu + birim testler + nihai `.tex`/`.docx` derleme + Codex denetimi + final `.zip` |
| **Merve Selçuk** (`mersell`) | Claude Code (yerel 3 veri seti) | `merve/v10-experiments` | **Yalnızca** `docs/reports/v10_summaries/` altındaki hafif JSON/MD özetler *(ham veri `.parquet`/`.tsv`/`.npz` ASLA eklenmez)* | `M4A` 5-seed tamamlanması (`[7, 999]`), gerçek `IV.D` ablasyon + `IV.E` kullanıcı bazlı anlamlılık/etki büyüklüğü JSON çıktıları |
| **Aslıgül Tercüman** (`asligultercuman`) | Kendi ajanı + Microsoft Word | `asligul/v10-writing-review` | `report/v10_SECTION_V_VI_DRAFT.md` (yeni çalışma dosyası), `report/v10_REVISION_LOG.md` (yeni v0.3→v1.0 log) | `V.D` (eksik-veri/MNAR & offline sınırlar), Final Başlık/Abstract/Index Terms, `VI. Conclusion` (≤0.5s), `v10_REVISION_LOG.md`, Word 8-sayfa son kontrolü |

---

## 2. Görev Listesi ve Bağımlılıklar

### A) Abdullah (`Avci65`) — **Hemen Başlar (16–17 Aralık kritik yol)**
1. **`V10-A1` (EN ÖNCELİKLİ — 16–17 Ara):**
   - `src/significance.py`: Kullanıcı bazlı eşleştirilmiş **Wilcoxon signed-rank** + **paired bootstrap (%95 GA)** + **Holm–Bonferroni** çoklu karşılaştırma düzeltmesi + **etki büyüklüğü** (rank-biserial $r$ ve paired Cohen's $d$) modülü + `tests/test_significance.py`.
   - `src/ablation.py`: Aynı kilitli protokolde **leave-one-out bileşen ablasyonu** (`Full` vs `-Taste (λ1=0)` vs `-Entropy (β=0)` vs `-Content (γ=0)` vs `-Repeat (δ=0)` vb. — veri setinin desteklediği bileşenlere göre) + `tests/test_ablation.py`.
   - `src/evaluator.py` / `src/run_experiment.py`: Mevcut 76 testi bozmadan hafif kullanıcı-bazlı skor/anlamlılık dışa aktarımı + Merve için tek komutluk `docs/MERVE_V10_RUN_GUIDE.md`.
   - `pytest -q tests/` + `codex_cross_checker` → `main`'e merge & push.
2. **`V10-A2` (19–20 Ara — Merve & Aslıgül çıktıları gelince):**
   - `IV.D (Ablation)` ve `IV.E (Significance)` tablolarını/metnini + Aslıgül'ün onaylı Bölüm V.D / VI / Abstract / Index Terms metnini `.tex` ve `build_ieee_docx.py` içine işlemek; I–III'ten yer açarak **toplam ≤ 8 sayfa, VI ≤ 0.5 sayfa** bütçesini korumak.
3. **`V10-A3` (21 Ara):** `codex_cross_checker` ile tüm sayısal/istatistiksel/kaynakça çapraz denetimi.
4. **`V10-A4` (21–22 Ara):** `report/I2RS_2627F_GroupA_v10_AI_LOG.md` güncellemesi + tek `.zip` teslim paketi (`I2RS_2627F_GroupA_v10_Submission.zip`).

### B) Merve (`mersell`) — **17–19 Aralık (`V10-A1` push edildikten hemen sonra)**
1. **`V10-M1` (17–18 Ara):**
   - `Music4All-Onion` kalan 2 seed (`[7, 999]`) koşulup 5-seed (`[42, 123, 2026, 7, 999]`) özetleri tamamlanacak.
   - Bilgisayarda `id_information.tsv.bz2` varsa `Music4All-Onion` RQ2 de koşulacak; yoksa veri kısıtı JSON manifestte açıkça kaydedilecek.
2. **`V10-M2` (18–19 Ara):**
   - Abdullah'ın `V10-A1` ile ekleyeceği `docs/MERVE_V10_RUN_GUIDE.md` komutlarıyla:
     - **Ablasyon (`IV.D`):** `LFM-BeyMS` (ve `Music4All-Onion`) üzerinde bileşenlerin tek tek çıkarıldığı leave-one-out ablasyon koşuları.
     - **Anlamlılık (`IV.E`):** 3 veri setinde kritik model çiftleri için kullanıcı bazlı Wilcoxon + Holm–Bonferroni + etki büyüklüğü JSON çıktıları.
3. **`V10-M3` (19 Ara):** Yalnızca hafif JSON/MD özetleri `docs/reports/v10_summaries/` altında `merve/v10-experiments` dalına commit & push etmek (`configs/experiment_v03.yaml` değiştirilmez, 0 `NaN`/`Inf`).

### C) Aslıgül (`asligultercuman`) — **Hemen Başlar (17–21 Aralık, Merve'yi beklemez)**
1. **`V10-S1` (17–18 Ara — HEMEN):** `report/v10_SECTION_V_VI_DRAFT.md` içinde şunları hazırla:
   - **Bölüm V.D (Limitations & Threats to Validity):**
     - **Eksik-veri varsayımı (missing-data / MNAR):** Implicit dinleme verisinde "dinlenmemiş = beğenilmemiş" değildir; `LFM-BeyMS` akustik eksik satırları (`3,595` ham / aktif katalogda `>99.995%` kullanılabilir) ve `Music4All-Onion` sanatçı dosyası eksikliğinin sonuçlara etkisi.
     - **Offline sonuçların sınırı:** Çevrimdışı `NDCG@10` / `Recall@10` / `AvgNormPop@10` artışının gerçek kullanıcı memnuniyeti, dinleme süresi veya uzun vadeli keşif davranışını neden tek başına garanti etmediği.
   - **Giriş–Sonuç Tutarlılık Denetimi:** Mevcut raporda (`report/v03_IEEE_REPORT_DRAFT.tex`) Giriş bölümünün vaat edip sonuçta kanıtlanmayan ifadeleri (ör. değerlendirilmeyen `KB`/demo vaatleri) tek tek işaretle.
2. **`V10-S2` (18–19 Ara):** Aynı dosyada:
   - **Final Title, Abstract ve IEEE Index Terms** önerisi (Abstract tek başına ayakta durmalı: problem + yaklaşım + veri + sayılar + sonuç).
   - **Bölüm VI (Conclusion, kesin ≤ 0.5 sayfa):** RQ1–RQ4'e kanıtlı cevaplar + bulgulardan doğan Future Work.
3. **`V10-S3` (19–20 Ara — Merve'nin sayıları gelince):**
   - Bölüm V'te *"v0.3 ön sonuç yorumu nihai sonuçlarla hâlâ geçerli mi, değişen yer varsa neden değişti?"* paragrafını güncelle.
   - `report/v10_REVISION_LOG.md` dosyasını doldur (v0.3 → v1.0 Bölüm I–V'teki **her değişiklik**: *Bölüm / Ne değişti / Neden*).
4. **`V10-S4` (21 Ara):** Derlenen final Word dosyasını Microsoft Word'de açıp görsel düzen, **toplam ≤ 8 sayfa**, **Bölüm VI ≤ 0.5 sayfa**, kaynakça ve uçtan uca hikâye akışı son kontrolünü yap.

---

## 3. Ortak Kurallar (Tüm Ajanlar İçin Zorunlu)
1. **Doğrudan `main`'e commit/push yok:** Herkes kendi dalında (`antigravity/v10-*`, `merve/v10-experiments`, `asligul/v10-writing-review`) çalışır.
2. **Kilitli ayar değiştirilmez:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) değiştirilmez; v1.0'da ek parametre gerekirse ayrı blok/dosya ile belgelenir ve `v10_REVISION_LOG.md`'ye yazılır.
3. **Sıfır uydurma sayı:** Tüm metrik, p-değeri ve etki büyüklükleri yalnızca `docs/reports/` altındaki gerçek JSON çıktılarından alınır.
4. **Ham veri yasağı:** `.parquet`, `.tsv`, `.csv`, `.bz2`, `.npz` ham/büyük dosyalar repoya asla eklenmez.

---

## 4. Ajanlara Doğrudan Verilecek Hazır Promptlar

### Merve'nin Ajanı (Claude Code) İçin Prompt
> Repoyu `git fetch origin` ile güncelle ve `origin/main` üzerindeki `docs/V10_TEAM_PLAN.md` dosyasını oku. Ben **Merve (`mersell`)** rolündeyim. `merve/v10-experiments` dalını `origin/main`'den aç. Önce `Music4All-Onion` için yerel diskte `id_information.tsv.bz2` olup olmadığını ve kalan `[7, 999]` seed koşularının ne kadar süreceğini kontrol et. Abdullah `V10-A1` (`src/ablation.py`, `src/significance.py`, `docs/MERVE_V10_RUN_GUIDE.md`) kodlarını `main`'e push ettiğinde `git pull` yapıp `V10-M1` ve `V10-M2` koşularını çalıştıracağız. Yalnızca `docs/reports/v10_summaries/` altındaki hafif JSON/MD özetleri commit edeceğiz; ham veri veya kod dosyası değiştirmeyeceğiz.

### Aslıgül'ün Ajanı İçin Prompt
> Repoyu `git fetch origin` ile güncelle ve `origin/main` üzerindeki `docs/V10_TEAM_PLAN.md` ile `report/v03_IEEE_REPORT_DRAFT.tex` dosyalarını oku. Ben **Aslıgül (`asligultercuman`)** rolündeyim. `asligul/v10-writing-review` dalını `origin/main`'den aç. Başka hiçbir `.tex`/`.py` dosyasına dokunmadan yalnızca `report/v10_SECTION_V_VI_DRAFT.md` ve `report/v10_REVISION_LOG.md` dosyalarını oluşturup `V10-S1` ve `V10-S2` görevlerini yapalım: (1) Bölüm V.D eksik-veri (MNAR + LFM akustik + M4A sanatçı dosyası) ve offline değerlendirme sınırları, (2) Giriş–Sonuç tutarlılık kontrolü, (3) Final Başlık/Abstract/Index Terms ve ≤0.5 sayfa Bölüm VI taslağı. Hiçbir yeni deney sayısı uydurma; yalnızca `docs/reports/t011_summaries/` ve mevcut rapordaki doğrulanmış sayıları kullan.

---

## 5. Günlük Zaman Çizelgesi (16 – 22 Aralık 2026)

| Tarih | Abdullah (`Avci65`) | Merve (`mersell`) | Aslıgül (`asligultercuman`) |
| :--- | :--- | :--- | :--- |
| **16–17 Ara (Çar–Per)** | `V10-A1`: `significance.py` + `ablation.py` + testler → `main` push | Ortam & `M4A` `[7,999]` hazırlığı → `V10-M1` başlar | `V10-S1`: `V.D` (MNAR + offline sınırlar) + Giriş–Sonuç kontrolü |
| **18–19 Ara (Cum–Cmt)** | `V10-A1` destek + grafik/tablo şablonları | `V10-M1` & `V10-M2`: Ablasyon + Anlamlılık koşuları → `merve/v10-experiments` push | `V10-S2`: Final Başlık/Abstract/Index Terms + `VI. Conclusion` taslağı |
| **20 Ara (Paz)** | `V10-A2`: `IV.D` + `IV.E` + Aslıgül metinlerini `.tex`/`.docx`'e işleme + 8-sayfa sıkılaştırma | Çıktı kontrolü & eksik sayı doğrulaması | `V10-S3`: Nihai sonuçlara göre Bölüm V güncelleme + `v10_REVISION_LOG.md` |
| **21 Ara (Pzt)** | `V10-A3`: `codex_cross_checker` tam denetim + `v10_AI_LOG.md` | Son sayısal onay | `V10-S4`: Microsoft Word'de 8-sayfa / VI ≤0.5s / görsel son kontrol |
| **22 Ara (Salı 13:59)** | `V10-A4`: Tek `.zip` teslim paketi kontrolü & yükleme | Yükleme teyidi | Yükleme teyidi |
