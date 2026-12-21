#!/usr/bin/env python3
"""Пренася изборите от страницата за преглед върху текущия текст (20.12.2026).

    python3 remap_izbori.py zhitia12 <db_list файл .jsonl> <изход ops.json>

Ключът на избор е „<bid>_<място>“, а bid идва от текста на абзаца: поправка в
превода (fix_life.py) сменя bid-а, а страница, която не е презаредена, продължава
да пише по стария. Затова старите текстове се пазят в work/<книга>_bid_history.json
(fix_life.py ги добавя), думите се съпоставят по реда им (difflib) и изборът
отива на същата дума в новия текст. Отпада само избор за сменена дума — с
предупреждение. При два избора за едно място остава по-късният.
Изход: операциите за db_write (update с __delete__ за старите ключове).
"""
import difflib
import json
import re
import sys
from pathlib import Path

import accent as A

HIST = lambda book: A.WORK / f'{book}_bid_history.json'


def remember(book, texts):
    """Добавя текстовете към историята на bid-овете."""
    p = HIST(book)
    h = json.loads(p.read_text()) if p.exists() else {}
    for t in texts:
        h.setdefault(A.bid_of(t), t)
    p.write_text(json.dumps(h, ensure_ascii=False))


def align(t, t2):
    ow, nw = list(A.WORD.finditer(t)), list(A.WORD.finditer(t2))
    pos = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, [m.group(0) for m in ow], [m.group(0) for m in nw], autojunk=False).get_opcodes():
        if tag == 'equal':
            pos.update((ow[i1 + k].start(), nw[j1 + k].start()) for k in range(i2 - i1))
    return pos


def remap(book, lines):
    """→ (операции за db_write, {част: m върху текущия текст}, пренесени, отпаднали)."""
    cur = {}                                     # част → {bid: текст}
    for c in json.loads((A.WORK / f'{book}_marked.json').read_text()):
        cur[c['file'].split('_')[-1]] = {A.bid_of(b['text']): b['text'] for b in c['blocks']}
    remember(book, [t for v in cur.values() for t in v.values()])
    hist = json.loads(HIST(book).read_text())
    ops, docs, moved, lost = [], {}, 0, 0
    for line in lines:
        doc = json.loads(line)
        part, m = doc['id'], doc['data'].get('m', {})
        if part not in cur:                      # част от друг том (страницата е обща)
            continue
        now, upd, new = cur[part], {}, {}
        for k, v in m.items():
            bid, s = re.fullmatch(r'(.+)_(\d+)', k).groups()
            if bid in now:
                continue
            if bid not in hist:
                sys.exit(f'{part} {k}: bid-ът го няма в историята — не пипам нищо')
            old = hist[bid]
            nb = max(now, key=lambda b: difflib.SequenceMatcher(None, old[:400], now[b][:400]).ratio())
            p = align(old, now[nb]).get(int(s))
            upd[k] = {'__delete__': True}
            if p is None or A.WORD.match(now[nb], p).group(0) != v['w']:
                print(f'⚠ {part}: отпада избор за сменена дума „{v["w"]}“ ({k})')
                lost += 1
                continue
            nk = f'{nb}_{p}'
            have = new.get(nk) or m.get(nk)
            if have and have['at'] >= v['at']:
                continue
            new[nk] = v
            moved += 1
        upd.update(new)
        docs[part] = {**{k: v for k, v in m.items() if k not in upd}, **new}
        if upd:
            ops.append({'op': 'update', 'path': f'parts/{part}', 'ifVersion': doc['version'], 'data': {'m': upd}})
    return ops, docs, moved, lost


def main():
    book, src, dest = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    ops, _, moved, lost = remap(book, src.read_text().splitlines())
    dest.write_text(json.dumps(ops, ensure_ascii=False))
    print(f'пренесени {moved}, отпаднали {lost}, операции {len(ops)} → {dest}')

if __name__ == '__main__':
    main()
