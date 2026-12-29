#!/usr/bin/env python3
"""Проби с къси откъси в контекст + как звучи изречението със залепения откъс (29.12.2026).

    python3 probi_otkasi.py <книга> <глава> <спец.json> <име> "<заглавие>" [--samo-stranica]
спец.json: [{"n": 1, "duma": "...", "otk": "<откъс от днешния текст за гласа, единствен в главата;
            цели думи, без препинателен знак в краищата>", "var": [["А", "<новият откъс>"], ...]}]
Плаща се САМО откъсът: текстът преди и след него в парчето отива като контекст
(previous_text/next_text — не се таксува), за да е интонацията като в изречението.
Изход: work/probi_<име>.json (за lepi_dumi.py: izt [n, буква], izt_otk = целият откъс) и
review/probi_<име>/: NN_sega.mp3 (изречението сега), NN_A.mp3 … (изречението със залепената
проба — така ще звучи), index.html (избор в db)."""
import hashlib, html, json, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); os.chdir(HERE)
import eleven as E, udarenie_ot_zvuka as U
import lepi_lib as L

LAT = {'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G'}
book, ch, specf, name, title = sys.argv[1:6]
samo = '--samo-stranica' in sys.argv
SPEC = json.loads(Path(specf).read_text())
os.environ['ELEVEN_SAMO_KESH'] = '1'
calls = U.collect(book, ch)
E.PINS[:] = []
os.environ.pop('ELEVEN_SAMO_KESH')
RT = E.RATE
D = HERE / 'review' / f'probi_{name}'; D.mkdir(parents=True, exist_ok=True)
OUTF = E.WORK / f'probi_{name}.json'


def mp3(pcm, o):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(RT), '-ac', '1', '-i', '-',
                    '-b:a', '64k', str(o)], input=pcm, check=True)


def izrechenie(t, a, b):
    """Изречението около [a, b) в текста t."""
    st = max([m.end() for m in re.finditer(r'[.!?;]["“”«»]?\s+', t[:a])] + [0])
    m = re.search(r'[.!?;]["“”«»]?(\s+|$)', t[b:]); en = b + m.end() if m else len(t)
    return st, len(t[:en].rstrip())


def clip(al, pcm, a, b):
    return pcm[int(max(0, al['start'][a] - 0.15) * RT) * 2:int((al['end'][b - 1] + 0.35) * RT) * 2]


out, bud, secs = [], {'reserve': 2000, 'spent': 0}, []
for s in SPEC:
    n, otk = s['n'], s['otk']
    hit = [(i, c[0]) for i, c in enumerate(calls) if otk in c[0]]
    assert len(hit) == 1 and hit[0][1].count(otk) == 1, f'{n}: откъсът е {len(hit)} пъти'
    ci, text = hit[0]; _, pcm, al, kind, sp = calls[ci]
    a = text.index(otk); b = a + len(otk)
    assert L.duma_re(otk).search(text[max(0, a - 1):b + 1]), f'{n}: откъсът не е от цели думи'
    st, en = izrechenie(text, a, b)
    mp3(clip(al, pcm, st, en), D / f'{n:02d}_sega.mp3')
    au = [f'<p class="t"><b>Сега</b></p><p class="s">{html.escape(text[st:en])}</p>'
          f'<audio controls preload="none" src="{n:02d}_sega.mp3"></audio>']
    for lab, seg in s['var']:
        h = hashlib.sha1(json.dumps([E.VOICES[sp]['voice_id'], E.MODEL, E.settings(sp, kind, seg), E.SEED, seg],
                                    ensure_ascii=False).encode()).hexdigest()[:20]
        if samo or (E.CACHE / f'{h}.pcm').exists():   # вече записана — не се плаща наново
            assert (E.CACHE / f'{h}.pcm').exists(), f'{n}{lab}: пробата не е записана'
        else:
            # контекстът: текстът на парчето преди и след откъса
            E.synth(E.key(), sp, seg, bud, text[:a].rstrip(), text[b:].lstrip(), kind)
            print(n, lab, len(seg), '| знаци до тук', bud['spent'], flush=True)
        sal, spp = L.load(h)
        assert ''.join(sal['chars']) == seg, f'{n}{lab}: знаците на пробата не съвпадат'
        # ⚠ къс откъс гласът често чете по-бързо (автора: „дано не ги е изтракало като скоропоговорки“):
        # темпото на откъса (звучащите букви) спрямо същия откъс в изречението; при разлика над 15% —
        # разтягане без промяна на тона (ffmpeg atempo), под ключ <h>_t
        # ⚠ (автора, 29.12: ускорените 22 и 27 — „ужасно забързано“): само се забавя, никога не се ускорява
        r = L.temp(sal, 0, len(seg)) / L.temp(al, a, len(otk))
        tl = ''
        if r > 1.15:
            h, sal, spp = L.temp_izravni(h, sal, spp, 1 / r)
            tl = f', темпо ×{r:.2f} → изравнено'
        # точното лепене (шевът — в най-тихата обща точка; lepi_dumi.py лепи със същото по metod)
        jd = s.get('jadro')
        jd = (seg.rindex(jd), seg.rindex(jd) + len(jd)) if jd else None
        nal, npcm, g, edb = L.lepi_tochno(al, pcm, a, len(otk), sal, spp, 0, seg, jd)
        out.append(dict(n=n, lab=lab, duma=s['duma'], seg=seg, h=h, ci=ci, otk=otk, sp=sp, kind=kind, temp=round(r, 2),
                        metod='tochno', jadro=s.get('jadro')))
        tl += f', шевове {edb[0]}/{edb[1]} dB' + (' ⚠ в звук' if max(edb) > 50 else '')
        mp3(clip(nal, npcm, st, en - len(otk) + len(seg)), D / f'{n:02d}_{LAT[lab]}.mp3')
        au.append(f'<p class="t"><b>Проба {lab}</b> — {html.escape(seg)} <span class="g">(сила ×{g}{tl})</span></p>'
                  f'<audio controls preload="none" src="{n:02d}_{LAT[lab]}.mp3"></audio>')
    izb = [[lab, 'Проба ' + lab + ' става'] for lab, _ in s['var']] + [['nito', 'Нито една'], ['drugo', 'Друго']]
    secs.append(f'<section data-izbori=\'{html.escape(json.dumps(izb, ensure_ascii=False))}\'>'
                f'<h2>{n}. {html.escape(s["duma"])}</h2>{"".join(au)}</section>')
OUTF.write_text(json.dumps(out, ensure_ascii=False, indent=1))
w = (HERE / 'review' / 'common' / 'otgovori.html').read_text()
doc = f'''<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} — проби с къси откъси</title>
<style>body{{margin:0;background:#f3efe6;color:#2b2620;font:17px/1.55 "Noto Serif",Georgia,serif}}main{{max-width:720px;margin:0 auto;padding:28px 18px}}h1{{font-size:22px;margin:0 0 8px}}h2{{font-size:17px;margin:0 0 2px}}section{{padding:12px 0;border-bottom:1px solid #d9d1c2}}.t{{color:#5a5146;margin:8px 0 2px;font-size:15px}}.s{{margin:2px 0 4px;font-size:15px}}.g{{color:#8a8072;font-size:13px}}audio{{width:100%}}</style></head><body data-glava="{html.escape(name)}" data-probi="1"><main>
<h1>{html.escape(title)}: проби с къси откъси</h1>
<p class="t">Записан наново е само краткият откъс (написан до „Проба“). Чуваш цялото изречение с откъса, вече залепен в стария звук. Така ще звучи в житието.</p>
{"".join(secs)}
</main>{w}</body></html>'''
(D / 'index.html').write_text(doc)
print('ПОХАРЧЕНИ ЗНАЦИ', bud['spent'])
