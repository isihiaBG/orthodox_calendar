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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tekst import izvadi
import slova
import spodelyane

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs' / 'zhitia'
SRC = Path(__file__).resolve().parent / 'src'
REL = 'https://github.com/isihiaBG/orthodox_calendar/releases/download'
ODR = 0.34   # височината на отражението спрямо корицата (и в style.css: --odr)
MES = ['януари', 'февруари', 'март', 'април', 'май', 'юни', 'юли', 'август', 'септември',
       'октомври', 'ноември', 'декември']


def main():
    idx = json.loads((ROOT / 'assets/audio_index.json').read_text())['books']
    li = json.loads((ROOT / 'assets/lives_index.json').read_text())
    zaglavie = {(v['book'], v['href'].split('/')[-1].rsplit('.', 1)[0]): v['title'] for v in li.values()}
    spodelyane.proveri_snimka()                        # ПРЕДИ триенето на docs/zhitia/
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
    # Съдържанието на всеки том (toc.ncx, по дни) — както в приложението; записаните — със знак и връзка.
    zapisani = {z['id'] for z in spisak}
    broi_t = [0]
    (OUT / 'sadarjanie').mkdir()
    import zipfile, xml.etree.ElementTree as ET
    ns = {'n': 'http://www.daisy.org/z3986/2005/ncx/'}
    for path in sorted((ROOT / 'assets/books').glob('Жития на светиите - *.epub')):
        mesec = int(re.search(r' - (\d\d)\(', path.name).group(1)); kniga = f'zhitia{mesec:02d}'
        with zipfile.ZipFile(path) as z:
            ncx = next(n for n in z.namelist() if n.endswith('.ncx'))
            koren = ET.fromstring(z.read(ncx))
        dni = []; napisani = set()
        for np in koren.find('n:navMap', ns).findall('n:navPoint', ns):
            zagl = np.find('n:navLabel/n:text', ns).text.strip()
            deca = np.findall('n:navPoint', ns)
            if not deca:
                continue                               # заглавната страница, предговорът
            red = []
            for c in deca:
                src = c.find('n:content', ns).get('src').split('#')[0]
                part = src.split('/')[-1].rsplit('.', 1)[0]
                # Всяко житие — за четене (автора); записаните — и за слушане ('a').
                x = {'t': c.find('n:navLabel/n:text', ns).text.strip(), 'id': f'{kniga}/{part}'}
                if x['id'] in zapisani:
                    x['a'] = 1
                if part not in napisani:
                    with zipfile.ZipFile(path) as z:
                        ime = next(n for n in z.namelist() if n.endswith('/' + src.split('/')[-1]))
                        d = izvadi(z.read(ime).decode('utf-8'))
                    (OUT / 'tekst' / kniga).mkdir(parents=True, exist_ok=True)
                    (OUT / 'tekst' / kniga / f'{part}.json').write_text(
                        json.dumps(d, ensure_ascii=False, separators=(',', ':')))
                    napisani.add(part); broi_t[0] += 1
                red.append(x)
            dni.append({'d': zagl, 'z': red})
        (OUT / 'sadarjanie' / f'{mesec:02d}.json').write_text(
            json.dumps(dni, ensure_ascii=False, separators=(',', ':')))
        lipsvat = [z['id'] for z in spisak if z['m'] == mesec and not any(x.get('id') == z['id'] for d in dni for x in d['z'])]
        if lipsvat:
            print(f'⚠ {mesec:02d}: записани, но ги няма в съдържанието:', ', '.join(lipsvat))
    print('слова:', slova.napravi(OUT, ROOT, Path(__file__).resolve().parent))
    (OUT / 'spisak.json').write_text(json.dumps(spisak, ensure_ascii=False, separators=(',', ':')))
    # Кориците — С ВГРАДЕНО ОТРАЖЕНИЕ (автора, 02.01.2027: „вгради ги в картинките“): обърнатото
    # долно парче, полупрозрачно и преливащо до нула — WebP с прозрачност, става и на двата фона.
    # Браузърът само мести картинката; нищо не се смята при движение (отражението в CSS насичаше).
    from PIL import Image
    W = 320
    for n in range(1, 14):                             # 13 — „Слова и поучения“
        im = Image.open(ROOT / f'assets/books_covers/{n:02d}.jpg').convert('RGB')
        im = im.resize((W, round(im.height * W / im.width)), Image.LANCZOS)
        h = im.height; rh = round(h * ODR); gap = 2
        ref = im.transpose(Image.FLIP_TOP_BOTTOM).crop((0, 0, W, rh)).convert('RGBA')
        alfa = Image.new('L', (W, rh))
        alfa.putdata([max(0, round(255 * 0.30 * (1 - y / (rh * 0.9)))) for y in range(rh) for _ in range(W)])
        ref.putalpha(alfa)
        out = Image.new('RGBA', (W, h + gap + rh), (0, 0, 0, 0))
        out.paste(im.convert('RGBA'), (0, 0)); out.paste(ref, (0, h + gap))
        out.save(OUT / 'covers' / f'{n:02d}.webp', 'WEBP', quality=78, method=6)
        im.save(OUT / 'covers' / f'{n:02d}.jpg', quality=82)       # без отражение — за съдържанието на месеца
    for f in SRC.iterdir():
        (shutil.copytree if f.is_dir() else shutil.copy2)(f, OUT / f.name)
    # Емблемата за „За приложението“ (za.html) — като в приложението, но по-лека.
    Image.open(ROOT / 'assets/icon_trans.png').resize((480, 480), Image.LANCZOS).save(OUT / 'icon_trans.png', optimize=True)
    # Версия в адресите (style.css?v=…, app.js?v=…, данните) — отпечатък на всичко сглобено; иначе
    # телефонът държи стария стил до 10 мин. (кешът на GitHub Pages; автора видя старите корици).
    h = hashlib.sha1()
    for f in sorted(OUT.rglob('*')):
        if f.is_file() and f.name != 'index.html':
            h.update(f.read_bytes())
    ver = h.hexdigest()[:10]
    ix = OUT / 'index.html'
    for ime in ('index.html', 'za.html'):
        ix = OUT / ime
        ix.write_text(ix.read_text().replace('@V@', ver))
    # Прегледът при споделяне — собствена страничка за всяко четиво (заглавие и описание — негови);
    # картинката е ЕДНА за целия сайт: квадратната снимка на началото (og_snimka.py, автора 02.01.2027).
    (OUT / 'og').mkdir(exist_ok=True)
    for f in (OUT / 'og').glob('*.jpg'):
        if not f.name.startswith('nachalo'):
            f.unlink()
    spodelyane.postavi_snimka(OUT)
    poZ = {z['id']: z for z in spisak}
    for f in sorted((OUT / 'tekst').glob('*/*.json')):
        id_ = f'{f.parent.name}/{f.stem}'; d = json.loads(f.read_text())
        z = poZ.get(id_)
        parvo = re.sub(r'<[^>]+>', '', next((h for k, h in d['b'] if k == 'p'), ''))
        parvo = (parvo[:150].rsplit(' ', 1)[0] + '…') if len(parvo) > 150 else parvo
        img = 'og/nachalo.jpg'
        if z:
            opis = f'За слушане · {round(z["dur"] / 60)} мин. · {z["pamet"]}. {parvo}'
            title = z['title']
        else:
            title = d['t']
            opis = f'{d["p"]}. {parvo}' if d['p'] else parvo
            if f.parent.name == 'slova':
                opis = f'Свт. Димитрий Ростовски. {parvo}'
        spodelyane.stranica(OUT / 'c' / f'{id_}.html', id_, title, opis, spodelyane.SITE + img, bool(z))
    print('картинка за споделяне: v=%s (%d страници)' % spodelyane.obnovi_og(OUT))
    print(f'текстове за четене: {broi_t[0]}')
    print(f'четива: {len(spisak)}; {", ".join(z["id"] for z in spisak)}')
    if lipsi:
        print('⚠ не влязоха (няма местен файл или не е каченият):', ', '.join(lipsi))


if __name__ == '__main__':
    main()
