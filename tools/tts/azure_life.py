#!/usr/bin/env python3
"""Житие от тома — с гласа Калина (Azure), ИЗРЕЧЕНИЕ ПО ИЗРЕЧЕНИЕ (13.10.2026).

    python3 azure_life.py zhitia10 OEBPS/Text/index_split_920.xhtml

Звукът е като в пилота (pilot.py — същият глас, темпо, речник stress.txt и
разгъване на съкращенията), но всяко изречение е отделна заявка, тъй че
началото и краят му в общия запис се ЗНАЯТ — приложението осветява
изречението и пуска от маркирано място. Изходът е във формата на беседите
(out/<книга>/<част>.mp3 + .json), а `publish_audio.py <книга>` го качва.

⚠ Показаният текст е буквално този от тома (с номерата на бележките —
екранът ги показва), а текстът за гласа е без тях. Църковнославянското
(`data-prayer="csl"`) не се чете — като в пилота.
⚠ Azure, безплатната квота (0,5 млн. знака на месец) — не ElevenLabs.
"""
import html, json, re, subprocess, sys, time, zipfile
from pathlib import Path
import requests
import pilot as P
from accent import split_sentences

BOOKS = {'zhitia10': P.ROOT / 'assets/books/Жития на светиите - 10(окт) - Димитрий Ростовски.epub',
         'zhitia06': P.ROOT / 'assets/books/Жития на светиите - 06(юни) - Димитрий Ростовски.epub'}
# Темпото по глава (автора, 01.01.2027: Теофил — „да не е много бързо“).
# Без запис тук — общото P.RATE (-6%), както е записан Рилски.
TEMPO = {('zhitia06', 'index_split_536'): '-12%'}
# Главите, в които гласът НЕ чете препратките към Писанието в скоби — „(Лк. 22:56–62)“
# (автора, 01.01.2027, Теофил: „изобщо изключи изговарянето на библейските четива“).
# Екранът ги показва както са в тома.
BEZ_PREPRATKI = {('zhitia06', 'index_split_536')}
# Скоба с цифра и съкращение с точка (книга от Писанието); „(в това време)“ не е такава.
PREPRATKA = re.compile(r'\s*\((?=[^()]*\d)(?=[^()]*[А-Яа-я]\.)[^()]*\)')


def bez_prepratki(txt):
    t = PREPRATKA.sub('', txt)
    return re.sub(r'\s+([,.;:!?])', r'\1', t).strip()


RATE = 24000
GAP = {'sent': 0.30, 'text': 0.70, 'head': 1.00}
NOTE = re.compile(r'(\d+)')


def blocks(book, chapter):
    t = zipfile.ZipFile(book).read(chapter).decode()
    t = t[t.find('<body'):]
    t = re.sub(r'<a [^>]*note(\d+)[^>]*>.*?</a>', lambda m: '' + m.group(1) + '', t, flags=re.S)
    out = []
    for m in re.finditer(r'<(h\d|p|div)([^>]*)>(.*?)</\1>', t, re.S):
        tag, attrs, inner = m.groups()
        if 'data-prayer="csl"' in attrs:
            continue
        txt = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', ' ', inner)))).strip()
        if not txt or not re.search(r'[А-Яа-я]', txt):
            continue
        head = tag.startswith('h') or 'data-prayer="head"' in attrs or len(out) < 2
        out.append(('head' if head else 'text', txt))
    return out


# Замени по МЕСТА (mesta_<книга>_<част>.json, от review/teofil/lab/sabiri.py): изписването за
# гласа се слага само на отбелязаното място — изречение „s“, знаци [a, b) на текста за гласа
# (преди препратките и речника), думата там е „w“. „x“ е текст или IPA: „§<ipa>“, „§<начало>|<ipa>“.
# До SSML думата стои като знак-заместител (извън \w), за да не я пипат съкращенията и речникът.
ZAM0, ZAM1 = '\ue000', '\ue001'


def postavi(spoken, mesta, idx):
    zam = []
    for m in sorted(mesta, key=lambda m: -m['a']):
        if spoken[m['a']:m['b']] != m['w']:
            sys.exit(f'местата не съвпадат с текста: изр. {idx}, „{m["w"]}“ ≠ „{spoken[m["a"]:m["b"]]}“'
                     ' — пусни наново sabiri.py')
        x = m['x']
        if not x.startswith('§') and m['w'][:1].isupper():
            x = x[:1].upper() + x[1:]
        zam.append((m['w'], x))
        spoken = spoken[:m['a']] + ZAM0 + chr(0xe100 + len(zam) - 1) + ZAM1 + spoken[m['b']:]
    return spoken, zam


ZAM = re.compile(ZAM0 + '(.)' + ZAM1)


def razgani(spoken, zam):
    """(SSML за гласа, ключ за кеша): ключът е текстът със заменените думи — без замени е
    същият като преди, тъй че старите парчета остават."""
    def ssml(m):
        w, x = zam[ord(m.group(1)) - 0xe100]
        if not x.startswith('§'):
            return html.escape(x, quote=False)
        pre, ph = x[1:].split('|') if '|' in x else ('', x[1:])
        return (html.escape(pre, quote=False) + f'<phoneme alphabet="ipa" ph="{html.escape(ph)}">'
                f'{html.escape(w[len(pre):], quote=False)}</phoneme>')
    parts = ZAM.split(spoken)
    inner = ''.join(html.escape(t, quote=False) if i % 2 == 0 else ssml(ZAM.match(ZAM0 + t + ZAM1))
                    for i, t in enumerate(parts))
    return inner, ZAM.sub(lambda m: zam[ord(m.group(1)) - 0xe100][1], spoken)


def synth_pcm(key, region, text, rate=None, inner=None):
    doc = ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="bg-BG">'
           f'<voice name="{P.VOICES["Kalina"]}"><prosody rate="{rate or P.RATE}">'
           f'{inner if inner is not None else html.escape(text, quote=False)}</prosody></voice></speak>')
    for t in range(5):
        r = requests.post(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',
                          headers={'Ocp-Apim-Subscription-Key': key,
                                   'Content-Type': 'application/ssml+xml',
                                   'X-Microsoft-OutputFormat': 'raw-24khz-16bit-mono-pcm',
                                   'User-Agent': 'orthodox-calendar-tts'},
                          data=doc.encode('utf-8'), timeout=120)
        if r.status_code == 200:
            return r.content
        if r.status_code == 429:
            time.sleep(15 * (t + 1))
            continue
        sys.exit(f'Azure отказа: HTTP {r.status_code} {r.text[:200]}')
    sys.exit('Azure: твърде много заявки')


def trim(pcm):
    """Тишината в началото и края на изречението — паузите ги слагаме ние."""
    import array
    a = array.array('h', pcm)
    th = 300
    s = next((i for i, v in enumerate(a) if abs(v) > th), 0)
    e = next((i for i in range(len(a) - 1, -1, -1) if abs(a[i]) > th), len(a) - 1)
    s = max(s - int(0.02 * RATE), 0)
    e = min(e + int(0.06 * RATE), len(a))
    return a[s:e].tobytes()


def main():
    book, chapter = sys.argv[1], sys.argv[2]
    part = Path(chapter).stem
    key, region = P.creds()
    lex = P.load_lexicon()
    # Речник за главата (stress_<книга>_<част>.txt) — над общия, само за нея.
    gl = Path(__file__).resolve().parent / f'stress_{book}_{part}.txt'
    if gl.exists():
        keep = P.LEXICON
        P.LEXICON = gl
        try:
            own = P.load_lexicon()
        finally:
            P.LEXICON = keep
        lex = dict(sorted({**lex, **own}.items(), key=lambda kv: -kv[0].count(' ')))
        print(f'речник за главата: {gl.name} ({len(own)})')
    out = Path(__file__).resolve().parent / 'out' / book
    out.mkdir(parents=True, exist_ok=True)
    cache = Path(__file__).resolve().parent / 'work' / 'azure_cache'
    cache.mkdir(parents=True, exist_ok=True)
    pcm, sents, paras = bytearray(), [], []
    bl = blocks(BOOKS[book], chapter)
    chars = 0
    tempo = TEMPO.get((book, part))
    mf = Path(__file__).resolve().parent / f'mesta_{book}_{part}.json'
    mesta = {}
    for m in (json.loads(mf.read_text()) if mf.exists() else []):
        mesta.setdefault(m['s'], []).append(m)
    if mesta:
        print(f'замени по места: {mf.name} ({sum(map(len, mesta.values()))})')
    idx, polzvani = -1, 0
    for pi, (kind, txt) in enumerate(bl):
        paras.append({'k': kind, 'v': 'kalina'})
        for si, piece in enumerate(split_sentences(txt)):
            shown = NOTE.sub(r'\1', piece).strip()
            spoken = NOTE.sub('', piece).strip()
            spoken = re.sub(r'^Превод:\s*', '', spoken)
            # № на изречението — като в sabiri.py (преди препратките и речника)
            if re.search(r'[А-Яа-я]', P.apply_lexicon(P.expand_abbr(spoken), {})):
                idx += 1
            zam = []
            if idx in mesta:
                spoken, zam = postavi(spoken, mesta.pop(idx), idx)
                polzvani += len(zam)
            if (book, part) in BEZ_PREPRATKI:
                spoken = bez_prepratki(spoken)
            spoken = P.apply_lexicon(P.expand_abbr(spoken), lex)
            inner, spoken = razgani(spoken, zam)
            if not re.search(r'[А-Яа-я]', spoken):
                continue
            import hashlib
            # Темпото влиза в ключа на кеша само когато не е общото — старите
            # парчета (Рилски) остават със същите имена.
            h = hashlib.sha1((spoken if not tempo else f'{tempo}|{spoken}').encode()).hexdigest()[:16]
            f = cache / f'{h}.pcm'
            if not f.exists():
                f.write_bytes(trim(synth_pcm(key, region, spoken, tempo, inner if zam else None)))
                chars += len(spoken)
                time.sleep(3.2)      # безплатната квота: 20 заявки в минута
            if sents:
                gap = GAP['sent'] if si else GAP[paras[-2]['k'] if len(paras) > 1 and si == 0 else 'text']
                pcm += bytes(int(gap * RATE) * 2)
            t0 = len(pcm) / 2 / RATE
            pcm += f.read_bytes()
            sents.append({'t': round(t0, 3), 'e': round(len(pcm) / 2 / RATE, 3), 'p': pi, 's': shown,
                          'n': [int(n) for n in NOTE.findall(piece)]})
            print(f'  {len(sents)}: {shown[:60]}', flush=True)
    if mesta:
        sys.exit(f'неизползвани места (изречения {sorted(mesta)}) — текстът се е сменил; пусни sabiri.py')
    pcm += bytes(int(0.5 * RATE) * 2)
    dur = len(pcm) / 2 / RATE
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(RATE), '-ac', '1', '-i', '-',
                    '-c:a', 'libmp3lame', '-b:a', '64k', str(out / f'{part}.mp3')], input=bytes(pcm), check=True)
    (out / f'{part}.json').write_text(json.dumps({'file': part, 'duration': round(dur, 3), 'paras': paras,
                                                   'sents': sents}, ensure_ascii=False))
    print(f'{part}: {dur / 60:.1f} мин, {len(sents)} изречения, изпратени знаци: {chars}')


if __name__ == '__main__':
    main()
