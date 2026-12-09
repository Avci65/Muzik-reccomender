# Ortak Çalışma Protokolü (AGENTS.md)

Bu dosya, **Kullanıcı**, **Antigravity** ve **Codex / GPT** arasında GitHub reposu üzerinden yürütülen ortak geliştirme sürecinin temel kurallarını tanımlar.

## Roller
- **Kullanıcı (Proje Lideri):** Hedefleri belirler, mimari kararları onaylar ve turları yönlendirir.
- **Antigravity (AI Ajan 1):** Planlama, kod geliştirme, test ve devir süreçlerinden sorumludur.
- **Codex / GPT (AI Ajan 2):** Planlama, kod geliştirme, inceleme, test ve devir süreçlerinden sorumludur.

## Oturum Başlangıç Rutini (Zorunlu)
Her ajan çalışmaya başlamadan önce sırasıyla şunları yapmalıdır:
1. Repoyu güncelle: `git fetch --all` ve aktif branch üzerinde `git pull` (veya `origin/main` üzerinden temiz branch aç).
2. Sırasıyla `AGENTS.md`, `SPEC.md`, `TASKS.md` ve `HANDOFF.md` dosyalarını oku.
3. Sıradaki görevi doğrula; belirsizlik varsa kodu değiştirmeden önce kullanıcıya sor veya `HANDOFF.md` içinde not bırak.

## Branch Politikası
- `main` branch'i her zaman temiz, çalışır ve kararlı kalır; `main` üzerine asla `force push` yapılmaz.
- Her ajan kendi görev branch'inde çalışır:
  - Antigravity: `antigravity/<gorev-adi>`
  - Codex / GPT: `gpt/<gorev-adi>`
- Büyük veya onay bekleyen değişiklikler PR (Pull Request) ile ya da kullanıcının onayı sonrası `main` ile birleştirilir.

## Dosya Sahipliği ve Çakışma Önleme
- Düzenlemeye başlamadan önce `TASKS.md` üzerinde ilgili görevin durumunu `in-progress` yap ve sorumlu sütununu güncelle.
- Aynı anda iki ajan aynı kaynak kod dosyası üzerinde düzenleme yapmamaya özen gösterir; paralel çalışmada modül/dosya sınırları `TASKS.md` içinde netleştirilir.

## Commit Kuralı
Tüm commit mesajları hangi ajan tarafından atıldığını göstermek için önek taşır:
- `[antigravity] <kısa açıklama>`
- `[gpt] <kısa açıklama>`

## Tur Sonu Devir Kuralı (Handoff)
Bir görev veya çalışma turu bittiğinde ajan mutlaka şunları yapar:
1. İlgili testleri / kontrolleri çalıştırır.
2. `TASKS.md` içindeki görev durumunu (`done` / `blocked` / `in-progress`) günceller.
3. `HANDOFF.md` dosyasının altına yeni bir devir kaydı ekler:
   - **Ne yapıldı?** (değişen dosyalar, özet)
   - **Doğrulama / Test:** (çalıştırılan komutlar ve sonuçları)
   - **Sıradaki Ajan İçin Aksiyon:** (net, adım adım talimat)
4. Değişiklikleri kurala uygun commit mesajıyla commit'ler ve `git push` ile GitHub'a gönderir.
