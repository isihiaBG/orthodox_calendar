#!/usr/bin/env python3
"""Сваля изборите на автора от страницата за преглед в work/<книга>_izbori.json
и пуска accent_life.py, който ги слага в маркирания текст (21.12.2026).

    python3 apply_izbori.py zhitia12 <db_list файл .jsonl>

Изборите за стар текст се пренасят по думите (remap_izbori.remap).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import accent as A
import remap_izbori as R


def main():
    book, src = sys.argv[1], Path(sys.argv[2])
    chapters = json.loads((A.WORK / f'{book}_marked.json').read_text())
    # Изборите за стар текст се пренасят тук (remap_izbori), не само в страницата.
    _, docs, moved, lost = R.remap(book, src.read_text().splitlines())
    print(f'пренесени при свалянето: {moved}, отпаднали: {lost}')
    izb = {k: v for m in docs.values() for k, v in m.items()}
    (A.WORK / f'{book}_izbori.json').write_text(json.dumps(izb, ensure_ascii=False, indent=0))
    parts = [c['file'].split('_')[-1] for c in chapters]
    subprocess.run([sys.executable, 'accent_life.py', book, *parts], check=True, cwd=Path(__file__).parent)


if __name__ == '__main__':
    main()
