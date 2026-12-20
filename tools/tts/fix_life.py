#!/usr/bin/env python3
"""Поправка на превода в слово от томовете, което вече е с ударения (20.12.2026).

    python3 fix_life.py zhitia12 1136 "Да Го изоблича" "Да Я изоблича"

Извор → том → assets/books → ударения → data.json за страницата за преглед.
`bid` е от текста, а местата са отмествания в него: затова отговорите на
DeepSeek се пренасят на новия bid. Изборите на автора в страницата (parts/<част>)
са със същите ключове — накрая се изписва кои ключове как се сменят (--izbori
файл с досегашното m → печата новото).
Спира, без да пише, ако старото не се среща точно веднъж.
"""
import argparse
import difflib
import json
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import accent as A
import accent_life as L
import remap_izbori as R

TL = A.ROOT / 'tools/Translate_lives'


def run(*cmd, cwd):
    r = subprocess.run([sys.executable, *cmd], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'{cmd[0]}: {r.stdout[-800:]}{r.stderr[-1500:]}')
    return r.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('book', choices=list(L.BOOKS))
    ap.add_argument('part')
    ap.add_argument('old')
    ap.add_argument('new')
    ap.add_argument('--izbori', help='json с досегашното m на частта')
    a = ap.parse_args()
    vol, epub = a.book[-2:], L.BOOKS[a.book]

    src = [p for p in (TL / 'work').glob(f'{vol}(*/translated/*_{a.part}_p*.json')
           if a.old in p.read_text()]
    n = sum(p.read_text().count(a.old) for p in src)
    if n != 1:
        sys.exit(f'в извора „{a.old}“ се среща {n} пъти (трябва 1)')
    mp, cp = A.WORK / f'{a.book}_marked.json', A.WORK / f'{a.book}_llm.json'
    hit = [b['text'] for c in json.loads(mp.read_text()) if c['file'].endswith('_' + a.part)
           for b in c['blocks'] if a.old in b['text']]
    if len(hit) != 1 or hit[0].count(a.old) != 1:
        sys.exit(f'в текста за гласа „{a.old}“ е в {len(hit)} абзаца (трябва 1, веднъж)')
    t = hit[0]
    at = t.index(a.old)
    t2 = t.replace(a.old, a.new)
    ob, nb = A.bid_of(t), A.bid_of(t2)

    # Думите се съпоставят по реда им (difflib): и вътре в сменения откъс
    # непроменената дума пази отговора си („прие́х“ се губеше).
    ow, nw = list(A.WORD.finditer(t)), list(A.WORD.finditer(t2))
    pos = {}
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, [m.group(0) for m in ow], [m.group(0) for m in nw], autojunk=False).get_opcodes():
        if tag == 'equal':
            pos.update((ow[i1 + k].start(), nw[j1 + k].start()) for k in range(i2 - i1))

    def move(s):
        """Новото място; None — думата я няма в новия текст."""
        return pos.get(s)

    bak = Path.home() / 'claude-tmp' / time.strftime('bak_fix_%Y%m%d_%H%M%S')
    bak.mkdir(parents=True)
    for p in (src[0], mp, cp, epub, A.ROOT / 'assets/lives_index.json'):
        shutil.copy2(p, bak)

    R.remember(a.book, [b['text'] for c in json.loads(mp.read_text()) for b in c['blocks']])
    src[0].write_text(src[0].read_text().replace(a.old, a.new))
    run('scripts/04_build_epub.py', '--vol', vol, cwd=TL)
    built = TL / 'Output' / epub.name
    x, y = zipfile.ZipFile(epub), zipfile.ZipFile(built)
    diff = [f for f in sorted({*x.namelist(), *y.namelist()})
            if f not in x.namelist() or f not in y.namelist() or x.read(f) != y.read(f)]
    if [Path(f).stem for f in diff] != [f'index_split_{a.part}']:
        sys.exit(f'томът се различава и другаде, не е копиран: {diff}\nбекъп: {bak}')
    shutil.copy2(built, epub)
    run('tools/build_lives_index.py', cwd=A.ROOT)

    cache = json.loads(cp.read_text())
    cache[nb] = {str(move(int(s))): i for s, i in cache.get(ob, {}).items() if move(int(s)) is not None}
    cp.write_text(json.dumps(cache, ensure_ascii=False))
    # Свалените избори на автора (apply_izbori.py) — на новия bid, иначе
    # accent_life.py спира (изборът е за текст, който вече го няма).
    ip = A.WORK / f'{a.book}_izbori.json'
    if ip.exists():
        izb, out = json.loads(ip.read_text()), {}
        for k, v in izb.items():
            b, s = re.fullmatch(r'(.+)_(\d+)', k).groups()
            if b != ob:
                out[k] = v
            elif move(int(s)) is None:
                print('⚠ отпада свален избор за сменена дума:', k, v['w'])
            else:
                out[f'{nb}_{move(int(s))}'] = v
        ip.write_text(json.dumps(out, ensure_ascii=False, indent=0))
    parts = [c['file'].split('_')[-1] for c in json.loads(mp.read_text())]
    print(run('accent_life.py', a.book, *parts, cwd=A.ROOT / 'tools/tts'))
    print(run('review_life.py', a.book, 'review/udareniya', cwd=A.ROOT / 'tools/tts'))
    print(f'bid {ob} → {nb}; бекъп {bak}')
    if a.izbori:
        m = json.loads(Path(a.izbori).read_text())
        out = {}
        for k, v in m.items():
            b, s = re.fullmatch(r'(.+)_(\d+)', k).groups()
            if b != ob:
                out[k] = v
            elif move(int(s)) is None:
                print('⚠ отпада избор за сменена дума:', k, v)
            else:
                out[f'{nb}_{move(int(s))}'] = v
        print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
