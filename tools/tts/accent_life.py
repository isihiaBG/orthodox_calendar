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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import accent as A
from numbers_bg import cardinal, ordinal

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


def zapisani(book):
    """Главите на тома, които вече имат звук (assets/audio_index.json)."""
    p = A.ROOT / 'assets/audio_index.json'
    if not p.exists() or book not in BOOKS:
        return set()
    rel = str(BOOKS[book].relative_to(A.ROOT))
    return set(json.loads(p.read_text())['books'].get(rel, {}).get('parts', {}))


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


# Препратка към Писанието в скоби — „(Мат. 2:1)“, „(Пс. 23:4; Пс. 31:2)“.
# НЕ се чете (автора, 20.12.2026: накъсва словото); на екрана остава.
_REF1 = r'(?:(?:срв|вж)\. ?)?(?:[1-4] ?)?[А-Я][а-я]+\.?(?: [а-я]+)* ?\d+(?:[:–,; -]+\d+)*'
REF = re.compile(r'\s*\(\s*' + _REF1 + r'(?:\s*;\s*' + _REF1 + r')*\s*\.?\)')
# Препратка в самото изречение, само с глава — чете се с думи.
BARE = {'Бит.': 'Битие'}
_BARE = re.compile(r'(' + '|'.join(map(re.escape, BARE)) + r') (\d+)(?![\d:])')


def speak(shown):
    t = REF.sub('', shown)
    t = _BARE.sub(lambda m: f'книга {BARE[m[1]]}, {ordinal(int(m[2]), "f")} глава', t)
    t = re.sub(r'(?<![\d:–-])(\d+)(?= дни\b)', lambda m: cardinal(int(m[1])), t)
    t = re.sub(r'\s+([.,;:])', r'\1', re.sub(r'\s+', ' ', t))
    return A.speak(t)


# Записани преди забавянето (narrator_slovo, 0.92 — автора, 21.12.2026).
RECORDED = {('zhitia12', '1136'): 'narrator_1136'}
# Записани преди правилото за заключението (22.12.2026).
NO_FINALE = {('zhitia12', '1136'), ('zhitia12', '1137'), ('zhitia12', '1138')}  # = narrator + по-бавни заглавия


def blocks(z, name):
    t = z.read(name).decode()
    t = t[t.find('<body'):]
    t = re.sub(r'<a [^>]*note(\d+)\.xhtml[^>]*>.*?</a>',
               lambda m: '\ue000' + m.group(1) + '\ue001', t, flags=re.S)
    out, hymns = [], []
    for m in re.finditer(r'<(h\d|p|div)([^>]*)>(.*?)</\1>', t, re.S):
        tag, attrs, inner = m.groups()
        plain = A._plain(inner)
        if not A.WORD.search(A.NOTE.sub('', plain)):
            continue
        # Тропарите и кондаците не се четат (автора, 20.12.2026) — с края на
        # текста започва музикалният преход.
        if 'data-prayer=' in attrs:
            hymns.append(plain[:40])
            continue
        parts, sents, pos = [], [], 0
        for piece in A.split_sentences(plain):
            shown = A.NOTE.sub(r'\1', piece).strip()
            spoken = speak(A.NOTE.sub('', piece).strip())
            if not spoken:
                continue
            if parts:
                pos += 1
            parts.append(spoken)
            sents.append([pos, pos + len(spoken), shown, [int(n) for n in A.NOTE.findall(piece)]])
            pos += len(spoken)
        head = tag.startswith('h') or len(out) < 2
        out.append({'kind': 'head' if head else 'text', 'speaker': 'narrator_slovo',
                    'text': ' '.join(parts), 'sents': sents})
    if hymns:
        print(f'  {Path(name).stem}: не се четат (песнопения): {hymns}')
    return out


def apply_izbori(text, marked, izb):
    """Слага ударенията, които авторът е избрал („<bid>_<място>“ → to), върху
    маркирания текст. Връща (нов маркиран, ключовете на приложените избори)."""
    bid = A.bid_of(text)
    at, i = set(), 0
    for ch in marked:
        if i < len(text) and ch == text[i]:
            i += 1
        elif ch == A.ACUTE:
            at.add(i - 1)
        else:
            sys.exit(f'{bid}: текстът и ударенията се разминават при {i}')
    n = set()
    for m in A.WORD.finditer(text):
        e = izb.get(f'{bid}_{m.start()}')
        if not e:
            continue
        if e['w'] != m.group(0):
            sys.exit(f'{bid}_{m.start()}: изборът е за „{e["w"]}“, а там е „{m.group(0)}“')
        if text[m.start() + e['to']].lower() not in A.VOWELS:
            sys.exit(f'{bid}_{m.start()}: ударение върху съгласна в „{e["w"]}“')
        at -= set(range(m.start(), m.end()))
        at.add(m.start() + e['to'])
        n.add(f'{bid}_{m.start()}')
    return ''.join(c + (A.ACUTE if k in at else '') for k, c in enumerate(text)), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('book', choices=list(BOOKS))
    ap.add_argument('parts', nargs='+', help='номера: 1136 → index_split_1136')
    ap.add_argument('--llm', action='store_true', help='праща изреченията на DeepSeek')
    ap.add_argument('--obnovi-zapisani', action='store_true',
                    help='и записаните глави излизат наново (само по решение на автора)')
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
        bl = blocks(z, hit[0])
        # Вече записаните остават с гласа, с който са записани — иначе поправка
        # на едно парче би излязла с друго темпо.
        for x in bl:
            x['speaker'] = RECORDED.get((a.book, p), x['speaker'])
        # Заключителното изречение (+ „Амин.“ след него) — вид 'finale' в
        # eleven.py: по-бавно и по-изразително (автора, 22.12.2026). Вече
        # записаните — не, докато авторът не реши (иначе тихо презаписване).
        last = next((x for x in reversed(bl) if x['kind'] == 'text'), None)
        if last and (a.book, p) not in NO_FINALE:
            f = max((i for i, sn in enumerate(last['sents']) if len(sn[2]) >= 25), default=None)
            if f is not None:
                last['finale'] = f
        chapters.append((Path(hit[0]).stem, bl))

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
        with ThreadPoolExecutor(8) as ex:
            for k, res in enumerate(ex.map(lambda b: A.ask(key, b), batches), 1):
                if not res:
                    print('  ⚠ партида без отговор — пусни пак')
                for bid, v in res.items():
                    llm.setdefault(bid, {}).update(v)
                    cache[bid] = {str(s): i for s, i in llm[bid].items()}
                cache_p.write_text(json.dumps(cache, ensure_ascii=False))
                print(f'  {k}/{len(batches)}', flush=True)
    # И без --llm: отговорите са в кеша сурови, а без уеднаквяването повторното
    # пускане връща отхвърлените („Йеро́ним“) — мълчаливо.
    if llm:
        A.consensus(chapters, dic, llm)
        todo, pend, n = pass_()

    # Изборите на автора от страницата за преглед (apply_izbori.py ги сваля).
    izb_p = A.WORK / f'{a.book}_izbori.json'
    if izb_p.exists():
        # Броят се различните ключове: еднакъв абзац („Памет на двадесет и пети
        # декември“ в трите слова) има един и същ bid и изборът важи и за трите.
        izb, used = json.loads(izb_p.read_text()), set()
        for f, bl in chapters:
            for b in bl:
                b['marked'], ks = apply_izbori(b['text'], b['marked'], izb)
                used |= ks
        # Изборите за ДРУГИ, вече готови части на тома (не пускани сега) не се броят —
        # иначе нова част в том с прегледана (01: 004 → 021–023) спира всичко (25.12.2026).
        out_p0 = A.WORK / f'{a.book}_marked.json'
        sega = {f for f, _ in chapters}
        drugi = {A.bid_of(b['text']) for c in (json.loads(out_p0.read_text()) if out_p0.exists() else [])
                 if c['file'] not in sega for b in c['blocks']}
        nashi = {k for k in izb if k.rsplit('_', 1)[0] not in drugi or k in used}
        print(f'изборите на автора: {len(used)} от {len(nashi)} (за другите части на тома: {len(izb) - len(nashi)})')
        if len(used) != len(nashi):
            sys.exit('⚠ има избори за текст, който вече го няма — пусни remap_izbori.py')

    out_p = A.WORK / f'{a.book}_marked.json'
    old = json.loads(out_p.read_text()) if out_p.exists() else []
    # Вече записаните глави (assets/audio_index.json) пазят текста си за гласа:
    # уеднаквяването на модела (A.consensus) гласува в целия том и нова глава
    # обръща мнозинството — в 01/023 се върна „ви́дя“ при поправено от автора
    # „видя́“ (27.12.2026). Абзац с непроменен текст остава, както е записан;
    # сменен (fix_life) — излиза наново. --obnovi-zapisani — само по решение на автора.
    zap = zapisani(a.book)
    if zap and not a.obnovi_zapisani:
        stari = {A.bid_of(b['text']): b['marked'] for c in old if c['file'] in zap for b in c['blocks']}
        pazeni = 0
        for f, bl in chapters:
            if f not in zap:
                continue
            for b in bl:
                m = stari.get(A.bid_of(b['text']))
                if m is not None and m != b['marked']:
                    b['marked'] = m
                    pazeni += 1
        if pazeni:
            print(f'записаните глави: запазени {pazeni} абзаца (текстът им за гласа не се пипа)')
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
