#!/usr/bin/env python3
"""Страница за прослушване на съмнителните ударения (по udarenie_w2v_glavi.py).

    python3 udarenie_stranica.py <книга> <глава> <папка> "<заглавие>" <ключ>
→ review/<папка>/index.html + NN.mp3 (откъс ~3 с около думата) + items.json.
Отговорите („грешно / вярно / друго“ + коментар) се пазят в db на страницата,
колекция otgovori, glava=<ключ> (кодът — review/common/otgovori.html).
Звукът е от кеша; текстовете — без правилата за „ъ“ (YER), за да съвпаднат с
качения звук (виж status.md, 23.12.2026). Нищо не се плаща.
"""
import html
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleven as E                 # noqa: E402
import udarenie_ot_zvuka as U      # noqa: E402

PRAG = 1.0                          # по прослушаното в 4то слово: истинските са по цялата скала над 1
SKIP = {'като́', 'докато́', 'Като́', 'Докато́'}


def main(book, name, papka, zaglavie, kluch, bez=None):
    # bez: json [[дума, парче], …] — местата, които авторът вече е чул и посочил (26.12.2026)
    bez = {tuple(x) for x in json.loads(Path(bez).read_text())} if bez else set()
    # Без „ъ“ — само за словата, озвучени преди правилата за „ъ“ (Рождество, Обрезание);
    # новите глави (634, 021…) са записани С тях (25.12.2026).
    if (book, name) in {('zhitia12', 'index_split_1136'), ('zhitia12', 'index_split_1137'),
                        ('zhitia12', 'index_split_1138'), ('zhitia01', 'index_split_004')}:
        yer = set(b for a, b in E.YER_LOCAL) | set(g for a, b in E.YER_WORDS for g in (b, b[0].upper() + b[1:]))
        E.SLOVO_FIX[:] = [(p, n) for p, n in E.SLOVO_FIX if n not in yer]
    R = json.loads((HERE / 'work' / f'udarenie_w2v_{book}_{name}.json').read_text())
    calls = U.collect(book, name)
    D = HERE / 'review' / papka
    D.mkdir(parents=True, exist_ok=True)
    top = [r for r in sorted(R, key=lambda r: -r['alarm']) if r['alarm'] > PRAG and r['w'] not in SKIP and (r['w'], r['ci']) not in bez]
    nk = sum(1 for r in R if r['w'] in SKIP and r['alarm'] > PRAG)
    secs, items = [], []
    for n, r in enumerate(top):
        pcm = calls[r['ci']][1]
        a = max(0, int((r['t'] - 1.3) * 24000)) * 2
        b = int((r['t'] + 1.6) * 24000) * 2
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1',
                        '-i', '-', '-b:a', '64k', str(D / f'{n:02d}.mp3')], input=pcm[a:b], check=True)
        w = r['w']
        plain = ''.join(c for c in w if c not in '\u0301\u0300').lower()
        chuto = ''.join(ch.lower() + '\u0301' if ch.isupper() and ch.lower() in 'аеиоуъюя' else ch
                        for ch in U.show_stress(plain, r['rival']))
        ctx = r['ctx'].replace('\n', ' ')
        i = ctx.find(w)
        c = (html.escape(ctx[:i]) + '<b>' + html.escape(w) + '</b>' + html.escape(ctx[i + len(w):])) if i >= 0 else html.escape(ctx)
        secs.append(f'<section><h2>{n + 1}. {html.escape(w)} <span class="g">— гласът май казва: {html.escape(chuto)}</span>'
                    f' <span class="s">сила {r["alarm"]:.1f}</span></h2><p class="t">…{c}…</p>'
                    f'<audio controls preload="none" src="{n:02d}.mp3"></audio></section>')
        items.append(dict(n=n, w=w, alarm=r['alarm'], k=r['k'], rival=r['rival'], ctx=r['ctx'], ci=r['ci'], t=r['t']))
    (D / 'items.json').write_text(json.dumps(items, ensure_ascii=False, indent=0))
    w = (HERE / 'review' / 'common' / 'otgovori.html').read_text()
    doc = f'''<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(zaglavie)} — проверка на ударенията по звука</title>
<style>body{{margin:0;background:#f3efe6;color:#2b2620;font:17px/1.55 "Noto Serif",Georgia,serif}}main{{max-width:720px;margin:0 auto;padding:28px 18px}}h1{{font-size:22px;margin:0 0 8px}}h2{{font-size:17px;margin:0 0 2px}}section{{padding:12px 0;border-bottom:1px solid #d9d1c2}}.g{{font-weight:normal;color:#8a3b1e}}.s{{font-weight:normal;color:#8a8070;font-size:14px}}.t{{color:#5a5146;margin:2px 0 6px;font-size:15px}}audio{{width:100%}}</style></head><body data-glava="{html.escape(kluch)}"><main>
<h1>{html.escape(zaglavie)}: къде гласът може да е сложил друго ударение</h1>
<p class="t">Проверени са всички {len(R)} думи с ударение. Тук са {len(top)}, при които звукът не съвпада с подаденото ударение, подредени от най-сигурните. Методът греши, затова това са места за прослушване, не присъда. Махнати са {nk} „като́/докато́“. Всеки откъс е около 3 секунди, думата е по средата.</p>
{''.join(secs)}
</main>{w}</body></html>'''
    (D / 'index.html').write_text(doc)
    print(f'{name}: {len(top)} думи → {D}')


if __name__ == '__main__':
    main(*sys.argv[1:7])
