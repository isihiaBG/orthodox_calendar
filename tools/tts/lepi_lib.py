#!/usr/bin/env python3
"""Общото на lepi_dumi.py и probi_otkasi.py: отрязък от един звук на мястото на друг (29.12.2026).
Шевовете — в средата на паузите около отрязъка, 4 ms преливане; силата — изравнена по звучащото."""
import array, json, math, re
import eleven as E

R = E.RATE
smp = lambda t: max(0, int(round(t * R))) * 2


def load(h):
    return json.loads((E.CACHE / f'{h}.json').read_text()), (E.CACHE / f'{h}.pcm').read_bytes()


def granici(al, i, n, dalzh):
    """Отрязъкът на думата [i, i+n): от средата на паузата пред нея до средата на паузата след нея."""
    a = (al['end'][i - 1] + al['start'][i]) / 2 if i else max(0.0, al['start'][i] - 0.05)
    j = i + n
    b = (al['end'][j - 1] + al['start'][j]) / 2 if j < len(al['chars']) else min(dalzh, al['end'][-1] + 0.05)
    return a, b


def rms(b):
    x = array.array('h', b); return math.sqrt(sum(v * v for v in x) / max(1, len(x)))


def zv(al, i, n):
    q = [j for j in range(i, i + n) if al['chars'][j].isalpha()]
    return smp(al['start'][q[0]]), smp(al['end'][q[-1]])


F = int(0.004 * R)


def fade(b, inn):
    x = array.array('h', b)
    for q in range(min(F, len(x))):
        g = q / F
        if inn: x[q] = int(x[q] * g)
        else: x[-1 - q] = int(x[-1 - q] * g)
    return x.tobytes()


def lepi(tal, tp, ti, n, sal, sp, si, nv):
    m = len(nv)   # знаците — от novo (главната буква може да е друга, звукът е същият)
    ta, tb = granici(tal, ti, n, len(tp) / 2 / R)
    sa, sb = granici(sal, si, m, len(sp) / 2 / R)
    g = rms(tp[slice(*zv(tal, ti, n))]) / max(1, rms(sp[slice(*zv(sal, si, m))]))
    seg = array.array('h', [max(-32768, min(32767, int(v * g))) for v in array.array('h', sp[smp(sa):smp(sb)])]).tobytes()
    pcm = fade(tp[:smp(ta)], False) + fade(fade(seg, True), False) + fade(tp[smp(tb):], True)
    d = (smp(sb) - smp(sa)) / 2 / R - (smp(tb) - smp(ta)) / 2 / R
    ch, st, en = [], [], []
    for k in range(ti):
        ch.append(tal['chars'][k]); st.append(min(tal['start'][k], ta)); en.append(min(tal['end'][k], ta))
    for k in range(si, si + m):
        assert sal['chars'][k].lower() == nv[k - si].lower(); ch.append(nv[k - si])
        st.append(min(max(sal['start'][k] - sa, 0) + ta, ta + sb - sa)); en.append(min(max(sal['end'][k] - sa, 0) + ta, ta + sb - sa))
    for k in range(ti + n, len(tal['chars'])):
        ch.append(tal['chars'][k]); st.append(max(tal['start'][k] + d, ta + sb - sa)); en.append(max(tal['end'][k] + d, ta + sb - sa))
    return {'chars': ch, 'start': st, 'end': en}, pcm, round(g, 2)


def duma_re(w):
    return re.compile(r'(?<![\w\u0300\u0301-])' + re.escape(w) + r'(?![\w\u0300\u0301-])')




def temp(al, i, n):
    """Звучащи букви в секунда за знаците [i, i+n)."""
    q = [j for j in range(i, i + n) if al['chars'][j].isalpha()]
    return len(q) / max(1e-3, al['end'][q[-1]] - al['start'][q[0]])


def temp_izravni(h, al, pcm, f):
    """Звукът забавен/ускорен f пъти без промяна на тона (ffmpeg atempo: f<1 — по-бавно).
    → (нов ключ <h>_t, подравняване, pcm); пази се в кеша."""
    import subprocess
    h2 = f'{h}_t'
    if not (E.CACHE / f'{h2}.pcm').exists():
        out = subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 's16le', '-ar', str(R), '-ac', '1', '-i', '-',
                              '-filter:a', f'atempo={f:.4f}', '-f', 's16le', '-ar', str(R), '-ac', '1', '-'],
                             input=pcm, capture_output=True, check=True).stdout
        k = 1 / f
        al2 = {'chars': al['chars'], 'start': [t * k for t in al['start']], 'end': [t * k for t in al['end']]}
        (E.CACHE / f'{h2}.pcm').write_bytes(out)
        (E.CACHE / f'{h2}.json').write_text(json.dumps(al2, ensure_ascii=False))
    return h2, json.loads((E.CACHE / f'{h2}.json').read_text()), (E.CACHE / f'{h2}.pcm').read_bytes()
