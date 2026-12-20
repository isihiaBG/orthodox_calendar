#!/usr/bin/env python3
"""Сваля изборите на автора от страницата за преглед в work/<книга>_izbori.json
и пуска accent_life.py, който ги слага в маркирания текст (21.12.2026).

    python3 apply_izbori.py zhitia12 <db_list файл .jsonl>

Първо remap_izbori.py: тук избор за bid, който вече го няма, е грешка.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import accent as A


def main():
    book, src = sys.argv[1], Path(sys.argv[2])
    chapters = json.loads((A.WORK / f'{book}_marked.json').read_text())
    bids = {A.bid_of(b['text']) for c in chapters for b in c['blocks']}
    izb = {}
    for line in src.read_text().splitlines():
        for k, v in json.loads(line)['data'].get('m', {}).items():
            if re.fullmatch(r'(.+)_\d+', k)[1] not in bids:
                sys.exit(f'{k}: стар текст — първо remap_izbori.py')
            izb[k] = v
    (A.WORK / f'{book}_izbori.json').write_text(json.dumps(izb, ensure_ascii=False, indent=0))
    parts = [c['file'].split('_')[-1] for c in chapters]
    subprocess.run([sys.executable, 'accent_life.py', book, *parts], check=True, cwd=Path(__file__).parent)


if __name__ == '__main__':
    main()
