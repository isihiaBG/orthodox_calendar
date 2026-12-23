#!/usr/bin/env python3
"""Страница с пробите за поправка (по probi.py) — „Сега“ + пробите под всяка дума.

    python3 udarenie_probi_stranica.py <проби.json> <папка-на-проверката> <нова-папка> "<заглавие>" <ключ>
„Сега“ е откъсът от страницата на проверката (review/<папка>/NN.mp3). Изборите
(„Проба А става“ … „Нито една“, „Друго“ + коментар) се пазят в db на страницата.
"""
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAT = {'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G', 'Д': 'D'}


def main(probi_f, proverka, papka, zaglavie, kluch):
    P = json.loads(Path(probi_f).read_text())
    C, D = HERE / 'work' / 'eleven_cache', HERE / 'review' / papka
    D.mkdir(parents=True, exist_ok=True)
    by = {}
    for p in P:
        by.setdefault(p['n'], []).append(p)
    secs = []
    for n in sorted(by):
        ps = by[n]
        shutil.copy(HERE / 'review' / proverka / f'{n - 1:02d}.mp3', D / f'{n:02d}_sega.mp3')
        au = [f'<p class="t"><b>Сега</b> — {html.escape(ps[0]["duma"])}</p>'
              f'<audio controls preload="none" src="{n:02d}_sega.mp3"></audio>']
        for p in ps:
            nw = p['nw']
            core = nw.split('=>')[1] if '=>' in nw else (nw[2:] if nw.startswith(', ') else nw.lstrip('… '))
            al = json.loads((C / f'{p["h"]}.json').read_text())
            pcm = (C / f'{p["h"]}.pcm').read_bytes()
            t = al['start'][max(0, p['seg'].find(core))]
            f = f'{n:02d}_{LAT[p["lab"]]}.mp3'
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', '-',
                            '-b:a', '64k', str(D / f)], input=pcm[max(0, int((t - 1.6) * 24000)) * 2:int((t + 2.0) * 24000) * 2], check=True)
            pok = nw.replace('=>', ' → ')
            au.append(f'<p class="t"><b>Проба {p["lab"]}</b> — {html.escape(pok)}</p>'
                      f'<audio controls preload="none" src="{f}"></audio>')
        izb = [[p['lab'], 'Проба ' + p['lab'] + ' става'] for p in ps] + [['nito', 'Нито една'], ['drugo', 'Друго']]
        secs.append(f'<section data-izbori=\'{html.escape(json.dumps(izb, ensure_ascii=False))}\'>'
                    f'<h2>{n}. {html.escape(ps[0]["duma"])}</h2>{"".join(au)}</section>')
    w = (HERE / 'review' / 'common' / 'otgovori.html').read_text()
    doc = f'''<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(zaglavie)} — проби за поправка</title>
<style>body{{margin:0;background:#f3efe6;color:#2b2620;font:17px/1.55 "Noto Serif",Georgia,serif}}main{{max-width:720px;margin:0 auto;padding:28px 18px}}h1{{font-size:22px;margin:0 0 8px}}h2{{font-size:17px;margin:0 0 2px}}section{{padding:12px 0;border-bottom:1px solid #d9d1c2}}.t{{color:#5a5146;margin:8px 0 2px;font-size:15px}}audio{{width:100%}}</style></head><body data-glava="{html.escape(kluch)}" data-probi="1"><main>
<h1>{html.escape(zaglavie)}: проби за поправка</h1>
<p class="t">Номерата са като на страницата с проверката. Под всяка дума: как звучи сега и пробите. Всяка проба е цялото изречение, записано наново, тук се чуват около 3–4 секунди около думата. Одобрената проба ще бъде вмъкната в записа.</p>
{"".join(secs)}
</main>{w}</body></html>'''
    (D / 'index.html').write_text(doc)
    print(json.dumps([{'as': f.name, 'path': str(f)} for f in sorted(D.iterdir()) if f.suffix in ('.mp3', '.html')]))


if __name__ == '__main__':
    main(*sys.argv[1:6])
