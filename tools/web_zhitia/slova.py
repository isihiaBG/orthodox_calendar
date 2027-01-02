"""Томът „Слова и поучения“ (свт. Димитрий Ростовски) за сайта — автора, 02.01.2027.

Текстовете са тези от assets/db/lives_plus.db (книгите nepe/pril/vosk), които приложението показва в
„Слова за деня“ и в тринайсетия том на „Месецослов“. Излизат като житията: tekst/slova/<id>.json и
sadarjanie/13.json = {"z": {id: {"t": заглавие, "e": стих}}, "r": {църковна година: [[ММДД, id], …]}}.
Редът по години — slova_red.json (slova_red_test.dart, през сметката на самото приложение).
"""
import json
import re
import sqlite3

NOMER = 13


def _razdeli(title):
    """„Поучение за … („стихът“ (Лук. 2:21))“ → заглавието и стихът поотделно."""
    m = re.match(r'^(.*?) \((„.*)\)$', title)
    return (m.group(1), m.group(2)) if m else (title, '')


def _blokove(body, source):
    b = []
    for klas, h in re.findall(r'<p(?: class="([^"]*)")?>(.*?)</p>', body, re.S):
        h = re.sub(r'\s+', ' ', re.sub(r'</?a\b[^>]*>', '', h)).strip()      # библейските връзки — само текст
        ostanali = set(re.findall(r'</?(\w+)', h)) - {'i', 'b'}
        if ostanali:
            raise SystemExit(f'⚠ непознати тагове в слово: {ostanali}')
        if h:
            b.append(['z' if klas == 'memorydate' else 'p', h])
    for u in source.split():
        b.append(['z', f'Източник: <a href="{u}" rel="noopener">{u}</a>'])
    return b


def napravi(out, root, tuk):
    c = sqlite3.connect(f'file:{root}/assets/db/lives_plus.db?mode=ro', uri=True)
    red = json.loads((tuk / 'slova_red.json').read_text())
    (out / 'tekst' / 'slova').mkdir(parents=True)
    z = {}
    for id_, title, body, source in c.execute(
            "SELECT id, title_bg, body, source FROM slova WHERE book IN ('nepe','pril','vosk') ORDER BY id"):
        t, stih = _razdeli(title)
        z[id_] = {'t': t, **({'e': stih} if stih else {})}
        b = _blokove(body, source)
        # Нищо от текста не бива да се изгуби тихо.
        goli = lambda s: re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', s))
        if goli(body) != ''.join(goli(h) for k, h in b if not h.startswith('Източник: <a')):
            raise SystemExit(f'⚠ {id_}: текстът не съвпада с базата')
        (out / 'tekst' / 'slova' / f'{id_}.json').write_text(
            json.dumps({'t': t, 'p': stih, 'b': b, 'n': {}}, ensure_ascii=False, separators=(',', ':')))
    for g, spisak in red.items():
        nepoznati = {i for _, i in spisak} - set(z)
        if nepoznati:
            raise SystemExit(f'⚠ slova_red.json ({g}) е стар: {nepoznati} — пусни slova_red_test.dart')
    (out / 'sadarjanie' / f'{NOMER}.json').write_text(
        json.dumps({'z': z, 'r': red}, ensure_ascii=False, separators=(',', ':')))
    return len(z)
