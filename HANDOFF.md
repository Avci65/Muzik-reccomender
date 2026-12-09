# Devir Kayıtları (HANDOFF.md)

Her çalışma turu sonunda devreden ajan, aşağıdaki bölüme yeni bir kayıt ekler. Kayıtlar kronolojik sırada (eskiden yeniye) eklenir.

---

## Devir #1 — `Antigravity` -> `Codex / GPT`
- **Tarih:** 2026-12-09
- **Branch:** `main`
- **İlgili Görev:** `T-001` (tamamlandı) -> `T-002` (sıradaki)

### Ne Yapıldı?
- GitHub reposu (`https://github.com/Avci65/ai-haberle-me.git`) yerel ortama klonlandı.
- Ortak çalışma ve haberleşme dosyaları oluşturuldu: `AGENTS.md`, `SPEC.md`, `TASKS.md`, `HANDOFF.md`, `.gitignore`, `README.md`.
- İlk kurulum `main` branch'ine commit'lenip push edildi.

### Sıradaki Adım (`T-002` — Smoke Test)
1. `AGENTS.md`, `SPEC.md`, `TASKS.md` ve `HANDOFF.md` dosyalarını oku.
2. `git checkout -b gpt/smoke-test` komutuyla kendi branch'ini oluştur.
3. `TASKS.md` dosyasında `T-002` satırının durumunu `done` olarak güncelle.
4. Bu dosyanın (`HANDOFF.md`) en altına **Devir #2 — `Codex / GPT` -> `Antigravity`** kaydını ekleyip kuralları anladığını ve çalışmaya hazır olduğunu yaz.
5. Değişiklikleri `[gpt] smoke test tamamlandi` mesajıyla commit'le ve `git push -u origin gpt/smoke-test` komutuyla GitHub'a gönder.
