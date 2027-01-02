#!/usr/bin/env python3
"""Уеб сайтът „Жития и слова — за слушане“ (автора, 02.01.2027) → docs/zhitia/ (GitHub Pages,
до страницата за сваляне). Само четивата от томовете на „Жития на светиите“, които имат звук.

    python3 tools/web_zhitia/build.py

Откъде:
  • регистърът — assets/audio_index.json (същият, по който приложението знае кое има звук);
  • текстът и времената — tools/tts/out/<книга>/<част>.json, СВЕРЕНИ с качения отпечатък
    (`v` = sha1(mp3+json)[:12]); несъвпадение → четивото НЕ влиза (и се казва);
  • звукът — ОТКЛЮЧЕНОТО копие в изданието на GitHub (`<част>.mp3`, publish_audio.py;
    шифрованото `.mp3x` е за приложението). <audio> го пуска и от чужд адрес; json-ите трябва
    да са в самия сайт (CORS) — затова се копират тук.
  • кориците — assets/books_covers/NN.jpg (смалени).
  • шрифтовете — тези на приложението: Charis SIL (../fonts, общи със страницата за сваляне),
    Tamburin Modern (заглавията) и Bukvica (буквицата) — src/fonts/, подрязани woff2 от assets/fonts
    (pyftsubset; виж README). Bukvica е „free for non-commercial use“ — сайтът е безплатен.
"""
import hashlib, json, re, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'zhitia'
SRC = Path(__file__).resolve().parent / 'src'
REL = 'https://github.com/isihiaBG/orthodox_calendar/releases/download'
MES = ['януари', 'февруари', 'март', 'април', 'май', 'юни', 'юли', 'август', 'септември',
       'октомври', 'ноември', 'декември']


def main():
    idx = json.loads((ROOT / 'assets/audio_index.json').read_text())['books']
    li = json.loads((ROOT / 'assets/lives_index.json').read_text())
    zaglavie = {(v['book'], v['href'].split('/')[-1].rsplit('.', 1)[0]): v['title'] for v in li.values()}
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / 'data').mkdir(parents=True)
    (OUT / 'covers').mkdir()
    spisak, lipsi = [], []
    for path, b in idx.items():
        m = re.search(r'Жития на светиите - (\d\d)\(', path)
        if not m:
            continue                                   # „Разговори…“ — по-късно (автора)
        mesec = int(m.group(1)); kniga = f'zhitia{mesec:02d}'; epub = path.split('/')[-1]
        for part, x in b['parts'].items():
            js = ROOT / 'tools/tts/out' / kniga / f'{part}.json'
            mp3 = js.with_suffix('.mp3')
            if not js.exists() or not mp3.exists() or \
                    hashlib.sha1(mp3.read_bytes() + js.read_bytes()).hexdigest()[:12] != x['v']:
                lipsi.append(f'{kniga}/{part}'); continue
            j = json.loads(js.read_text())
            S = [{'t': s['t'], 'e': s['e'], 'p': s['p'], 's': s['s'], **({'n': s['n']} if s.get('n') else {})}
                 for s in j['sents']]
            (OUT / 'data' / kniga).mkdir(exist_ok=True)
            (OUT / 'data' / kniga / f'{part}.json').write_text(json.dumps(
                {'paras': [p['k'] for p in j['paras']], 'sents': S}, ensure_ascii=False, separators=(',', ':')))
            glavi = [s['s'] for s in S if j['paras'][s['p']]['k'] == 'head']
            # „Памет на 19 октомври“ — с ДАТА (при Йоан Рилски първото „Памет на…“ е заглавието).
            pamet = next((g for g in glavi if re.match(r'Памет на \d+\s+(' + '|'.join(MES) + ')', g)), '')
            dm = re.search(r'(\d+)\s+(' + '|'.join(MES) + ')', pamet)
            title = zaglavie.get((epub, part)) or (glavi[0] if glavi else part)
            spisak.append({'id': f'{kniga}/{part}', 'm': mesec, 'title': title, 'pamet': pamet,
                           'den': (MES.index(dm.group(2)) + 1) * 100 + int(dm.group(1)) if dm else mesec * 100,
                           'vid': 'slovo' if re.match(r'(Слово|Сказание|Поучение|Беседа)', title) else 'zhitie',
                           'dur': j['duration'], 'audio': f"{REL}/{b['release']}/{part}.mp3?v={x['v']}"})
    spisak.sort(key=lambda z: z['den'])
    (OUT / 'spisak.json').write_text(json.dumps(spisak, ensure_ascii=False, separators=(',', ':')))
    for n in range(1, 13):                             # корици 480 px — остри и на плътен екран
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(ROOT / f'assets/books_covers/{n:02d}.jpg'),
                        '-vf', 'scale=480:-2', '-q:v', '3', str(OUT / 'covers' / f'{n:02d}.jpg')], check=True)
    for f in SRC.iterdir():
        (shutil.copytree if f.is_dir() else shutil.copy2)(f, OUT / f.name)
    print(f'четива: {len(spisak)}; {", ".join(z["id"] for z in spisak)}')
    if lipsi:
        print('⚠ не влязоха (няма местен файл или не е каченият):', ', '.join(lipsi))


if __name__ == '__main__':
    main()
