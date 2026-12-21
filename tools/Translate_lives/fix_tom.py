#!/usr/bin/env python3
"""Поправка на превода в том на Жития БЕЗ звук (21.12.2026).

    python3 fix_tom.py 01 "старо" "ново"

Извор (work/<том>/translated/*.json) → 04_build_epub → сверка → assets/books
→ lives_index. Спира, без да пише, ако старото не се среща точно веднъж или
ако томът се различава от досегашния повече от в една глава.
⚠ За томове със звук (виж tools/tts/accent_life.py BOOKS и *_marked.json)
— tools/tts/fix_life.py: там се пренасят и ударенията и изборите на автора.
"""
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

TL = Path(__file__).resolve().parent
ROOT = TL.parents[1]


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    vol, old, new = sys.argv[1].zfill(2), sys.argv[2], sys.argv[3]
    if (ROOT / 'tools/tts/work' / f'zhitia{vol}_marked.json').exists():
        sys.exit(f'⚠ Том {vol} има звук — ползвай tools/tts/fix_life.py')
    src = [p for p in (TL / 'work').glob(f'{vol}(*/translated/*.json') if old in p.read_text()]
    n = sum(p.read_text().count(old) for p in src)
    if n != 1:
        sys.exit(f'в извора „{old}“ се среща {n} пъти (трябва 1)')
    epub = next((ROOT / 'assets/books').glob(f'Жития на светиите - {vol}(*.epub'))
    bak = Path.home() / 'claude-tmp' / time.strftime('bak_tom_%Y%m%d_%H%M%S')
    bak.mkdir(parents=True)
    for p in (src[0], epub, ROOT / 'assets/lives_index.json'):
        shutil.copy2(p, bak)
    src[0].write_text(src[0].read_text().replace(old, new))
    r = subprocess.run([sys.executable, 'scripts/04_build_epub.py', '--vol', vol],
                       cwd=TL, capture_output=True, text=True)
    if r.returncode:
        shutil.copy2(bak / src[0].name, src[0])
        sys.exit(f'сглобяването спря (изворът е върнат): {r.stderr[-1500:]}')
    built = TL / 'Output' / epub.name
    x, y = zipfile.ZipFile(epub), zipfile.ZipFile(built)
    diff = [f for f in sorted({*x.namelist(), *y.namelist()})
            if f not in x.namelist() or f not in y.namelist() or x.read(f) != y.read(f)]
    if len(diff) != 1:
        sys.exit(f'⚠ томът се различава на {len(diff)} места, НЕ е копиран: {diff}\nбекъп: {bak}')
    shutil.copy2(built, epub)
    r = subprocess.run([sys.executable, 'tools/build_lives_index.py'], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'⚠ lives_index не се построи: {r.stderr[-800:]}\nбекъп: {bak}')
    print(f'✓ {src[0].name} → {diff[0]}; бекъп {bak}')


if __name__ == '__main__':
    main()
