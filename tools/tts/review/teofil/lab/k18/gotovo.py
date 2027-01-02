#!/usr/bin/env python3
"""Кръг 18: каченият запис на Теофил (v=cbced2444c5a) + седемте сменени изречения → out/zhitia06/ (v=8d49641fad47).
Не вика гласа и не прекодира: сменя само mp3 кадрите на седемте изречения (parcheta.bin, по krapka.json).

    python3 tools/tts/review/teofil/lab/k18/gotovo.py      # после: python3 tools/tts/publish_audio.py zhitia06
"""
import hashlib, json, shutil, sys, time, urllib.request
from pathlib import Path
K = Path(__file__).resolve().parent; OUT = K.parents[3] / 'out' / 'zhitia06'; N = 'index_split_536'
URL = f'https://github.com/isihiaBG/orthodox_calendar/releases/download/zhitia06-audio-v1/{N}.mp3?v=cbced2444c5a'
k = json.loads((K / 'krapka.json').read_text()); sha = lambda b: hashlib.sha1(b).hexdigest()
OUT.mkdir(parents=True, exist_ok=True); mp3 = OUT / f'{N}.mp3'
staro = mp3.read_bytes() if mp3.exists() else b''
if sha(staro) == k['novo'] and (OUT / f'{N}.json').exists() and (OUT / f'{N}.json').read_bytes() == (K / f'{N}.json').read_bytes():
    print('вече е готово — нищо за правене'); sys.exit(0)
if sha(staro) == k['novo']:
    novo = staro
else:
    if sha(staro) != k['staro']:
        print('местният mp3 не е каченият — свалям качения…'); staro = urllib.request.urlopen(URL, timeout=600).read()
    if sha(staro) != k['staro']:
        sys.exit('⚠ изходният mp3 не е очакваният (cbced2444c5a) — нищо не е сменено')
    p = (K / 'parcheta.bin').read_bytes()
    novo = b''.join((staro if t == 'o' else p)[a:b] for t, a, b in k['ops'])
js = (K / f'{N}.json').read_bytes()
if sha(novo) != k['novo'] or sha(novo + js)[:12] != k['v']:
    sys.exit('⚠ сглобеното не съвпада с отпечатъка — нищо не е сменено')
bak = OUT.parent / f'zhitia06_bak_{time.strftime("%Y%m%d_%H%M%S")}'
shutil.copytree(OUT, bak)
mp3.write_bytes(novo); (OUT / f'{N}.json').write_bytes(js); (OUT / f'{N}.opus').unlink(missing_ok=True)   # леката версия — наново
print(f'готово: {mp3} (v={k["v"]}); старото — в {bak.name}')
