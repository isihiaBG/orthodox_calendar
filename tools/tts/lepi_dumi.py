#!/usr/bin/env python3
"""Одобрени думи от пробите → на много места в главата, без нов запис (28.12.2026).

    python3 lepi_dumi.py <книга> <глава> <спец.json> <име>
спец.json: [{"staro": "светѝи", "novo": "све-ти́", "izt": [2, "А"], "izt_otk": "на све-ти́ Игна́тий",
             "kade": "<откъс от днешния текст за гласа около думата>" | "vsichki": true}]
- izt — пробата (n, буква) от work/probi_*.json; izt_otk — откъс от пробата, в който novo е точно веднъж;
- kade — едно място (откъсът е единствен в главата, staro е в него веднъж);
  vsichki — всяко отделно срещане на staro (като цяла дума; и с главна буква).
Всяко засегнато парче се сглобява от стария си звук + думите от пробите (шевове в средата на
паузите, 4 ms преливане, силата — изравнена по звучащото, както krapka_duma.py) и ляга в кеша
под ключа на НОВИЯ си текст. eleven.py после го взима от кеша сам, щом правилата дават същия
текст (иначе ELEVEN_SAMO_KESH=1 спира). Нищо не се плаща. Пише work/lepi_<име>.json:
{номер на парче: очакван нов текст} — за сверка след смяната на правилата."""
import array, glob, hashlib, json, math, os, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); os.chdir(HERE)
import eleven as E, udarenie_ot_zvuka as U

R = E.RATE
book, ch, specf, name = sys.argv[1:5]
SPEC = json.loads(Path(specf).read_text())
os.environ['ELEVEN_SAMO_KESH'] = '1'
calls = U.collect(book, ch)
PROBI = {}
for f in glob.glob(str(E.WORK / 'probi_*.json')):
    for p in json.loads(Path(f).read_text()):
        PROBI.setdefault((Path(f).stem, p['n'], p['lab']), p)


def proba(izt):
    hit = [p for (f, n, lab), p in PROBI.items() if n == izt[0] and lab == izt[1] and f == izt[2]] if len(izt) > 2 \
        else [p for (f, n, lab), p in PROBI.items() if n == izt[0] and lab == izt[1] and f == f'probi_{name}']
    assert len(hit) == 1, f'пробата {izt}: {len(hit)}'
    return hit[0]


from lepi_lib import load, granici, rms, zv, fade, lepi, lepi_tochno, duma_re, smp   # noqa: E402


# местата: парче → [(поз., staro, novo, проба, поз. в пробата)]
mesta = {}
for s in SPEC:
    p = proba(s['izt'])
    seg = p['seg']
    assert seg.count(s['izt_otk']) == 1, f'izt_otk „{s["izt_otk"]}“ е {seg.count(s["izt_otk"])} пъти в пробата'
    o = seg.index(s['izt_otk']); r = re.compile(duma_re(s['novo']).pattern, re.I).search(s['izt_otk'])
    assert r, f'„{s["novo"]}“ не е в izt_otk'
    sp_i = o + r.start()
    varianti = [(s['staro'], s['novo'])]
    if s.get('vsichki') and s['staro'][0].islower():
        varianti.append((s['staro'][0].upper() + s['staro'][1:], s['novo'][0].upper() + s['novo'][1:]))
    nameri = 0
    for ci, c in enumerate(calls):
        t = c[0]
        if s.get('vsichki'):
            for st_, nv in varianti:
                for mm in duma_re(st_).finditer(t):
                    mesta.setdefault(ci, []).append((mm.start(), st_, nv, p, sp_i)); nameri += 1
        elif s['kade'] in t:
            assert t.count(s['kade']) == 1
            mm = list(duma_re(s['staro']).finditer(s['kade']))
            assert len(mm) == 1, f'„{s["staro"]}“ е {len(mm)} пъти в „{s["kade"]}“'
            mesta.setdefault(ci, []).append((t.index(s['kade']) + mm[0].start(), s['staro'], s['novo'], p, sp_i)); nameri += 1
    # еднаквите парчета (един и същ звук) се броят по веднъж
    print(f'{s["staro"]} → {s["novo"]}: {nameri} места', flush=True)
    assert nameri, 'няма нито едно място'

out, gotovi = {}, {}
for ci in sorted(mesta):
    text, pcm, al, kind, spk = calls[ci]
    if text in gotovi:            # същото парче другаде в главата — вече е сглобено
        out[ci] = gotovi[text]; continue
    ms = sorted(mesta[ci], key=lambda x: -x[0])       # отдясно наляво: левите места не мърдат
    poz = [x[0] for x in ms]
    assert len(set(poz)) == len(poz), f'парче {ci}: две поправки на едно място'
    nt, tal, tp, gs = text, al, pcm, []
    for pos, st_, nv, p, si in ms:
        sal, spp = load(p['h'])
        assert ''.join(sal['chars']) == p['seg']
        assert nt[pos:pos + len(st_)] == st_
        if p.get('metod') == 'tochno':   # пробата е слушана с точното лепене — лепи се със същото
            jd = p.get('jadro'); jd = (nv.rindex(jd), nv.rindex(jd) + len(jd)) if jd else None
            tal, tp, g, _ = lepi_tochno(tal, tp, pos, len(st_), sal, spp, si, nv, jd)
        else:
            tal, tp, g = lepi(tal, tp, pos, len(st_), sal, spp, si, nv)
        nt = nt[:pos] + nv + nt[pos + len(st_):]
        gs.append(g)
    assert ''.join(tal['chars']) == nt
    h = hashlib.sha1(json.dumps([E.VOICES[spk]['voice_id'], E.MODEL, E.settings(spk, kind, nt), E.SEED, nt],
                                ensure_ascii=False).encode()).hexdigest()[:20]
    if (E.CACHE / f'{h}.pcm').exists():
        print(f'  ℹ парче {ci}: под новия ключ вече има звук — презаписвам със сглобката')
    (E.CACHE / f'{h}.pcm').write_bytes(tp)
    (E.CACHE / f'{h}.json').write_text(json.dumps(tal, ensure_ascii=False))
    out[ci] = gotovi[text] = nt
    print(f'  парче {ci}: {len(ms)} думи, сила ×{gs}, {len(pcm) / 2 / R:.2f} → {len(tp) / 2 / R:.2f} s, ключ {h}')
(E.WORK / f'lepi_{name}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1))
print('ГОТОВО', len(out), 'парчета →', E.WORK / f'lepi_{name}.json')
