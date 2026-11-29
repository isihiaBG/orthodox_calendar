#!/usr/bin/env python3
"""Добавя „| ударение: X“ към редовете на phone_accents.txt от TSV с истинските
ударения (дума ⇥ индекси от 0), отбелязани от автора.

Пипа само едносложни ключове (една дума) без вече написано „ударение:“.
Начинът („тире“, „двойна“…) и свой изговор („= …“) остават дословно;
„ударение:“ влиза преди другите условия („| главна“ и др.).

  python3 tools/tts/apply_udarenia_tsv.py tools/tts/udarenia_rechnik_20261129.tsv [--dry]
"""
import sys
from pathlib import Path

ACC = Path(__file__).resolve().parents[2] / 'assets/speech/phone_accents.txt'
METHODS = {'тире', 'двойна', 'латинска'}


def stressed(word, idx):
    return ''.join(c.upper() if i in idx else c for i, c in enumerate(word))


def key_of(line):
    """Ключът (думата) на реда или None, ако не е дума с правило."""
    head = line.split(' | ', 1)[0]
    if ' = ' in head:
        k = head.split(' = ', 1)[0]
    else:
        parts = head.split()
        if len(parts) == 2 and parts[1] in METHODS:
            k = parts[0]
        elif len(parts) == 1:
            k = parts[0]
        else:
            return None
    k = k.strip()
    return k.lower() if k and ' ' not in k else None


def main():
    tsv, dry = Path(sys.argv[1]), '--dry' in sys.argv
    marks = {}
    for ln in tsv.read_text(encoding='utf-8').splitlines():
        if not ln.strip() or ln.startswith('#'):
            continue
        w, ix = ln.split('\t')
        marks[w] = {int(x) for x in ix.split(',')}

    out, used, changed = [], set(), 0
    for line in ACC.read_text(encoding='utf-8').splitlines():
        k = None if line.startswith('#') or 'ударение:' in line else key_of(line)
        if k in marks:
            head, sep, rest = line.partition(' | ')
            new = f'{head} | ударение: {stressed(k, marks[k])}' + (f' | {rest}' if sep else '')
            out.append(new)
            used.add(k)
            changed += 1
        else:
            out.append(line)
    missing = sorted(set(marks) - used)
    print(f'променени редове: {changed}; думи от TSV: {len(marks)}; без ред в речника: {len(missing)}')
    for w in missing:
        print('  ', w)
    if not dry:
        ACC.write_text('\n'.join(out) + '\n', encoding='utf-8')


main()
