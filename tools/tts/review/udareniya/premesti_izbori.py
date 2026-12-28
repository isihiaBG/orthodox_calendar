#!/usr/bin/env python3
"""Пренася изборите на автора към новите ключове след поправка на текста.

Ключът на избор в страницата е „<bid на абзаца>_<място на думата>“. fix_life
сменя bid на поправения абзац (и местата след поправката) — без пренасяне
изборите в този абзац изчезват от страницата (автора, 28.12.2026: „всеки път
като направя корекция ми се губят всички поправки по ударенията“).

  python3 premesti_izbori.py <износ на parts/<част> (db_get as_file)> <стар data.json> <нов data.json>
→ печата {"m": {...}} за db_write merge върху parts/<част>.
Думите се съпоставят по реда им (difflib); избор за дума, която вече я няма, отпада.
"""
import difflib, json, sys
dump, star, nov = sys.argv[1:4]
L = [l for l in open(dump).read().splitlines() if '{' in l]
m = json.loads(L[0][L[0].index('{'):])['data']['m']
S, N = json.load(open(star)), json.load(open(nov))
nb = {x['b'] for x in N}
out, lost = {}, []
for i, (a, b) in enumerate(zip(S, N)):
    if a['b'] == b['b'] or b['b'] in {x['b'] for x in S}:
        continue
    sm = difflib.SequenceMatcher(None, [w[1] for w in a['w']], [w[1] for w in b['w']], autojunk=False)
    mp = {}
    for x, y, n in sm.get_matching_blocks():
        for k in range(n):
            mp[a['w'][x + k][0]] = b['w'][y + k]
    for w in a['w']:
        k = a['b'] + '_' + str(w[0])
        if k not in m: continue
        e = m[k]
        if w[0] not in mp: lost.append(e['w']); continue
        t = mp[w[0]]
        out[b['b'] + '_' + str(t[0])] = {**e, 'ds': t[3], 'raw': t[4]}
assert len(S) == len(N), 'броят на абзаците се е сменил — пренеси на ръка'
print(json.dumps({'m': out}, ensure_ascii=False))
print(f'пренесени {len(out)}; отпаднали (думата я няма): {lost}', file=sys.stderr)
