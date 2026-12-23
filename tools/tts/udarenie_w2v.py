#!/usr/bin/env ~/.venvs/w2v/bin/python
"""Проверка на ударенията по звука с разпознавач на звукове (23.12.2026).

Не ТЪРСИМ ударението — знаем го (подадено е). Проверяваме дали гласът го е
сложил там: в българския неударените гласни се свиват (а→ъ, о→у, е→и), а
ударената е пълна и по-дълга.

  • модел facebook/wav2vec2-xlsr-53-espeak-cv-ft (звукове в IPA), в отделна
    среда ~/.venvs/w2v (torch, transformers) — пуска се с нейния python;
  • целият текст на парчето → очакваните звукове (проста таблица буква →
    звук; гласната е „гнездо“, в което влизат и пълните, и свитите ѝ
    варианти) → принудително подравняване (CTC, Витерби) → всяка гласна е на
    точното си място в звука (кадър 20 ms);
  • за всяка гласна: колко е „пълна/дълга“ срещу „свита“ (лог. вероятности);
    тревога, ако подадената ударена е свита, а друга в думата е пълна.

Звукът е от кеша (work/eleven_cache) — нищо не се плаща.

  ~/.venvs/w2v/bin/python udarenie_w2v.py --parche <хеш> [<дума>]
  ~/.venvs/w2v/bin/python udarenie_w2v.py zhitia01 index_split_004

⚠ Мерене, не слух: дава кандидати за прослушване.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = HERE / 'work' / 'eleven_cache'
MODEL = Path.home() / ('.cache/huggingface/hub/models--facebook--wav2vec2-xlsr-53-espeak-cv-ft/'
                       'snapshots/2c733782da5604684829819a5eb744c193fe9398')
RATE = 24000
MARKS = '\u0301\u0300'
FRAME = 0.02

# Гласните: (пълни/дълги, свити). Дългите (ː) броим и отделно.
VOWELS = {
    'а': ('a aː ä ɑ ɑː æ aɪ', 'ɐ ə ʌ ɜ əː'),
    'я': ('a aː ä ɑ ja æ', 'ɐ ə ʌ ɪ i'),
    'о': ('o oː ɔ ɔː o̞', 'u ʊ uː'),
    'е': ('ɛ e eː ɛː e̞ eɪ', 'i ɪ iː'),
    'и': ('iː i', 'ɪ'),
    'у': ('uː u', 'ʊ'),
    'ю': ('uː u ju', 'ʊ'),
    'ъ': ('ʌ ə ɜ', 'ɐ'),
}
CONS = {
    'б': 'b p bʲ pʲ', 'в': 'v f vʲ ʋ w', 'г': 'ɡ k ɡʲ ɣ', 'д': 'd t dʲ', 'ж': 'ʒ ʃ',
    'з': 'z s', 'й': 'j', 'к': 'k ɡ kʲ', 'л': 'l lʲ ɫ ʎ', 'м': 'm mʲ', 'н': 'n nʲ ɲ',
    'п': 'p b pʲ', 'р': 'r ɾ rʲ', 'с': 's z sʲ', 'т': 't d tʲ', 'ф': 'f v', 'х': 'x h ç',
    'ц': 'ts', 'ч': 'tʃ dʒ', 'ш': 'ʃ ʒ', 'щ': 'ʃ',            # щ → ʃ + т
}


def _load():
    import torch
    from transformers import Wav2Vec2ForCTC
    torch.set_num_threads(2)
    m = Wav2Vec2ForCTC.from_pretrained(str(MODEL)).eval()
    v = json.loads((MODEL / 'vocab.json').read_text())
    return m, v


_M = None


def logprobs(pcm):
    """pcm (24 kHz, s16) → лог. вероятности [кадри × звукове]."""
    global _M
    import torch
    from scipy.signal import resample_poly
    if _M is None:
        _M = _load()
    m, _ = _M
    x = np.frombuffer(pcm, '<i2').astype(np.float32) / 32768
    x = resample_poly(x, 2, 3)                    # 24 → 16 kHz
    x = (x - x.mean()) / (x.std() + 1e-7)
    with torch.no_grad():
        return torch.log_softmax(m(torch.tensor(x)[None]).logits[0], -1).numpy()


def g2p(text):
    """Текстът → гнезда: [(множество звукове, вид, (дума №, гласна №, ударена ли))].
    Вид: 'v' гласна, 'c' съгласна. Удвоена гласна („обаа́“) — едно гнездо."""
    _, voc = _M
    slots, words = [], []
    for wi, m in enumerate(re.finditer(r'[А-Яа-яЀ-ӿ\u0300\u0301-]+', text)):
        w = m.group().lower().replace('ѝ', 'и\u0300')
        letters, k = [], 0
        while k < len(w):
            c = w[k]
            if c in MARKS or c == '-':
                k += 1
                continue
            mark = k + 1 < len(w) and w[k + 1] in MARKS
            if c in VOWELS and letters and letters[-1][0] == c:      # удвоена
                letters[-1][1] |= mark
            else:
                letters.append([c, mark])
            k += 1
        vi = 0
        stressed = any(mk for _, mk in letters)
        for c, mk in letters:
            if c in VOWELS:
                full, red = VOWELS[c]
                if c in 'яю' and slots and slots[-1][1] == 'v':
                    slots.append(({voc['j']}, 'c', None))           # я/ю след гласна → й
                ids = {voc[p] for p in (full + ' ' + red).split() if p in voc}
                slots.append((ids, 'v', (wi, vi, mk, c, full, red)))
                vi += 1
            elif c in CONS:
                ids = {voc[p] for p in CONS[c].split() if p in voc}
                slots.append((ids, 'c', None))
                if c == 'щ':
                    slots.append(({voc['t'], voc['d']}, 'c', None))
        words.append((m.start(), m.end(), m.group(), vi, stressed))
    return slots, words


def align(lp, slots):
    """CTC Витерби с гнезда → (начален, краен кадър) за всяко гнездо."""
    T = len(lp)
    em = np.array([np.logaddexp.reduce(lp[:, sorted(s)], axis=1) for s, _, _ in slots]).T  # T×N
    N = len(slots)
    S = 2 * N + 1
    NEG = -1e9
    blank = lp[:, 0]
    def e(t):
        out = np.full(S, NEG)
        out[0::2] = blank[t]
        out[1::2] = em[t]
        return out
    dp = np.full(S, NEG)
    dp[0], dp[1] = blank[0], em[0, 0]
    back = np.zeros((T, S), dtype=np.int8)
    skip_ok = np.zeros(S, bool)
    skip_ok[3::2] = True                         # гнездо → гнездо, без празно между тях
    for t in range(1, T):
        a = dp
        b = np.r_[NEG, dp[:-1]]
        c = np.r_[NEG, NEG, dp[:-2]]
        c = np.where(skip_ok, c, NEG)
        st = np.stack([a, b, c])
        arg = st.argmax(0)
        dp = st.max(0) + e(t)
        back[t] = arg
    s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    path = [s]
    for t in range(T - 1, 0, -1):
        s -= int(back[t, s])
        path.append(s)
    path = path[::-1]
    spans = [[None, None] for _ in range(N)]
    for t, s in enumerate(path):
        if s % 2:
            k = s // 2
            if spans[k][0] is None:
                spans[k][0] = t
            spans[k][1] = t
    return spans


def vowel_scores(lp, slots, spans):
    """→ за всяка гласна: (пълна − свита, дълга ли, най-вероятен звук)."""
    _, voc = _M
    iv = {i: p for p, i in voc.items()}
    out = {}
    for (ids, kind, info), (a, b) in zip(slots, spans):
        if kind != 'v' or a is None:
            continue
        wi, vi, mk, c, full, red = info
        fr = lp[a:b + 1]
        F = [voc[p] for p in full.split() if p in voc]
        Rd = [voc[p] for p in red.split() if p in voc]
        pf = np.logaddexp.reduce(fr[:, F], axis=1).max()
        pr = np.logaddexp.reduce(fr[:, Rd], axis=1).max()
        L = [i for p, i in voc.items() if p.endswith('ː')]
        pl = np.logaddexp.reduce(fr[:, L], axis=1).max()
        idl = sorted(ids)
        best = iv[idl[int(fr[:, idl].max(0).argmax())]]
        out[(wi, vi)] = (float(pf - pr), float(pl), best, mk, c, a * FRAME)
    return out


def check(text, pcm, only=None):
    """→ редове за думите с ударение: подадена гласна, мерки, тревога."""
    if _M is None:
        globals()['_M'] = _load()
    lp = logprobs(pcm)
    slots, words = g2p(text)
    spans = align(lp, slots)
    sc = vowel_scores(lp, slots, spans)
    rows = []
    for wi, (a, b, w, nv, stressed) in enumerate(words):
        if nv < 2 or not stressed or (only and only not in w):
            continue
        v = [sc.get((wi, k)) for k in range(nv)]
        if any(x is None for x in v):
            continue
        k = next(i for i, x in enumerate(v) if x[3])
        # „ударност“: пълнота + малко за дължина; ъ/и/у почти не се свиват — 0
        def st(x):
            if x[4] in 'ъиую':
                return 0.0
            return x[0] + 0.5 * max(-4.0, x[1])
        s = [st(x) for x in v]
        mine = s[k]
        rival = max((s[i], i) for i in range(nv) if i != k)
        alarm = round(rival[0] - mine, 2) if v[k][4] not in 'ъиую' else round(rival[0] - 2.0, 2)
        rows.append({'w': w, 'k': k, 'rival': rival[1], 'alarm': alarm,
                     'v': [(x[4], round(x[0], 1), round(x[1], 1), x[2]) for x in v], 't': v[0][5]})
    return rows


def main():
    a = sys.argv[1:]
    if a and a[0] == '--parche':
        h = a[1]
        al = json.loads((CACHE / f'{h}.json').read_text())
        rows = check(''.join(al['chars']), (CACHE / f'{h}.pcm').read_bytes(), a[2] if len(a) > 2 else None)
        for r in rows:
            print(f"{r['alarm']:6.2f}  {r['w']:16s}", r['v'])
        return
    sys.exit(__doc__)


if __name__ == '__main__':
    main()
