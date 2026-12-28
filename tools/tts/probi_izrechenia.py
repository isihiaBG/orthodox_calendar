#!/usr/bin/env python3
"""Проби по цели изречения, с няколко замени във всяко (28.12.2026).

    python3 probi_izrechenia.py <книга> <глава> <спец.json> <име> "<заглавие>" [--samo-stranica]
спец.json: [{"n": 1, "duma": "свети ×2, Поликарп", "otk": "<откъс от текста за гласа, единствен в главата>",
            "var": [["А", [["старо", "ново"], ...]], ["Б", [...]]]}]
Всяка замяна е в изречението, което почва около откъса (старото трябва да е там точно веднъж).
Записва цялото изречение наново (ПЛАЩА СЕ), с текста около него за плавност.
Изход: work/probi_<име>.json ([{n, lab, seg, h, ci, st, en, zameni}]) и review/probi_<име>/:
NN_sega.mp3 (сегашното изречение), NN_A.mp3 … (пробите), index.html (избор в db, както в другите проби).
С --samo-stranica не се плаща нищо: само страницата от вече записаните проби (кешът)."""
import hashlib, html, json, os, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); os.chdir(HERE)
import eleven as E, udarenie_ot_zvuka as U

LAT = {'А': 'A', 'Б': 'B', 'В': 'V', 'Г': 'G'}
book, ch, specf, name, title = sys.argv[1:6]
samo = '--samo-stranica' in sys.argv
SPEC = json.loads(Path(specf).read_text())
os.environ['ELEVEN_SAMO_KESH'] = '1'
calls = U.collect(book, ch)
E.PINS[:] = []   # пробата е нов запис (виж probi.py)
os.environ.pop('ELEVEN_SAMO_KESH')
RT = E.RATE
D = HERE / 'review' / f'probi_{name}'; D.mkdir(parents=True, exist_ok=True)
OUTF = E.WORK / f'probi_{name}.json'
old = {(p['n'], p['lab']): p for p in (json.loads(OUTF.read_text()) if OUTF.exists() else [])}


def mp3(pcm, o):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(RT), '-ac', '1', '-i', '-',
                    '-b:a', '64k', str(o)], input=pcm, check=True)


out, b, secs = [], {'reserve': 2000, 'spent': 0}, []
for s in SPEC:
    n = s['n']
    hit = [(i, c[0]) for i, c in enumerate(calls) if s['otk'] in c[0]]
    # еднакви парчета (напр. „Ца́рят ка́зал:“ два пъти) са един и същ звук — стига първото
    assert hit and len({t for _, t in hit}) == 1 and hit[0][1].count(s['otk']) == 1, f'{n}: откъсът е в {len(hit)} парчета'
    ci, text = hit[0]; _, pcm, al, kind, sp = calls[ci]
    pos = text.index(s['otk'])
    st = max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos + 1])] + [0])
    if st > pos: st = max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])] + [0])
    m = re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); en = pos + m.end() if m else len(text)
    sent = text[st:en].rstrip()
    a = st; z = st + len(sent)
    mp3(pcm[int(max(0, al['start'][a] - 0.15) * RT) * 2:int((al['end'][z - 1] + 0.35) * RT) * 2], D / f'{n:02d}_sega.mp3')
    au = [f'<p class="t"><b>Сега</b></p><p class="s">{html.escape(sent)}</p>'
          f'<audio controls preload="none" src="{n:02d}_sega.mp3"></audio>']
    for lab, zam in s['var']:
        seg = sent
        for o_, n_ in zam:
            assert seg.count(o_) == 1, f'{n}{lab}: „{o_}“ е {seg.count(o_)} пъти в изречението'
            seg = seg.replace(o_, n_)
        h = hashlib.sha1(json.dumps([E.VOICES[sp]['voice_id'], E.MODEL, E.settings(sp, kind, seg), E.SEED, seg],
                                    ensure_ascii=False).encode()).hexdigest()[:20]
        if samo:
            assert (E.CACHE / f'{h}.pcm').exists(), f'{n}{lab}: пробата не е записана'
        else:
            E.synth(E.key(), sp, seg, b, text[:st], text[en:], kind)
            print(n, lab, len(seg), '| знаци до тук', b['spent'], flush=True)
        out.append(dict(n=n, lab=lab, duma=s['duma'], seg=seg, h=h, ci=ci, st=st, en=en, sp=sp, kind=kind, zameni=zam))
        mp3((E.CACHE / f'{h}.pcm').read_bytes(), D / f'{n:02d}_{LAT[lab]}.mp3')
        pok = '; '.join(f'{o_} → {n_}' for o_, n_ in zam)
        au.append(f'<p class="t"><b>Проба {lab}</b> — {html.escape(pok)}</p>'
                  f'<audio controls preload="none" src="{n:02d}_{LAT[lab]}.mp3"></audio>')
    izb = [[lab, 'Проба ' + lab + ' става'] for lab, _ in s['var']] + [['nito', 'Нито една'], ['drugo', 'Друго']]
    secs.append(f'<section data-izbori=\'{html.escape(json.dumps(izb, ensure_ascii=False))}\'>'
                f'<h2>{n}. {html.escape(s["duma"])}</h2>{"".join(au)}</section>')
OUTF.write_text(json.dumps(out, ensure_ascii=False, indent=1))
w = (HERE / 'review' / 'common' / 'otgovori.html').read_text()
doc = f'''<!doctype html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} — проби</title>
<style>body{{margin:0;background:#f3efe6;color:#2b2620;font:17px/1.55 "Noto Serif",Georgia,serif}}main{{max-width:720px;margin:0 auto;padding:28px 18px}}h1{{font-size:22px;margin:0 0 8px}}h2{{font-size:17px;margin:0 0 2px}}section{{padding:12px 0;border-bottom:1px solid #d9d1c2}}.t{{color:#5a5146;margin:8px 0 2px;font-size:15px}}.s{{margin:2px 0 4px;font-size:15px}}audio{{width:100%}}</style></head><body data-glava="{html.escape(name)}" data-probi="1"><main>
<h1>{html.escape(title)}: проби</h1>
<p class="t">Под всяка точка: изречението както е сега и пробите (цялото изречение, записано наново). Одобрената дума после се налепя и на другите места в житието, без нов запис.</p>
{"".join(secs)}
</main>{w}</body></html>'''
(D / 'index.html').write_text(doc)
print('ПОХАРЧЕНИ ЗНАЦИ', b['spent'])
print(json.dumps([{'as': f.name, 'path': str(f)} for f in sorted(D.iterdir()) if f.suffix in ('.mp3', '.html')]))
