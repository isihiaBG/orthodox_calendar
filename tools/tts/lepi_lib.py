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


# ── точното лепене (29.12.2026; автора: „чува се старото отдолу“, „границата не бива да е плавна“) ──
# Подравняването слага началото на звука на думата 20–40 ms по-късно, отколкото е. Шев „в средата на
# паузата“ между слети думи пада в звук и оставя парче от старата дума. Тук шевът се търси сред
# ОБЩИТЕ за стария и новия откъс знаци (еднаквото начало и край — напр. „на душа́та си “ в
# „на душа́та си повре́ди/повреди́“): на всяка граница между букви и в двата записа ±30 ms се търси
# най-тихото място (затвор на п/т/к/д, пауза), и се взима границата, където и двата са най-тихи.
# Така и двете страни на шева са един и същ звук от собствения си запис.
KR = '\u0300\u0301'


def _db(pcm, t, w=0.005):
    a = smp(t); x = array.array('h', pcm[a:a + smp(w)])
    return 20 * math.log10(max(1.0, math.sqrt(sum(v * v for v in x) / max(1, len(x)))))


def _tiho(pcm, t, r=0.03):
    """Най-тихото място на ±r около t → (време, dB)."""
    dalzh = len(pcm) / 2 / R
    best = None
    k = max(0.0, t - r)
    while k <= min(dalzh - 0.005, t + r):
        e = _db(pcm, k)
        if best is None or e < best[1]: best = (k + 0.0025, e)
        k += 0.0025
    return best or (t, 99.0)


def _zcr(pcm, t, w=0.005):
    a = smp(t); x = array.array('h', pcm[a:a + smp(w)])
    return sum(1 for q in range(1, len(x)) if (x[q] >= 0) != (x[q - 1] >= 0)) / max(1e-3, w) / 1000


SH = set('сшфхцчСШФХЦЧ')


def _sh_nachalo(pcm, t):
    """Началото на беззвучен шумов звук (с, ш, ф, х, ц, ч) около t: първото място с много
    пресичания на нулата (шум) — гласът преди него е звучен. → време или None."""
    k = max(0.0, t - 0.06)
    while k < t + 0.03:
        if _zcr(pcm, k) > 5 and _zcr(pcm, k + 0.005) > 5: return k
        k += 0.0025
    return None


def _obshto(a, b):
    k = 0
    while k < min(len(a), len(b)) and a[k].lower() == b[k].lower(): k += 1
    while k and (k < len(a) and a[k] in KR or k < len(b) and b[k] in KR): k -= 1   # знакът на ударението е на буквата пред него
    return k


def lepi_tochno(tal, tp, ti, n, sal, sp, si, nv, jadro=None):
    """Като lepi, но шевовете са на най-тихата обща граница. → (al, pcm, сила, (ляво dB, дясно dB)).
    jadro: (от, до) в nv — частта, която ЗАДЪЛЖИТЕЛНО идва от новия запис (при същия текст, напр.
    „ве́че“ в 27А; иначе — различната част)."""
    m = len(nv)
    to = ''.join(tal['chars'][ti:ti + n]); tn = ''.join(sal['chars'][si:si + m])
    P = _obshto(to, tn)
    S = _obshto(to[::-1], tn[::-1]); S = min(S, n - P, m - P)
    if jadro is None and P >= m - S: jadro = (0, m)   # същият текст, без ядро — целият откъс
    if jadro:
        P = min(P, jadro[0]); S = min(S, m - jadro[1])
    while S and (to[n - S] in KR or tn[m - S] in KR): S -= 1
    # ляво: шев пред знак k (0..P), в стария при ti+k, в новия при si+k
    lv = []
    for k in range(P + 1):
        if k < P and not (to[k].isalpha() or k == 0): continue
        oa, oe = _tiho(tp, tal['start'][ti + k] if k < n else tal['end'][ti + n - 1], 0.05 if k == 0 else 0.03)
        if k == 0 and oe > 50 and to[0] in SH:   # слято с предната дума: шевът — където почва шумът на „с“
            t0 = _sh_nachalo(tp, tal['start'][ti])
            if t0 is not None: oa, oe = t0, 45.0
        if k == 0 and si == 0: na, ne = 0.0, 0.0   # началото на пробата: пред него няма звук, който да се чуе двойно
        else: na, ne = _tiho(sp, sal['start'][si + k] if k < m else sal['end'][si + m - 1])
        lv.append((max(oe, ne), k, oa, na))
    # дясно: шев пред знак n-s в стария / m-s в новия (s = 0 — краят на откъса)
    dv = []
    for s in range(S + 1):
        if s and not to[n - s].isalpha(): continue
        to_t = tal['start'][ti + n - s] if s else tal['end'][ti + n - 1] + 0.02
        tn_t = sal['start'][si + m - s] if s else sal['end'][si + m - 1] + 0.02
        ob, oe = _tiho(tp, to_t, 0.05 if s == 0 else 0.03)
        if s == 0 and si + m == len(sal['chars']): nb, ne = len(sp) / 2 / R, 0.0   # краят на пробата
        else: nb, ne = _tiho(sp, tn_t)
        dv.append((max(oe, ne), s, ob, nb))
    el, k, ta, sa = min(lv)
    # десният шев — след левия и в двата записа
    dv = [d for d in dv if d[2] > ta + 0.02 and d[3] > sa + 0.02 and n - d[1] >= k and m - d[1] >= k]
    er, s, tb, sb = min(dv)
    # силата — по звучащите букви на сменения отрязък
    g = rms(tp[slice(*zv(tal, ti + k, n - s - k))]) / max(1, rms(sp[slice(*zv(sal, si + k, m - s - k))])) \
        if any(c.isalpha() for c in to[k:n - s]) and any(c.isalpha() for c in tn[k:m - s]) else 1.0
    seg = array.array('h', [max(-32768, min(32767, int(v * g))) for v in array.array('h', sp[smp(sa):smp(sb)])]).tobytes()
    pcm = fade(tp[:smp(ta)], False) + fade(fade(seg, True), False) + fade(tp[smp(tb):], True)
    ln = (smp(sb) - smp(sa)) / 2 / R
    d = ta + ln - tb
    ch, st, en = [], [], []
    for q in range(ti + k):
        ch.append(tal['chars'][q]); st.append(min(tal['start'][q], ta)); en.append(min(tal['end'][q], ta))
    for q in range(si + k, si + m - s):
        assert sal['chars'][q].lower() == nv[q - si].lower(); ch.append(nv[q - si])
        st.append(min(max(sal['start'][q] - sa, 0) + ta, ta + ln)); en.append(min(max(sal['end'][q] - sa, 0) + ta, ta + ln))
    for q in range(ti + n - s, len(tal['chars'])):
        ch.append(tal['chars'][q]); st.append(max(tal['start'][q] + d, ta + ln)); en.append(max(tal['end'][q] + d, ta + ln))
    return {'chars': ch, 'start': st, 'end': en}, pcm, round(g, 2), (round(el), round(er))
