"""Прегледът при споделяне (Viber, Facebook, Telegram…) — автора, 02.01.2027.

Частта след `#` не стига до сървъра, затова всяко четиво има СОБСТВЕНА малка страница
`c/<книга>/<част>.html` със свои og:-тагове; тя веднага препраща към `../../#/<книга>/<част>`
(и пренася `?i=42` — мястото в записа). Бутонът „Сподели“ дава нея.

Картинката е ЕДНА за целия сайт: квадратната снимка 1200×1200 `snimka/nachalo.jpg` (og_snimka.py).
"""
import html
import json
from pathlib import Path

from PIL import Image

SITE = 'https://isihiabg.github.io/orthodox_calendar/zhitia/'

STR = '''<!doctype html>
<html lang="bg"><head><meta charset="utf-8">
<title>{t} — Жития и слова</title>
<meta name="description" content="{o}">
<meta property="og:type" content="article">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{o}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="1200">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Жития и слова · Православен календар">
<meta name="twitter:card" content="summary_large_image">
<link rel="apple-touch-icon" href="../../ikona-180.png">
<link rel="manifest" href="../../manifest.webmanifest">
<meta name="theme-color" content="#F2E7CF">
<meta http-equiv="refresh" content="0;url={cel}">
<link rel="canonical" href="{url}">
<script>var q=location.search.match(/[?&]i=(\\d+)/);location.replace({celjs}+(q?"/"+q[1]:""));</script>
</head><body style="background:#F2E7CF;font-family:Georgia,serif;text-align:center;padding:40px">
<p><a href="{cel}">{t}</a></p></body></html>
'''


def stranica(izhod, id_, title, opis, img, zvuk):
    e = lambda s: html.escape(s, quote=True)
    cel = f'../../#/{id_}'
    izhod.parent.mkdir(parents=True, exist_ok=True)
    izhod.write_text(STR.format(t=e(title), o=e(opis), img=e(img), url=e(f'{SITE}c/{id_}.html'),
                                cel=e(cel), celjs=json.dumps(cel)))


# Снимката на началото живее ТУК, а не в docs/zhitia/ — build.py трие цялата папка. Преди (02.01.2027)
# при липса мълчаливо се рисуваше старото „ветрило“ и то замени квадратната снимка на целия сайт.
SNIMKA = Path(__file__).resolve().parent / 'snimka' / 'nachalo.jpg'


def proveri_snimka():
    if not SNIMKA.exists():
        raise SystemExit(f'⚠ няма {SNIMKA} — пусни og_snimka.py или я върни от git')
    with Image.open(SNIMKA) as im:
        if im.size != (1200, 1200):
            raise SystemExit(f'⚠ {SNIMKA} е {im.size}, а трябва да е 1200×1200')


def postavi_snimka(out):
    """Снимката → og/nachalo.jpg и иконите за началния екран/десктопа (ikona-180/192/512.png)."""
    import shutil
    proveri_snimka()
    (out / 'og').mkdir(exist_ok=True)
    shutil.copy2(SNIMKA, out / 'og' / 'nachalo.jpg')
    with Image.open(SNIMKA) as im:
        for r in (180, 192, 512):
            im.resize((r, r), Image.LANCZOS).save(out / f'ikona-{r}.png', optimize=True)


def obnovi_og(out):
    """Отпечатъкът е В ИМЕТО на картинката (og/nachalo-<v>.jpg) във ВСИЧКИ страници: Viber кешира
    картинката по адрес, а „?v=…“ явно пренебрегва — показваше старата (автора, 02.01.2027).
    Пуска се от build.py и от og_snimka.py — след всяка нова снимка."""
    import hashlib, re, shutil
    src = out / 'og' / 'nachalo.jpg'
    v = hashlib.md5(src.read_bytes()).hexdigest()[:10]
    for f in (out / 'og').glob('nachalo-*.jpg'):
        f.unlink()
    shutil.copy2(src, out / 'og' / f'nachalo-{v}.jpg')
    rx = re.compile(r'og/nachalo(-[0-9a-f]+)?\.jpg(\?v=[0-9a-f]+)?')
    n = 0
    for f in out.rglob('*.html'):
        t = f.read_text(); u = rx.sub(f'og/nachalo-{v}.jpg', t)
        if u != t:
            f.write_text(u); n += 1
    return v, n
