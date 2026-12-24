#!/usr/bin/env python3
"""Проверката udarenie_w2v.py по цели глави → work/udarenie_w2v_<книга>_<глава>.json.
Пуска се с ~/.venvs/w2v/bin/python (23.12.2026). Звукът е от кеша, нищо не се плаща."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import udarenie_ot_zvuka as U   # noqa: E402 — събира парчетата на главата от кеша
import udarenie_w2v as W        # noqa: E402

W._M = W._load()
for spec in sys.argv[1:]:
    book, name = spec.split(':')
    dest = HERE / 'work' / f'udarenie_w2v_{book}_{name}.json'
    rows = []
    for ci, (text, pcm, al, kind, sp) in enumerate(U.collect(book, name)):
        if kind == 'cs':
            continue
        for r in W.check(text, pcm):
            # думата може да се среща неколкократно: взимаме появата, най-близка по време
            # (с text.find взимаше първата — 24.12.2026 „царе́“ в 3то слово излезе от друго изречение)
            poz = [m.start() for m in re.finditer(re.escape(r['w']), text)]
            a = min(poz, key=lambda i: abs(al['start'][i] - r['t'])) if poz else -1
            r.update(ch=name, ci=ci, ctx=text[max(0, a - 60):a + len(r['w']) + 60])
            rows.append(r)
        print(f'{name} парче {ci}: {len(rows)} думи', flush=True)
        dest.write_text(json.dumps(rows, ensure_ascii=False, indent=0))
