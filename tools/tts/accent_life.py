#!/usr/bin/env python3
"""Ударения за слова и жития от томовете — за ElevenLabs (20.12.2026).

    python3 accent_life.py zhitia12 1136 1137 1138          # само речниците, нищо не се праща
    python3 accent_life.py zhitia12 1136 1137 1138 --llm    # и DeepSeek за останалите

Същите правила като accent.py („Разговори…“): accents.txt → общият речник, ако
думата е еднозначна → моделът по смисъл. Между тях, само за думи, които общият
речник НЕ познава, влиза и полето „ударение:“ от речника на телефона (без
редовете с условие) — поправките на автора. accents.txt не се пипа.

Изход: work/<книга>_marked.json (форматът на eleven.py; вече сложените части се
заменят, другите остават) и work/<книга>_<част>_pregled.txt — за автора.
"""
import argparse
import html
import json
import re
import sys
import zipfile
from pathlib import Path

import accent as A

# ⚠ Не се внася от phone_to_accents.py — той се изпълнява още при внасянето.
PHONE = A.ROOT / 'assets/speech/phone_accents.txt'


def idx(w):
    caps = [i for i, c in enumerate(w) if c.isupper() and c.lower() in A.VOWELS]
    if len(caps) == 2 and caps[0] == 0:
        caps = caps[1:]
    return caps[0] if len(caps) == 1 else None


BOOKS = {}
for _f in sorted((A.ROOT / 'assets/books').glob('Жития на светиите - *.epub')):
    BOOKS['zhitia' + re.search(r' - (\d\d)\(', _f.name).group(1)] = _f


def phone_words(dic, words):
    """Ударенията на автора от речника на телефона — само безусловните и
    непротиворечивите, за думи извън двата речника."""
    out, bad = {}, set()
    for line in PHONE.read_text().splitlines():
        if line.startswith('#') or 'ударение:' not in line:
            continue
        if re.search(r'\|\s*(главна|малка|преди:|след:)', line):
            continue
        x = re.search(r'ударение:\s*(\S+)', line).group(1)
        w, i = x.lower(), idx(x)
        if i is None or not A.WORD.fullmatch(x) or w in dic or w in words:
            continue
        if out.get(w, i) != i:
            bad.add(w)
        out[w] = i
    return {w: i for w, i in out.items() if w not in bad}


def blocks(z, name):
    t = z.read(name).decode()
    t = t[t.find('<body'):]
    t = re.sub(r'<a [^>]*note(\d+)\.xhtml[^>]*>.*?</a>',
               lambda m: '\ue000' + m.group(1) + '\ue001', t, flags=re.S)
    out, csl = [], 0
    for m in re.finditer(r'<(h\d|p|div)([^>]*)>(.*?)</\1>', t, re.S):
        tag, attrs, inner = m.groups()
        plain = A._plain(inner)
        if not A.WORD.search(A.NOTE.sub('', plain)):
            continue
        if 'data-prayer="csl"' in attrs:
            csl += 1
            continue
        parts, sents, pos = [], [], 0
        for piece in A.split_sentences(plain):
            shown = A.NOTE.sub(r'\1', piece).strip()
            spoken = A.speak(A.NOTE.sub('', piece).strip())
            if not spoken:
                continue
            if parts:
                pos += 1
            parts.append(spoken)
            sents.append([pos, pos + len(spoken), shown, [int(n) for n in A.NOTE.findall(piece)]])
            pos += len(spoken)
        head = tag.startswith('h') or 'data-prayer="head"' in attrs or len(out) < 2
        out.append({'kind': 'head' if head else 'text', 'speaker': 'narrator',
                    'text': ' '.join(parts), 'sents': sents})
    if csl:
        print(f'  ⚠ {name}: пропуснати църковнославянски блокове: {csl}')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('book', choices=list(BOOKS))
    ap.add_argument('parts', nargs='+', help='номера: 1136 → index_split_1136')
    ap.add_argument('--llm', action='store_true', help='праща изреченията на DeepSeek')
    a = ap.parse_args()
    words, phrases = A.load_accents()
    dic = A.load_dict()
    ph = phone_words(dic, words)
    accents = ({**ph, **words}, phrases)
    z = zipfile.ZipFile(BOOKS[a.book])
    chapters = []
    for p in a.parts:
        hit = [n for n in z.namelist() if n.endswith(f'/index_split_{p}.xhtml')]
        if len(hit) != 1:
            sys.exit(f'{p}: намерени {len(hit)} файла')
        chapters.append((Path(hit[0]).stem, blocks(z, hit[0])))

    cache_p = A.WORK / f'{a.book}_llm.json'
    cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
    llm = {b: {int(s): i for s, i in v.items()} for b, v in cache.items()}

    def pass_():
        todo, pend_all, n = [], {}, 0
        for f, bl in chapters:
            for b in bl:
                bid = A.bid_of(b['text'])
                b['marked'], pend = A.mark(b['text'], accents, dic, llm.get(bid))
                n += sum(A.vowel_count(m.group(0)) > 1 for m in A.WORD.finditer(b['text']))
                for s, w, amb in pend:
                    pend_all.setdefault(f, []).append((w, amb, b['text'][max(0, s - 45):s + len(w) + 45]))
                if pend:
                    todo.append((bid, b['text'], [(s, w) for s, w, _ in pend]))
        return todo, pend_all, n

    todo, pend, n = pass_()
    if a.llm and todo:
        key, batch, size, batches = A.api_key(), [], 0, []
        for it in todo:
            if batch and size + len(it[1]) > 3000:
                batches.append(batch); batch, size = [], 0
            batch.append(it); size += len(it[1])
        batches.append(batch)
        for k, b in enumerate(batches, 1):
            for bid, v in A.ask(key, b).items():
                llm.setdefault(bid, {}).update(v)
                cache[bid] = {str(s): i for s, i in llm[bid].items()}
            cache_p.write_text(json.dumps(cache, ensure_ascii=False))
            print(f'  {k}/{len(batches)}', flush=True)
        A.consensus(chapters, dic, llm)
        todo, pend, n = pass_()

    out_p = A.WORK / f'{a.book}_marked.json'
    old = json.loads(out_p.read_text()) if out_p.exists() else []
    new = {f: bl for f, bl in chapters}
    merged = [c for c in old if c['file'] not in new] + [{'file': f, 'blocks': bl} for f, bl in chapters]
    out_p.write_text(json.dumps(merged, ensure_ascii=False, indent=1))
    tot = sum(map(len, pend.values()))
    print(f'многосрични думи: {n}; без ударение: {tot} ({tot / max(n, 1):.1%})')
    for f, bl in chapters:
        ps = pend.get(f, [])
        chars = sum(len(b['marked']) for b in bl)
        print(f'  {f}: знаци за гласа {chars}; двузначни {sum(x[1] for x in ps)}; непознати {sum(not x[1] for x in ps)}')
        (A.WORK / f'{a.book}_{f.split("_")[-1]}_pregled.txt').write_text(
            '\n\n'.join(b['marked'] for b in bl) + '\n\n— БЕЗ УДАРЕНИЕ —\n' +
            '\n'.join(f'{w}{" (двузначна)" if amb else ""}: …{c}…' for w, amb, c in ps) + '\n')


if __name__ == '__main__':
    main()
