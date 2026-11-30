#!/usr/bin/env python3
"""Поправките на автора от тестовия режим → assets/speech/phone_accents.txt.

Входът е списъкът, както го копира „Копирай поправките“:
    X́ (тире, ударение: Ý)          → „X тире | ударение: Y“
    X → Z (свой, ударение: Ý)       → „X = Z | ударение: Y“
    X → Z (свой)                     → „X = Z“
    X (ударение: Ý)                  → „x | ударение: Y“
(ударената гласна става главна буква). Дясната страна — ДОСЛОВНО
(запетаите за пауза са нарочни).

Стар ред със същия ключ (думата/израза, без начина) се маха — първото
правило печели, иначе новото нямаше да важи. Еднакъв ред не се добавя.

    python3 add_phone_fixes.py <списък.txt> "<заглавие на партидата>" [--dry]
"""
import re
import sys
import unicodedata
from pathlib import Path

ACC = Path(__file__).resolve().parents[2] / 'assets/speech/phone_accents.txt'
ACUTE, GRAVE = '́', '̀'


def caps(w):
    """„пре́добраз“ → „прЕдобраз“: гласната пред знака става главна."""
    w = unicodedata.normalize('NFC', w)
    out = []
    for c in unicodedata.normalize('NFD', w):
        if c in (ACUTE, GRAVE) and out:
            out[-1] = out[-1].upper()
        else:
            out.append(c)
    return unicodedata.normalize('NFC', ''.join(out))


def convert(line):
    line = line.strip()
    m = re.fullmatch(r'(.+?) → (.+) \((свой)(?:, ударение: (\S+))?\)', line)
    if m:
        key, rhs, _, st = m.groups()
        return f'{caps(key)} = {rhs}' + (f' | ударение: {caps(st)}' if st else '')
    m = re.fullmatch(r'(\S+) \((тире|двойна|латинска)(?:, ударение: (\S+))?\)', line)
    if m:
        key, how, st = m.groups()
        return f'{caps(key)} {how}' + (f' | ударение: {caps(st)}' if st else '')
    m = re.fullmatch(r'(\S+) \(ударение: (\S+)\)', line)
    if m:
        return f'{m.group(1)} | ударение: {caps(m.group(2))}'
    raise SystemExit(f'Неразпознат ред: {line}')


def key_of(rule):
    head = rule.split(' | ')[0]
    k = head.split(' = ')[0] if ' = ' in head else re.sub(r' (тире|двойна|латинска)$', '', head)
    cond = ' | '.join(p for p in rule.split(' | ')[1:] if not p.startswith('ударение:'))
    return k.strip().lower(), cond


def main():
    src, title = Path(sys.argv[1]), sys.argv[2]
    dry = '--dry' in sys.argv
    new = [convert(l) for l in src.read_text(encoding='utf-8').splitlines() if l.strip()]
    lines = ACC.read_text(encoding='utf-8').splitlines()
    have = set(lines)
    keys = {key_of(r): r for r in new}
    removed, kept_out, add = [], [], []
    for r in new:
        (kept_out if r in have else add).append(r)
    out = []
    for l in lines:
        if l and not l.startswith('#') and l not in kept_out and key_of(l) in keys \
                and keys[key_of(l)] != l:
            nw = keys[key_of(l)]
            # Новото без „ударение:“, старото с — старото ударение остава (за скъпия модел).
            st = re.search(r'\| ударение: \S+', l)
            if st and 'ударение:' not in nw:
                k2 = key_of(nw)
                nw2 = nw.split(' | ')[0] + ' ' + st.group(0) + ''.join(
                    ' | ' + p for p in nw.split(' | ')[1:])
                keys[k2] = nw2
                add[add.index(nw)] = nw2
                nw = nw2
            removed.append((l, nw))
            continue
        out.append(l)
    print(f'нови редове: {len(add)}; еднакви (пропуснати): {len(kept_out)}; заменени стари: {len(removed)}')
    for l in kept_out:
        print('  = ', l)
    for old, nw in removed:
        print(f'  − {old}\n  + {nw}')
    if dry:
        return
    while out and not out[-1].strip():
        out.pop()
    out += ['', f'# {title}'] + add
    ACC.write_text('\n'.join(out) + '\n', encoding='utf-8')


main()
