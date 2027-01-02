"""Прегледът при споделяне (Viber, Facebook, Telegram…) — автора, 02.01.2027: вместо огромната
квадратна емблема — широка карта с корицата, заглавието и паметта.

Частта след `#` не стига до сървъра, затова всяко четиво има СОБСТВЕНА малка страница
`c/<книга>/<част>.html` със свои og:-тагове; тя веднага препраща към `../../#/<книга>/<част>`
(и пренася `?i=42` — мястото в записа). Бутонът „Сподели“ дава нея.

Картинките (1200×630, JPEG):
  og/nachalo.jpg       — началото (кориците + заглавието)
  og/mNN.jpg           — всеки месец (за житията без запис — 1155 отделни картинки биха тежали ~70 MB)
  og/<книга>_<част>.jpg — всяко записано четиво (заглавие, памет, „За слушане · N мин.“)
"""
import html
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
BG, INK, INK2, MUTED, GOLD = (242, 231, 207), (42, 33, 23), (76, 63, 46), (125, 108, 85), (138, 98, 32)
SITE = 'https://isihiabg.github.io/orthodox_calendar/zhitia/'
MES = ['януари', 'февруари', 'март', 'април', 'май', 'юни', 'юли', 'август', 'септември',
       'октомври', 'ноември', 'декември']
MES_I = ['Януари', 'Февруари', 'Март', 'Април', 'Май', 'Юни', 'Юли', 'Август', 'Септември',
         'Октомври', 'Ноември', 'Декември']


def _f(root, ime, r):
    return ImageFont.truetype(str(root / 'assets/fonts' / ime), r)


def _fon():
    im = Image.new('RGB', (W, H), BG)
    # мек светъл център — като сцената на cover-flow
    sv = Image.new('L', (W, H), 0)
    ImageDraw.Draw(sv).ellipse((-200, -250, 900, 800), fill=120)
    sv = sv.filter(ImageFilter.GaussianBlur(160))
    return Image.composite(Image.new('RGB', (W, H), (251, 245, 232)), im, sv)


def _korica(im, root, m, x, y, h):
    k = Image.open(root / f'assets/books_covers/{m:02d}.jpg').convert('RGB')
    k = k.resize((round(k.width * h / k.height), h), Image.LANCZOS)
    sen = Image.new('L', (k.width + 80, k.height + 80), 0)
    ImageDraw.Draw(sen).rectangle((40, 52, 40 + k.width, 52 + k.height), fill=150)
    sen = sen.filter(ImageFilter.GaussianBlur(18))
    im.paste(Image.new('RGB', sen.size, (60, 40, 10)), (x - 40, y - 40), sen)
    im.paste(k, (x, y))
    return k.width


def _redove(d, text, font, shir, maks):
    dumi, red, redove = text.split(), '', []
    for w in dumi:
        t = (red + ' ' + w).strip()
        if d.textlength(t, font=font) <= shir:
            red = t
        else:
            redove.append(red); red = w
    if red:
        redove.append(red)
    if len(redove) > maks:
        redove = redove[:maks]
        while d.textlength(redove[-1] + '…', font=font) > shir:
            redove[-1] = redove[-1].rsplit(' ', 1)[0]
        redove[-1] += '…'
    return redove


def _ornament(d, x, y, shir):
    d.line((x, y, x + shir // 2 - 18, y), fill=(176, 138, 69), width=1)
    d.line((x + shir // 2 + 18, y, x + shir, y), fill=(176, 138, 69), width=1)
    cx = x + shir // 2
    d.rectangle((cx - 1, y - 10, cx + 1, y + 11), fill=GOLD)
    d.rectangle((cx - 6, y - 5, cx + 6, y - 3), fill=GOLD)


def karta(root, m, nad, zaglavie, pamet, dolu, izhod):
    im = _fon(); d = ImageDraw.Draw(im)
    kw = _korica(im, root, m, 90, 75, 480)
    x = 90 + kw + 70; shir = W - x - 80
    d.text((x, 110), nad.upper(), font=_f(root, 'CharisSIL-Regular.ttf', 22), fill=GOLD, spacing=4)
    y = 160
    for r in (74, 64, 56, 50):
        fz = _f(root, 'Tamburin Modern.ttf', r)
        redove = _redove(d, zaglavie, fz, shir, 4)
        if len(redove) <= 3 or r == 50:
            break
    for red in redove:
        d.text((x, y), red, font=fz, fill=INK); y += round(r * 1.12)
    y += 14
    if pamet:
        d.text((x, y), pamet, font=_f(root, 'CharisSIL-Italic.ttf', 30), fill=MUTED); y += 56
    _ornament(d, x, y + 8, min(shir, 300))
    if dolu:
        d.text((x, 470), dolu, font=_f(root, 'CharisSIL-Regular.ttf', 32), fill=GOLD)
    d.text((x, 540), 'Жития и слова · Православен календар', font=_f(root, 'CharisSIL-Regular.ttf', 22), fill=MUTED)
    im.save(izhod, quality=84, optimize=True, progressive=True)


def nachalo(root, izhod):
    im = _fon(); d = ImageDraw.Draw(im)
    # ветрило от корици
    for i, m in enumerate([9, 10, 11, 1, 12]):
        _korica(im, root, m, 90 + i * 70, 95 + abs(i - 2) * 14, 440 - abs(i - 2) * 28)
    x = 640
    d.text((x, 150), 'СВТ. ДИМИТРИЙ РОСТОВСКИ', font=_f(root, 'CharisSIL-Regular.ttf', 22), fill=GOLD)
    d.text((x, 195), 'Жития', font=_f(root, 'Tamburin Modern.ttf', 92), fill=INK)
    d.text((x, 290), 'на светиите', font=_f(root, 'Tamburin Modern.ttf', 92), fill=INK)
    d.text((x, 400), 'и слова за четене и слушане', font=_f(root, 'CharisSIL-Italic.ttf', 32), fill=INK2)
    _ornament(d, x, 470, 300)
    d.text((x, 520), 'Православен календар', font=_f(root, 'CharisSIL-Regular.ttf', 24), fill=MUTED)
    im.save(izhod, quality=84, optimize=True, progressive=True)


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
