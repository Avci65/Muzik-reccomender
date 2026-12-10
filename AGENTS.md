# Ortak Çalışma Protokolü (AGENTS.md)

Bu dosya, **Kullanıcı**, ekip üyeleri ve GitHub reposu üzerinden çalışan tüm AI ajanları (**Antigravity**, **Codex / GPT**, **Claude Code**, **Cursor**, **Gemini CLI** vb.) için ortak geliştirme sürecinin temel kurallarını tanımlar.

## Roller
- **Kullanıcı (Proje Lideri):** Hedefleri belirler, mimari ve akademik kararları onaylar ve turları yönlendirir.
- **Antigravity (AI Ajan 1):** Planlama, kod geliştirme, test, protokol doğrulama ve devir süreçlerinden sorumludur.
- **Codex / GPT (AI Ajan 2):** Planlama, kod geliştirme, inceleme, test ve devir süreçlerinden sorumludur.
- **Ekip Üyeleri ve Diğer AI Ajanları (Claude Code, Cursor, Gemini CLI vb.):** Aynı akademik kurallar, branch politikası ve 9 alanlı devir protokolüne uyarak geliştirme, inceleme ve deney desteği sağlar.

## Akademik ve Proje Kuralları (I2RS Group A)
Bu kurallar bağlayıcıdır:
1. **Harici Ekip Kaynakları STRICTLY READ-ONLY:**
   - Takım reposu (`https://github.com/mersell/RecommenderSystem`, `MERVE` branch'i) ve Google Drive/Docs belgeleri **yalnızca salt-okunurdur (READ-ONLY)**.
   - Bu kaynaklara asla commit, push, yorum, PR, issue veya dosya/belge değişikliği yapılmaz.
2. **Veri ve Gizlilik Disiplini:**
   - Ham veri setleri, özel kullanıcı dinleme geçmişleri, Google Docs düzenleme linkleri, kimlik bilgileri veya büyük model/veri dosyaları bu repoya (`Avci65/Muzik-reccomender`) eklenmez.
3. **Bilimsel Dürüstlük ve Kaynak Doğrulama:**
   - Deney sonucu, veri istatistiği veya literatür/DOI referansı uydurulmaz.
   - Tüm belgelerde ve devir notlarında şu dört durum açıkça ayrılır:
     - `öneri` (henüz uygulanmamış plan/tasarım)
     - `uygulanmış kod` (repoda mevcut kod)
     - `bildirilen test` (önceki rapor/sohbette bildirilen ama henüz yeniden çalıştırılmamış sonuç)
     - `bağımsız doğrulama` (mevcut oturumda doğrudan çalıştırılıp doğrulanan sonuç)
   - Öğrencilerin bilimsel yorum ve tartışmaları onların yerine üretilmez; kod, doğrulama, protokol kilitleme ve tekrarlanabilir tablo/log desteği sağlanır.
4. **Test ve Bölme (Split) Disiplini:**
   - Test seti (`test` / `test_final`) üzerinde kesinlikle hiperparametre ayarı (`tuning`) yapılmaz; sızıntılı bölme üzerinde optimizasyon yapılmaz.
   - Kullanıcının açık izni olmadan otomatik harici SDK orkestrasyon sistemi çalıştırılmaz.

## Oturum Başlangıç Rutini (Zorunlu)
Her ajan çalışmaya başlamadan önce sırasıyla şunları yapmalıdır:
1. Repoyu güncelle: `git fetch --all` ve aktif branch üzerinde `git pull` (veya `origin/main` üzerinden temiz branch/worktree aç).
2. Sırasıyla `AGENTS.md` (Claude Code için giriş noktası olan `CLAUDE.md` dahil), `SPEC.md`, `TASKS.md` ve `HANDOFF.md` dosyalarını oku.
3. Sıradaki görevi doğrula; belirsizlik varsa kodu değiştirmeden önce kullanıcıya sor veya `HANDOFF.md` içinde not bırak.

## Branch Politikası
- `main` branch'i her zaman temiz, çalışır ve kararlı kalır; `main` üzerine asla `force push` yapılmaz.
- Her ajan kendi görev branch'inde (veya ayrı Git worktree'de) çalışır:
  - Antigravity: `antigravity/<gorev-adi>`
  - Codex / GPT: `gpt/<gorev-adi>`
  - Claude Code: `claude/<gorev-adi>`
  - Diğer ekip ajanları: `<ajan-adi>/<gorev-adi>`
- Değişiklikler inceleme / test sonrası `main` ile birleştirilir.

## Dosya Sahipliği ve Çakışma Önleme
- Düzenlemeye başlamadan önce `TASKS.md` üzerinde ilgili görevin durumunu `in-progress` yap ve sorumlu sütununu güncelle.
- Aynı anda iki ajan aynı kaynak kod dosyası üzerinde düzenleme yapmamaya özen gösterir; paralel çalışmada dosya sınırları `TASKS.md` içinde netleştirilir.

## Commit Kuralı
Tüm commit mesajları hangi ajan tarafından atıldığını göstermek için önek taşır:
- `[antigravity] <kısa açıklama>`
- `[gpt] <kısa açıklama>`
- `[claude] <kısa açıklama>`
- `[<ajan-adi>] <kısa açıklama>`

## Tur Sonu Devir Kuralı (9 Alanlı HANDOFF Formatı)
Her tamamlanan görev veya çalışma turu sonunda ajan mutlaka:
1. İlgili testleri / kontrolleri çalıştırır.
2. `TASKS.md` içindeki görev durumunu (`done` / `blocked` / `in-progress`) günceller.
3. `HANDOFF.md` dosyasının altına **9 alanlı standart formatta** yeni bir devir kaydı ekler:
   - **Agent:**
   - **Task ID:**
   - **Completed work:**
   - **Files:**
   - **Verified results:**
   - **Decisions:**
   - **Blockers:**
   - **Dependencies:**
   - **Next action:**
4. Değişiklikleri kurala uygun commit mesajıyla commit'ler ve `git push` ile GitHub'a gönderir.

## Alt Ajan Mimarisi (Antigravity + Codex)
Tek koordinatör akışında her iki motorun kendi uzman alt ajanları bulunur ve `main`'e birleştirme öncesi zorunlu karşılıklı çapraz denetim uygulanır:
- **Antigravity Alt Ajanları** *(Not: Antigravity alt ajanları Codex'in `.codex/agents/*.toml` dosyalarından farklı olarak koordinatör oturum yapılandırmasında tanımlıdır; diğer ekip üyeleri ve ajanlar için görev/dosya sınırları aşağıda açıkça belgelenmiştir)*:
  - `i2rs-eval-protocol` (Agent 05): Deney protokolü (`configs/experiment_v03.yaml`), metrikler (`src/metrics.py`), tam katalog değerlendirici (`src/evaluator.py`), veri yükleyici (`src/data_loader.py`) ve 5-seed deney koşucusu (`src/run_experiment.py`).
  - `i2rs-als-baselines` (Agent 07): Seyrek CSR Implicit ALS (`src/models/als.py`) ve baseline modelleri (`src/models/baselines.py`).
  - `i2rs-cross-checker` (Agent 06 + QA): Salt-okunur bağımsız denetçi (Codex çıktıları ve referans kod karşılaştırması).
  - `merve-repo-watcher`: Yalnızca `mersell/RecommenderSystem` (`main` + `MERVE`) commit'lerini ve JSON çıktılarını izleyen salt-okunur ajan.
  - `i2rs-ieee-report`: Yalnızca `report/` altındaki IEEE formatlı akademik PDF/LaTeX/Word rapor düzeni, sayfa sınırları (`Sections IV+V <= 3p`, toplam `<= 8p`), hoca geri bildirim kontrol listesi, RQ-bağlı flowchart, numaralı denklem→kod denetimi ve atıf/DOI doğrulaması üzerinde çalışan uzman ajan.
- **Codex CLI Özel Alt Ajanları (`.codex/agents/*.toml`):**
  - `dataset_auditor` (Agents 02/03/04): `MERVE` dalı READ-ONLY kod/JSON denetimi ve split doğrulama script'i.
  - `hybrid_diversity_eng` (Agent 08): RQ2 taste-aware, RQ3 content CF, RQ4 repeat-vs-discovery ve demo round-robin modülleri.
  - `codex_cross_checker`: Antigravity protokol, config ve model/metrik kodlarının salt-okunur çapraz denetimi.
- **Karşılıklı Çapraz Denetim Kapısı:** Her geliştirme turunda Antigravity çıktıları `codex_cross_checker` tarafından, Codex çıktıları `i2rs-cross-checker` tarafından bağımsız olarak doğrulanır; `main` dalına birleştirme öncesi bulgular çözülür.
