"""Writes the page that compares the eight samples: python qa/index.py <folder with the pictures of qa.js>"""
import html
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DECKS = [
    ("8_ada", "Ada", "Dinleyicinin geçmişi üç boyutlu bir ada. Önerilen on şarkı, gerçek ruh hâli konumuna bayrak olarak dikiliyor.", "Fikri en hızlı anlatan ve bize en özgü olan. Açık renkli, projektörde rahat okunur.", "Grafikler üç boyutlu sütun; değerleri rakamdan okumak gerekir."),
    ("3_metro", "Metro", "Dört motor dört hat. Mixed hybrid, hatların buluştuğu aktarma istasyonu; şarkılar sırayla trene biniyor.", "“Sırayla alma” kuralını en açık gösteren örnek. Beyaz zemin, çok net.", "Müzikle bağı dolaylı."),
    ("5_noktalar", "Noktalar", "3.421 nokta, bir dinleyicinin 3.421 gerçek dinlemesi. Bütün şekiller ve grafikler aynı noktalardan kuruluyor.", "En etkileyici animasyon. Her şey tek fikre bağlı.", "Koyu zemin; aydınlık sınıfta soluk kalabilir."),
    ("4_on_yer", "On yer", "On sıralık öneri listesi baştan sona ekranda kalıyor; her sahne bu listeyi değiştiriyor.", "En sade ve anlatması en kolay olan.", "Görsel olarak en sakin örnek."),
    ("6_partisyon", "Partisyon", "Nota kâğıdı: dört motor dört ses, sonuçlar nota boyuyla okunuyor. S tuşuyla ses açılıyor.", "Müzik konusuna en yakın görsel dil.", "Kâğıt ve nota dili ciddi durur; hareket daha az."),
    ("2_miks_masasi", "Miks masası", "Stüdyo mikseri: motorlar kanal, tekrar oranı kaydırıcı, sonuçlar ışıklı göstergeler.", "“Mix” sözcüğünün tam karşılığı.", "Ekranda çok ayrıntı var; koyu."),
    ("7_plak", "Plak", "Düz ve canlı renkler, dönen plak, plak izinden yapılmış grafikler.", "En cesur ve arka sıradan en iyi okunan.", "Halka grafikte çubuk kadar kesin karşılaştırma yapılamaz."),
    ("1_kokpit", "Kokpit", "Assignment 8 sunumunun dili: koyu zemin, canlı paneller, büyük sayılar.", "Alıştığın tarz; içerik en yoğun olan.", "Assignment 8’e benziyor, yeni durmaz."),
]
SHOTS = [("01.0", "Açılış"), ("06.3", "Mixed hybrid"), ("11.2", "Sonuç")]

pictures = Path(sys.argv[1])
covers = ROOT / "kapak"
covers.mkdir(exist_ok=True)
rows = []
for place, (key, name, idea, good, bad) in enumerate(DECKS, 1):
    figs = []
    for shot, label in SHOTS:
        target = covers / f"{key}-{shot}.jpg"
        Image.open(pictures / f"{key}-{shot}.png").convert("RGB").resize((800, 450), Image.LANCZOS).save(target, quality=84)
        scene = f"{int(shot[:2])}.{shot[-1]}"
        figs.append(f'<a href="{key}.html#{scene}"><img src="kapak/{target.name}" width="800" height="450" alt="{name}: {label}"><span>{label}</span></a>')
    first = ' class="first"' if place == 1 else ""
    rows.append(f"""<section{first}><div class="text"><h2>{html.escape(name)}</h2><p>{html.escape(idea)}</p><dl><dt>Güçlü yanı</dt><dd>{html.escape(good)}</dd><dt>Zayıf yanı</dt><dd>{html.escape(bad)}</dd></dl><a class="go" href="{key}.html">{html.escape(name)} sunumunu aç</a></div><div class="shots">{''.join(figs)}</div></section>""")

page = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Sekiz sunum örneği</title>
<style>
:root {{ --ink: #17212b; --dim: #56636f; --line: #d3dbe2; --go: #0a5a73; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: #f3f6f8; color: var(--ink); font: 17px/1.5 "Segoe UI", system-ui, sans-serif; }}
header, main, footer {{ max-width: 1480px; margin: auto; padding: 0 36px; }}
header {{ padding-top: 44px; padding-bottom: 8px; }}
h1 {{ font-size: 40px; line-height: 1.1; margin: 0 0 14px; }}
header p {{ max-width: 76ch; margin: 0 0 10px; }}
section {{ display: grid; grid-template-columns: 360px 1fr; gap: 36px; padding: 34px 0; border-top: 1px solid var(--line); align-items: start; }}
section.first {{ border-top: 0; background: #fff; margin: 22px -28px 0; padding: 30px 28px; border-radius: 10px; }}
h2 {{ font-size: 29px; line-height: 1.1; margin: 0 0 8px; }}
.first h2::after {{ content: "Önerim"; font-size: 15px; font-weight: 600; margin-left: 12px; padding: 3px 10px; border-radius: 5px; background: var(--go); color: #fff; vertical-align: middle; }}
.text p {{ margin: 0 0 12px; }}
dl {{ margin: 0 0 18px; }} dt {{ font-weight: 600; font-size: 15px; }} dd {{ margin: 0 0 8px; color: var(--dim); }}
.go {{ display: inline-block; padding: 10px 18px; border-radius: 6px; background: var(--go); color: #fff; text-decoration: none; font-weight: 600; }}
.go:hover {{ background: #07485c; }}
.shots {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
.shots a {{ color: var(--dim); text-decoration: none; font-size: 15px; }}
.shots img {{ width: 100%; height: auto; display: block; border: 1px solid var(--line); margin-bottom: 6px; }}
.shots a:hover img {{ border-color: var(--go); }}
a:focus-visible {{ outline: 3px solid #e08b00; outline-offset: 3px; }}
footer {{ border-top: 1px solid var(--line); padding-top: 26px; padding-bottom: 60px; }}
kbd {{ font: inherit; font-weight: 600; padding: 0 7px; border: 1px solid #b9c4cd; border-radius: 4px; background: #fff; }}
footer ul {{ columns: 2; column-gap: 50px; padding-left: 20px; margin: 10px 0 0; max-width: 1000px; }}
@media (max-width: 1000px) {{ section {{ grid-template-columns: 1fr; gap: 18px; }} footer ul {{ columns: 1; }} }}
@media (max-width: 620px) {{ .shots {{ grid-template-columns: 1fr; }} header, main, footer {{ padding-left: 18px; padding-right: 18px; }} section.first {{ margin-left: -10px; margin-right: -10px; padding: 22px 10px; }} }}
</style></head><body>
<header><h1>Sekiz sunum örneği</h1>
<p>Sekizinde de konuşma, sayılar ve sıra aynı; değişen yalnız görsel dil. Süre 11 dakika: anlatım 7, canlı demo 2, sorular 2.</p>
<p>Tercüman açılışı, literatürü, veriyi ve kapanışı; Avcı motorları, birleştirmeyi ve demoyu; Selçuk deney düzenini ve sonuçları anlatıyor.</p></header>
<main>{''.join(rows)}</main>
<footer><h2>Sunumda tuşlar</h2><ul>
<li><kbd>→</kbd> veya <kbd>Boşluk</kbd> ileri, <kbd>←</kbd> geri</li><li><kbd>D</kbd> demoyu açar</li><li><kbd>N</kbd> konuşma notları</li><li><kbd>W</kbd> konuşmacı penceresi</li><li><kbd>A</kbd> hazır soru ve cevaplar</li><li><kbd>F</kbd> tam ekran</li><li><kbd>L</kbd> lazer, <kbd>B</kbd> ekranı karart</li><li><kbd>?</kbd> bütün tuşlar</li></ul></footer>
</body></html>
"""
(ROOT / "index.html").write_text(page, encoding="utf-8", newline="\n")
print("index.html", sum(f.stat().st_size for f in covers.glob("*.jpg")) // 1024, "KB pictures")
