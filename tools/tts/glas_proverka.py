#!/usr/bin/env python3
"""Преди нов запис: кои думи от речника на гласа (glas_rechnik.json) се
срещат в текста — за да се приложи наученото, вместо да се плаща за грешка.

    python3 glas_proverka.py zhitia12 1136 1137      # само тези части
    python3 glas_proverka.py zhitia12                # всички части

Чете work/<книга>_marked.json (текстът с ударенията). Нищо не променя и
нищо не плаща. „✗“ — грешно ударение в текста, познато от поправките
на автора (вид „текст“). Думите с „навсякъде: true“ вече се прилагат сами — за тях
пише само колко са; останалите се изброяват с изречението около тях.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
A = '\u0301'


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    book, parts = sys.argv[1], set(sys.argv[2:])
    rechnik = json.loads((HERE / 'glas_rechnik.json').read_text())['думи']
    marked = HERE / 'work' / f'{book}_marked.json'
    if not marked.exists():
        sys.exit(f'⚠ Няма {marked}')
    chapters = json.loads(marked.read_text())
    if parts:
        chapters = [c for c in chapters if any(c['file'].endswith(p) for p in parts)]
        if not chapters:
            sys.exit(f'⚠ Няма такива части: {" ".join(sorted(parts))}')
    found = 0
    # „текст“ — търси се ГРЕШНАТА форма: значи ударението в новия текст пак е
    # сгрешено и трябва да се поправи ПРЕДИ записа.
    for w in rechnik:
        if w.get('вид') != 'текст':
            continue
        for bad in w.get('не_става', []):
            bad = bad.split(' (')[0].strip().replace('\u0300', A)
            rx = re.compile(r'(?<!\w)' + re.escape(bad) + r'(?!\w)', re.IGNORECASE)
            for c in chapters:
                for b in c['blocks']:
                    t = b['marked'].replace('\u0300', A)
                    for m in rx.finditer(t):
                        found += 1
                        a_ = max(0, t.rfind(' ', 0, max(0, m.start() - 50)) + 1)
                        z = t.find(' ', m.end() + 40)
                        print(f'✗ {c["file"][-4:]}: „{m.group()}“ → „{w["дума"]}“: …{t[a_:z if z > 0 else None]}…')
    for w in rechnik:
        if w.get('вид') == 'текст':
            continue
        # Сравнява се без главна буква в началото и с тежкото = острото.
        word = w['дума'].replace('\u0300', A)
        rx = re.compile(r'(?<!\w)' + re.escape(word[0]) + re.escape(word[1:]) + r'(?!\w)',
                        re.IGNORECASE)
        hits = []
        for c in chapters:
            for b in c['blocks']:
                t = b['marked'].replace('\u0300', A)
                for m in rx.finditer(t):
                    a = max(0, t.rfind(' ', 0, max(0, m.start() - 50)) + 1)
                    z = t.find(' ', m.end() + 40)
                    hits.append((c['file'][-4:], t[a:z if z > 0 else None]))
        if not hits:
            continue
        found += len(hits)
        if w.get('навсякъде'):
            print(f'✓ {w["дума"]} → {w["глас"]}: {len(hits)} пъти — прилага се само')
            continue
        print(f'• {w["дума"]} → {w["глас"]} ({w["начин"]}): {len(hits)} пъти')
        for part, ctx in hits:
            print(f'    {part}: …{ctx}…')
    if not found:
        print('Нито една дума от речника на гласа.')


if __name__ == '__main__':
    main()
