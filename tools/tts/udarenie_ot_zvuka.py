#!/usr/bin/env python3
"""Къде гласът РЕАЛНО е сложил ударението — мерено по звука (23.12.2026).

Искане на автора: да се „чуят“ ударенията в озвучените слова и да се сравнят
с подадените, за да излязат разминаванията.

Как:
  • парчетата се взимат от кеша (work/eleven_cache) — същите, от които е
    сглобена главата (eleven.render с подменен synth, БЕЗ заявки и без запис
    в out/); нищо не се плаща;
  • подравняването на ElevenLabs дава времето на всеки знак — оттам думите и
    гласните; ⚠ знакът за ударение има СВОЕ време в подравняването, затова
    дължината по подравняването е пристрастна и не се ползва пряко;
  • за всяка гласна се мери по самия звук: сила (ниските честоти, където е
    гласната), височина на тона (автокорелация) и колко дълго трае звучната
    част около нея; ударената е тази с най-голям общ резултат в думата.

  python3 udarenie_ot_zvuka.py zhitia12 index_split_1137 [--vsichki]
  python3 udarenie_ot_zvuka.py --proba <хеш от кеша> <дума>

⚠ Това е мерене, не слух: дава кандидати за прослушване, не присъда.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eleven as E  # noqa: E402

R = E.RATE
VOW = set('аеиоуъюяАЕИОУЪЮЯѝЍ')   # ѝ — готовият знак „и“ с тежко ударение
MARKS = '\u0301\u0300'
HOP = 0.005
_SOS = butter(4, [150, 1200], btype='band', fs=R, output='sos')


def collect(book, name):
    """Парчетата на главата: [(текст, pcm, подравняване, вид)], само от кеша."""
    calls = []
    orig = E.synth

    def rec(k, speaker, text, budget, prev='', nxt='', kind=None):
        s = E.settings(speaker, kind, text)
        import hashlib
        h = hashlib.sha1(json.dumps([E.VOICES[speaker]['voice_id'], E.MODEL, s, E.SEED, text],
                                    ensure_ascii=False).encode()).hexdigest()[:20]
        pinned = any(n in text for n, _ in E.PINS)
        if not pinned and not (E.CACHE / f'{h}.pcm').exists():
            sys.exit(f'⚠ Парчето не е в кеша — нищо не се генерира: {text[:60]}…')
        pcm, al = orig(k, speaker, text, budget, prev, nxt, kind)
        calls.append((text, pcm, al, kind or 'text', speaker))
        return pcm, al

    E.synth = rec
    E.OUT = Path('/tmp/claude-1000/udarenie_out')      # главата НЕ се презаписва
    chapters = json.loads((E.WORK / f'{book}_marked.json').read_text())
    ch = next(c for c in chapters if c['file'] == name)
    E.render(None, book, name, ch['blocks'], {'reserve': 0, 'spent': 0})
    E.synth = orig
    return calls


class Zvuk:
    def __init__(self, pcm):
        x = np.frombuffer(pcm, dtype='<i2').astype(np.float32) / 32768
        self.x = x
        self.lo = sosfiltfilt(_SOS, x) if len(x) > 50 else x
        hop, win = int(HOP * R), int(0.03 * R)
        n = max(0, (len(x) - win) // hop)
        fr = np.lib.stride_tricks.sliding_window_view(self.lo, win)[::hop][:n]
        self.en = 10 * np.log10((fr ** 2).mean(1) + 1e-9)        # dB, ниски честоти
        self.f0 = self._f0(n, hop)

    def _f0(self, n, hop):
        win = int(0.04 * R)
        f0 = np.zeros(n)
        lo, hi = int(R / 350), int(R / 65)
        for i in range(n):
            a = i * hop
            s = self.x[a:a + win]
            if len(s) < win or (s ** 2).mean() < 1e-5:
                continue
            s = s - s.mean()
            c = np.correlate(s, s, 'full')[win - 1:]
            if c[0] <= 0:
                continue
            c = c / c[0]
            k = lo + int(np.argmax(c[lo:hi]))
            if c[k] > 0.5:
                f0[i] = R / k
        return f0

    def fr(self, t):
        return int(max(0, t) / HOP)


def words(text):
    """→ [(начало, край)] на думите в текста (с ударенията вътре)."""
    return [(m.start(), m.end()) for m in re.finditer(r'[А-Яа-яЁёЀ-ӿ\u0300\u0301-]+', text)]


def vowels_of(text, a, b):
    """Гласните на думата → [(индекс в текста, подаденото ударение ли е)].
    Удвоената гласна („обаа́“) и гласна + тире се броят за една."""
    out = []
    i = a
    while i < b:
        c = text[i]
        if c in VOW:
            j = i
            while j + 1 < b and text[j + 1].lower().replace('ѝ', 'и') == c.lower().replace('ѝ', 'и'):
                j += 1                                     # удвоена гласна
            mark = (j + 1 < b and text[j + 1] in MARKS) or any(text[q] in 'ѝЍ' for q in range(i, j + 1))
            out.append((i, j, mark))
            i = j + 1
        else:
            i += 1
    return out


def measure(z, al, vs):
    """Мерки за всяка гласна: (сила dB, тон Hz, звучна дължина s)."""
    st, en = al['start'], al['end']
    cen = [(st[i] + en[j]) / 2 for i, j, _ in vs]
    res = []
    for k, (i, j, _) in enumerate(vs):
        lft = (cen[k - 1] + cen[k]) / 2 if k else st[i] - 0.06
        rgt = (cen[k] + cen[k + 1]) / 2 if k + 1 < len(vs) else en[j] + 0.08
        a, b = z.fr(lft), max(z.fr(lft) + 1, z.fr(rgt))
        e = z.en[a:b]
        if not len(e):
            res.append((-99, 0, 0)); continue
        pk = e.max()
        voiced = (e > pk - 6).sum() * HOP
        f = z.f0[a:b][e > pk - 6]
        f = f[f > 0]
        res.append((float(pk), float(np.median(f)) if len(f) else 0.0, float(voiced)))
    return res


def guess(m):
    """→ индекса на най-ударената гласна и колко е сигурно (0…1)."""
    a = np.array(m, dtype=float)
    if len(a) < 2:
        return 0, 0.0
    def z(col):
        c = a[:, col]
        if col == 1:
            ok = c > 0
            if ok.sum() < 2:
                return np.zeros(len(c))
            c = np.where(ok, c, c[ok].min())
            c = 12 * np.log2(c / c.min())                     # полутонове
        sd = c.std()
        return (c - c.mean()) / sd if sd > 1e-6 else np.zeros(len(c))
    sc = 1.0 * z(0) + 0.7 * z(1) + 1.2 * z(2)
    o = np.argsort(sc)[::-1]
    return int(o[0]), float(min(1, (sc[o[0]] - sc[o[1]]) / 2))


def analyse(text, pcm, al, only=None):
    """→ [(дума, подадена гласна №, мерена гласна №, сигурност, мерки)]."""
    z = Zvuk(pcm)
    out = []
    for a, b in words(text):
        w = text[a:b]
        if only and only not in w:
            continue
        vs = vowels_of(text, a, b)
        if len(vs) < 2:
            continue
        want = [k for k, v in enumerate(vs) if v[2]]
        if not want:
            continue
        m = measure(z, al, vs)
        g, conf = guess(m)
        out.append((w, want[0], g, conf, m, (al['start'][a], al['end'][b - 1])))
    return out


def show_stress(w, k):
    """Думата с ударение на k-тата гласна (за четене)."""
    plain = ''.join(c for c in w if c not in MARKS)
    n = -1
    for i, c in enumerate(plain):
        if c in VOW and not (i and plain[i - 1].lower() == c.lower()):
            n += 1
            if n == k:
                return plain[:i] + c.upper() + plain[i + 1:]
    return plain


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('book', nargs='?')
    ap.add_argument('name', nargs='?')
    ap.add_argument('--proba', nargs=2, metavar=('ХЕШ', 'ДУМА'))
    ap.add_argument('--vsichki', action='store_true', help='и съвпаденията')
    ap.add_argument('--json')
    a = ap.parse_args()
    if a.proba:
        h, w = a.proba
        al = json.loads((E.CACHE / f'{h}.json').read_text())
        pcm = (E.CACHE / f'{h}.pcm').read_bytes()
        for r in analyse(''.join(al['chars']), pcm, al, w):
            print(r[0], 'подадено', show_stress(r[0], r[1]), '→ мерено', show_stress(r[0], r[2]),
                  f'сиг. {r[3]:.2f}', [tuple(round(x, 2) for x in t) for t in r[4]])
        return
    rows = []
    for text, pcm, al, kind, sp in collect(a.book, a.name):
        if kind == 'cs':
            continue
        for w, want, got, conf, m, (t0, t1) in analyse(text, pcm, al):
            rows.append({'w': w, 'want': want, 'got': got, 'conf': round(conf, 2),
                         'ok': want == got, 'ctx': text[:40], 't': round(t0, 2)})
    bad = [r for r in rows if not r['ok']]
    print(f'{a.name}: {len(rows)} думи с ударение, разминавания: {len(bad)}')
    for r in (rows if a.vsichki else sorted(bad, key=lambda r: -r['conf'])):
        print(f"  {'✓' if r['ok'] else '✗'} {r['conf']:.2f}  {show_stress(r['w'], r['want'])} → "
              f"{show_stress(r['w'], r['got'])}")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
