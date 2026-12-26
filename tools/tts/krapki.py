#!/usr/bin/env python3
"""Одобрени проби → кръпки в записа на глава (23.12.2026).

    python3 krapki.py <книга> <глава> <избор.json>
избор.json: [{h, seg, nw, duma, st, ci}] — пробите (както ги пише probi.py), които
авторът е одобрил. Прави:
  1. старите парчета (каквото е качено: с кръпките, без правилата за „ъ“);
  2. правилото за SLOVO_FIX — най-малкият откъс около поправката, единствен в главата;
  3. новите парчета: изреченията от пробите, вмъкнати в паузите (паузите се пазят);
  4. work/eleven_cache/krapka_<ключ>_<парче>.pcm/json.
Разговори: правилата отиват най-отпред в INSERT_FIX и са единствени във всички глави (24.12.2026).
Изписва правилата и PINS — правилата се добавят в eleven.py на ръка в SLOVO_FIX_GLAVA[(книга, глава)] (най-отпред), PINS — най-отпред (с
коментар: кой, кога). Нищо не се плаща.
"""
import difflib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleven as E                 # noqa: E402
import udarenie_ot_zvuka as U      # noqa: E402

R = 24000
RAZGOVORI = ['title'] + [f'c{i:02d}' for i in range(1, 18)] + ['notes']
SLOVA = [('zhitia12', 'index_split_1136'), ('zhitia12', 'index_split_1137'),
         ('zhitia12', 'index_split_1138'), ('zhitia01', 'index_split_004')]


def bez_yer():
    yer = set(b for a, b in E.YER_LOCAL) | set(g for a, b in E.YER_WORDS for g in (b, b[0].upper() + b[1:]))
    E.SLOVO_FIX[:] = [(p, n) for p, n in E.SLOVO_FIX if n not in yer]


def vhodove(book, name):
    """→ [(вход за insert_fix, изпратен текст)] по реда на парчетата."""
    out, orig_if, orig_s = [], E.insert_fix, E.synth
    def spy(text, extra=()):
        r = orig_if(text, extra)
        if extra or book == 'razgovori':   # в Разговори местните правила са в INSERT_FIX (extra е празно)
            out.append((text, r[0]))
        return r
    def rec(k, sp, text, b, prev='', nxt='', kind=None):
        n = len(text)
        return b'\0\0' * (240 * max(1, n)), {'chars': list(text), 'start': [i * .01 for i in range(n)], 'end': [i * .01 + .01 for i in range(n)]}
    E.insert_fix, E.synth = spy, rec
    E.OUT = Path('/tmp/claude-1000/krapki_out')
    ch = next(c for c in json.loads((E.WORK / f'{book}_marked.json').read_text()) if c['file'] == name)
    sent = []
    E.synth = lambda k, sp, text, b, prev='', nxt='', kind=None: (sent.append(text), rec(k, sp, text, b))[1]
    E.render(None, book, name, ch['blocks'], {'reserve': 0, 'spent': 0})
    E.insert_fix, E.synth = orig_if, orig_s
    return out, sent


def kam_vhoda(pat, vh):
    """Откъс от изпратения текст → същото място във входа (преди SLOVO_FIX).
    Думи като „гуспо́т“, „пророо́чество“ са дело на общите правила — във входа ги няма
    в този вид. → входният откъс или None (ако краищата не са в непокътнат текст)."""
    for vin, vout in dict.fromkeys(vh):
        j = vout.find(pat)
        if j < 0:
            continue
        sm = difflib.SequenceMatcher(None, vin, vout, autojunk=False)
        def m(x, kraj):
            for tag, a0, a1, b0, b1 in sm.get_opcodes():
                if tag == 'equal' and (b0 <= x < b1 or (kraj and b0 < x <= b1)):
                    return a0 + x - b0
                # краят на откъса — точно на границата на сменен къс („гуспо́т“ ← „Госпо́д“ в началото на изречението, 26.12.2026)
                if tag != 'equal' and ((not kraj and x == b0) or (kraj and x == b1)):
                    return a0 if not kraj else a1
            return None
        a, b = m(j, False), m(j + len(pat), True)
        if a is not None and b is not None:
            return vin[a:b]
    return None


def pravilo(old_s, new_s, vhod_vsichki, vh=()):
    """Най-малкият откъс (цели думи) около разликата, единствен във входа.
    Ако откъсът е променен от общо правило — търси се съответният входен откъс;
    правилото тогава заменя входния откъс направо с крайния текст."""
    sm = difflib.SequenceMatcher(None, old_s, new_s, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != 'equal']
    a0, a1, b0, b1 = ops[0][1], ops[-1][2], ops[0][3], ops[-1][4]
    words = [(m.start(), m.end()) for m in re.finditer(r'\S+', old_s)]
    wi = max([k for k, (x, y) in enumerate(words) if x <= a0] + [0])
    wj = min([k for k, (x, y) in enumerate(words) if y >= a1] + [len(words) - 1])
    for sh in range(0, 6):
        i = words[max(0, wi - sh)][0]
        j = words[min(len(words) - 1, wj + sh)][1]
        pat = old_s[i:j]
        nov = new_s[i:j - (a1 - a0) + (b1 - b0)]
        n = sum(v.count(pat) for v in vhod_vsichki)
        if n == 1:
            return pat, nov
        if n == 0:
            vp = kam_vhoda(pat, vh)
            if vp is not None and sum(v.count(vp) for v in vhod_vsichki) == 1:
                return vp, nov
            if vp is None or sum(v.count(vp) for v in vhod_vsichki) == 0:
                continue                       # по-широк откъс — краищата може да паднат в непокътнат текст
    sys.exit(f'⚠ няма единствен откъс за: {old_s[a0:a1]}')


def main(book, name, izbor_f, kluch):
    izb = json.loads(Path(izbor_f).read_text())
    # без „ъ“ — само за записаното преди правилата за „ъ“; новите глави (634, 021…) са С тях (26.12.2026)
    if book == 'razgovori' or (book, name) in SLOVA:
        bez_yer()
    stari = U.collect(book, name)
    vh, _ = vhodove(book, name)
    vsichki = list(dict.fromkeys(a for a, b in vh))   # insert_fix се вика по 2 пъти за абзац
    if book == 'razgovori':
        # INSERT_FIX важи за ВСИЧКИ глави (и словата) — откъсът трябва да е единствен навсякъде (24.12.2026)
        drugi = [('razgovori', c) for c in RAZGOVORI if c != name] + SLOVA
        for b2, n2 in drugi:
            vsichki += [a for a, b in dict.fromkeys(vhodove(b2, n2)[0]) if a not in vsichki]
    novi_fix = []
    for p in izb:
        text = stari[p['ci']][0]
        old_s = text[p['st']:p['st'] + len(p['seg']) - len(p['nw'])]  # временно
        # старото изречение = пробата с върнатата дума/знаци
        sm = difflib.SequenceMatcher(None, text[p['st']:], p['seg'], autojunk=False)
        mb = sm.get_matching_blocks()
        e0 = p['st'] + mb[-2][0] + mb[-2][2]
        # краят на изречението от пробата (probi.py пише 'en'): по съвпаденията краят може да
        # „прелети“ в следващото изречение, когато поправката сменя края (Мат. 23:37, 26.12.2026)
        if 'en' in p:
            e0 = len(text[:p['en']].rstrip())
        p['e0'] = e0
        old_s = text[p['st']:e0]
        # правилото е върху ВХОДА (преди SLOVO_FIX): откъсът трябва да е и там
        pat, new = pravilo(old_s, p['seg'], vsichki, vh)
        novi_fix.append((re.escape(pat), new))
        p['pat'], p['new'] = pat, new
    # местните правила на главата са пред общите (SLOVO_FIX_GLAVA, 24.12.2026)
    # KRAPKI_NAKRAYA=1 — след местните правила (когато по-стара кръпка обхваща същото изречение, 24.12.2026)
    if book == 'razgovori':
        E.INSERT_FIX[:0] = novi_fix          # в Разговори — най-отпред в INSERT_FIX (пред DOUBLE и др.)
    elif __import__('os').environ.get('KRAPKI_NAKRAYA'):
        E.SLOVO_FIX_GLAVA.setdefault((book, name), []).extend(novi_fix)
    else:
        E.SLOVO_FIX_GLAVA.setdefault((book, name), [])[:0] = novi_fix
    _, novi_t = vhodove(book, name)
    assert len(novi_t) == len(stari)
    C = E.CACHE
    rez = []
    for ci in sorted(set(p['ci'] for p in izb)):
        text, po, o, kind, sp = stari[ci]
        nt = novi_t[ci]
        ps = sorted([p for p in izb if p['ci'] == ci], key=lambda p: p['st'])
        pcm, chs, st, en, t = [b''], [], [], [], [0.0]
        def add(al, pp, a, b, ca, cb):
            seg = pp[int(a * R) * 2:int(b * R) * 2]
            for k in range(ca, cb):
                chs.append(al['chars'][k]); st.append(max(0, al['start'][k] - a) + t[0]); en.append(max(0, min(al['end'][k], b) - a) + t[0])
            pcm[0] += seg; t[0] += len(seg) / 2 / R
        tc, cc = 0.0, 0
        for p in ps:
            s0, e0 = p['st'], p['e0']
            n = json.loads((C / f'{p["h"]}.json').read_text()); pn = (C / f'{p["h"]}.pcm').read_bytes()
            assert ''.join(n['chars']) == p['seg']
            lead, tail = n['start'][0], len(pn) / 2 / R - n['end'][-1]
            if s0 > 0:
                pe = max(k for k in range(s0) if not text[k].isspace())
                add(o, po, tc, max(o['end'][pe] + 0.03, o['start'][s0] - lead), cc, s0)
            add(n, pn, 0, len(pn) / 2 / R, 0, len(n['chars']))
            if e0 < len(text):
                nx = min(k for k in range(e0, len(text)) if not text[k].isspace())
                tc = max(o['end'][e0 - 1], min(o['start'][nx] - 0.03, o['end'][e0 - 1] + tail))
            else:
                tc = len(po) / 2 / R
            cc = e0
        if cc < len(text):
            add(o, po, tc, len(po) / 2 / R, cc, len(text))
        got = ''.join(chs)
        if got != nt:
            k = next((i for i, (x, y) in enumerate(zip(got, nt)) if x != y), min(len(got), len(nt)))
            sys.exit(f'⚠ знаците не съвпадат (парче {ci}, знак {k}):\n{got[max(0, k - 60):k + 60]}\n{nt[max(0, k - 60):k + 60]}')
        assert all(b >= a - 1e-6 for a, b in zip(st, st[1:]))
        fn = f'krapka_{kluch}_{ci}'
        (C / f'{fn}.pcm').write_bytes(pcm[0])
        (C / f'{fn}.json').write_text(json.dumps({'chars': chs, 'start': st, 'end': en}, ensure_ascii=False))
        # игла: новият откъс на първата поправка
        igla = ps[0]['new']
        # не е единствена (напр. „пока́зал“ и другаде) → добавяй следващите думи от парчето, докато стане
        broi = lambda g: sum(x.count(g) for x in dict.fromkeys(novi_t))
        a = nt.find(igla); assert a >= 0, igla
        b = a + len(igla)
        while broi(nt[a:b]) > 1 and b < len(nt):
            m = re.match(r'\s*\S+', nt[b:]); b += m.end()
        igla = nt[a:b]
        assert broi(igla) == 1, igla
        rez.append((fn, igla, len(po) / 2 / R, len(pcm[0]) / 2 / R))
    print('INSERT_FIX (най-отпред):' if book == 'razgovori' else 'SLOVO_FIX:')
    for p in izb:
        print('   ', json.dumps([p['pat'], p['new']], ensure_ascii=False))
    print('PINS:')
    for fn, igla, a, b in rez:
        print('   ', json.dumps([igla, fn], ensure_ascii=False), f'  # {a:.1f} → {b:.1f} с')


if __name__ == '__main__':
    main(*sys.argv[1:5])
