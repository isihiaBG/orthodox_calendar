#!/usr/bin/env python3
"""Данните за страницата „Преглед на ударенията“ (20.12.2026).

    python3 review_life.py zhitia12 <изходна папка>      # → data.json

Един запис на абзац: p част, t заглавие, b bid, k вид, x текст БЕЗ ударения,
w думите [начало, дума, вид, ударение, суров отговор на DeepSeek].
вид: 0 от речниците · 1 непозната (DeepSeek) · 2 двузначна (DeepSeek);
ударение −1 = още няма. Суровият отговор е различен от ударението само когато
accent.consensus е уеднаквил думата с останалите ѝ срещания.
"""
import json
import sys
from pathlib import Path

import accent as A
import accent_life as L


def main():
    book, dest = sys.argv[1], Path(sys.argv[2])
    words, phrases = A.load_accents()
    dic = A.load_dict()
    acc = ({**L.phone_words(dic, words), **words}, phrases)
    cache = json.loads((A.WORK / f'{book}_llm.json').read_text())
    out = []
    for c in json.loads((A.WORK / f'{book}_marked.json').read_text()):
        for b in c['blocks']:
            text, marked, bid = b['text'], b['marked'], A.bid_of(b['text'])
            at, i = set(), 0                     # места на ударените гласни в text
            for ch in marked:
                if i < len(text) and ch == text[i]:
                    i += 1
                elif ch == A.ACUTE:
                    at.add(i - 1)
                else:
                    sys.exit(f'{c["file"]}: текстът и ударенията се разминават при {i}')
            kinds = {s: 2 if amb else 1 for s, _, amb in A.mark(text, acc, dic)[1]}
            raw = cache.get(bid, {})
            ws = []
            for m in A.WORD.finditer(text):
                s, w = m.start(), m.group(0)
                if A.vowel_count(w) < 2 and s not in kinds:
                    continue
                idx = next((k for k in range(len(w)) if s + k in at), -1)
                ws.append([s, w, kinds.get(s, 0), idx, raw.get(str(s), -1)])
            out.append({'p': c['file'].split('_')[-1], 't': c['blocks'][0]['text'],
                        'b': bid, 'k': b['kind'], 'x': text, 'w': ws})
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'data.json').write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in out) + '\n]')
    allw = [w for r in out for w in r['w']]
    print(f'абзаци {len(out)}, думи {len(allw)}, от DeepSeek {sum(w[2] > 0 and w[3] >= 0 for w in allw)}, '
          f'без ударение {sum(w[3] < 0 for w in allw)}')


if __name__ == '__main__':
    main()
