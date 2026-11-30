#!/usr/bin/env python3
"""Пилот за четене на глас: едно житие от томовете → MP3 с гласове на Azure.

    python3 pilot.py                     # житието на прп. Никандър Псковски, двата гласа
    python3 pilot.py --voices Kalina     # само единия
    python3 pilot.py --stress-test       # кратък запис: дали гласът спазва ударение в текста
    python3 pilot.py --chars 3500        # само началото на житието

Думите, които гласът бърка, се поправят в stress.txt (прилага се винаги).

Ключът се чете от ~/.config/azure_speech.env (AZURE_SPEECH_KEY,
AZURE_SPEECH_REGION) и НИКЪДЕ не се изписва. Изходът — в tools/tts/out/.

⚠ Църковнославянският текст на тропара и кондака се ПРОПУСКА (в тома е с
`data-prayer="csl"`): българският глас би го изговорил като български. Четат
се заглавието и преводът.
⚠ Бележките под линия не се четат — номерът им би се изговорил насред
изречението.
"""
import argparse
import html
import os
import re

from bible_speak import bible_text
from numbers_bg import cardinal, years_text
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / 'out'
ENV = Path.home() / '.config' / 'azure_speech.env'

VOICES = {'Kalina': 'bg-BG-KalinaNeural', 'Borislav': 'bg-BG-BorislavNeural',
          # Многоезичен глас — чете български само в <lang xml:lang="bg-BG">.
          'Seraphina': 'de-DE-SeraphinaMultilingualNeural'}
BOOK = ROOT / 'assets/books/Жития на светиите - 09(сеп) - Димитрий Ростовски.epub'
CHAPTER = 'OEBPS/Text/index_split_824.xhtml'

LEXICON = Path(__file__).resolve().parent / 'stress.txt'
# Общ речник: словоформа → ударени варианти (прави се от речника на
# bgospodinov/bulgarian_dictionary, по „Речко", РБЕ и Мурдаров). Двузначните
# („гОспода"/„господА") НЕ се пипат — ударението там зависи от смисъла.
DICT = Path(__file__).resolve().parent / 'work' / 'stress_dict.tsv'
VOWELS = 'аеиоуъюяАЕИОУЪЮЯ'

CHUNK = 2800          # знака на заявка — далеч под 10-те минути звук на заявка
RATE = '-6%'          # малко по-бавно от подразбиращото — четене, не новини
PAUSE_PARA = '650ms'
PAUSE_HEAD = '1000ms'


def creds():
    if not ENV.exists():
        sys.exit(f'Няма {ENV} — виж инструкцията в разговора.')
    env = dict(re.findall(r'^\s*(\w+)\s*=\s*(\S+)', ENV.read_text(), re.M))
    key, region = env.get('AZURE_SPEECH_KEY'), env.get('AZURE_SPEECH_REGION')
    if not key or not region:
        sys.exit(f'В {ENV} липсва AZURE_SPEECH_KEY или AZURE_SPEECH_REGION.')
    return key, region


def blocks(book=BOOK, chapter=CHAPTER):
    """(вид, текст) по реда на житието: 'head' за заглавия, 'text' за абзаци."""
    t = zipfile.ZipFile(book).read(chapter).decode()
    t = re.sub(r'<a [^>]*note\d+[^>]*>.*?</a>', '', t, flags=re.S)
    out = []
    for m in re.finditer(r'<(h\d|p|div)([^>]*)>(.*?)</\1>', t, re.S):
        tag, attrs, inner = m.groups()
        if 'data-prayer="csl"' in attrs:
            continue
        txt = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', ' ', inner)))).strip()
        if not txt:
            continue
        txt = re.sub(r'^Превод:\s*', '', txt)
        # Заглавие: самото заглавие, редът с паметта (първите два) и „Тропар, глас…".
        head = tag.startswith('h') or 'data-prayer="head"' in attrs or len(out) < 2
        out.append(('head' if head else 'text', txt))
    return out


def _doubled(w):
    """„житиЕ" → „житиее": удвоена ударената (главна) гласна, иначе малки букви.
    None, ако думата няма главна гласна (в израз — дума без промяна)."""
    caps = [i for i, c in enumerate(w) if c.isupper() and c in VOWELS]
    # Главната начална на собствено име не е ударение, ако има и друга.
    if len(caps) == 2 and caps[0] == 0:
        caps = caps[1:]
    if not caps:
        return None
    if len(caps) != 1:
        sys.exit(f'stress.txt: „{w}" — трябва най-много една главна гласна')
    i = caps[0]
    v = w[i].lower()
    return w[:i].lower() + v + v + w[i + 1:].lower()


# Мъжки имена (и думи) на -а/-я след „св." — инак окончанието значи „света".
SV_MALE = {'исаия', 'сава', 'фока', 'мина', 'варипсава', 'крестителя', 'кръстителя',
           'илия', 'лука', 'никита', 'иеремия', 'захария', 'йона', 'иона', 'фома',
           'сила', 'акила', 'тайнства', 'отци', 'апостоли',
           # пророците след „Прор." в календара и житията (29.10.2026)
           'осия', 'малахия', 'ахия', 'азария', 'исайя'}


# Печатни грешки в изворите, които гласът би прочел криво — тире от
# пренасяне, останало насред думата. Само в текста за четене; книгата не се
# пипа оттук.
TEXT_FIXES = {'оеднак-вен': 'оеднаквен', 'чове-чество': 'човечество',
              'удивнителни': 'удивителни', 'стария завт ': 'стария завет '}


# Титлите пред имената (28.10.2026, гласът на телефона четеше „прпмч."):
# съкращение → (мъжки, женски) или (множествено,). Родът — по името след
# титлата, както при „св.". ⚠ Нееднозначните („кн." — княз/книга, „ев." —
# евангелист/евангелие, „пр.", „Хр.") НЕ са тук. Решава авторът.
TITLES = {
    'прп': ('преподобни', 'преподобна'), 'преп': ('преподобни', 'преподобна'),
    'прпп': ('преподобни',), 'препп': ('преподобни',),
    'мч': ('мъченик', 'мъченица'), 'мц': ('мъченица',), 'мчк': ('мъченик',),
    'мчца': ('мъченица',), 'мчч': ('мъченици',), 'мчци': ('мъченици',), 'мцц': ('мъченици',),
    'свщмч': ('свещеномъченик',), 'сщмч': ('свещеномъченик',),
    'свщмчч': ('свещеномъченици',), 'сщмчч': ('свещеномъченици',),
    'свт': ('светител',), 'свтт': ('светители',),
    'вмч': ('великомъченик', 'великомъченица'), 'вмц': ('великомъченица',),
    'вмчца': ('великомъченица',), 'вмчч': ('великомъченици',),
    'прпмч': ('преподобномъченик', 'преподобномъченица'),
    'прмч': ('преподобномъченик', 'преподобномъченица'),
    'прмц': ('преподобномъченица',), 'прпмц': ('преподобномъченица',),
    'прпмчч': ('преподобномъченици',), 'прмчч': ('преподобномъченици',),
    'свв': ('светите',), 'апп': ('апостоли',),
    'прав': ('праведни', 'праведна'), 'блж': ('блажени', 'блажена'),
    'блаж': ('блажени', 'блажена'), 'блгв': ('благоверни', 'благоверна'),
    'благов': ('благоверни', 'благоверна'), 'прор': ('пророк', 'пророчица'),
    'свщизп': ('свещеноизповедник',), 'сщисп': ('свещеноизповедник',),
    'испов': ('изповедник',), 'безср': ('безсребърник',), 'чудотв': ('чудотворец',),
    'еп': ('епископ',), 'архиеп': ('архиепископ',), 'митр': ('митрополит',),
    'патр': ('патриарх',), 'презв': ('презвитер',), 'дяк': ('дякон',),
    'пресв': ('пресвета',), 'ок': ('около',),
}
_TITLE_RE = re.compile(r'(?<![А-Яа-я])(' + '|'.join(sorted(TITLES, key=len, reverse=True))
                       # „Мчк Иполит" — в календара и без точка.
                       + r')(?:\.|(?<=[Мм]чк)(?=\s))(\s*)(?=([А-Яа-я]*))', re.I)


ARH_RE = re.compile(r'(?<![А-Яа-я])([Аа])рх\.\s*(?=(?:Михаил|Гавриил|Рафаил|Уриил)(?![А-Яа-я]))')


# Титлите за много светии — „Св. мчч.“ → „Светите мъченици“.
PLURAL_TITLES = {'мчч', 'мцц', 'мчци', 'свщмчч', 'сщмчч', 'прпмчч', 'прмчч', 'вмчч', 'свтт',
                 'прпп', 'препп', 'апп'}

# Титли, които са и обикновени думи — с малка буква се разгъват само след „свети“.
AMBIG_TITLES = {'прав'}


def titles_text(txt):
    def rep(m):
        # „прав." е и прилагателно: „съвършено прав. Несъмнено…“ (c03,
        # 29.11.2026). С малка буква е титла само след „свети/света/светите“.
        if m.group(1) in AMBIG_TITLES and not re.search(
                r'(?<![А-Яа-я])[Сс]вет(?:и|а|ите)\s*$', m.string[:m.start()]):
            return m.group(0)
        forms = TITLES[m.group(1).lower()]
        name = m.group(3).lower()
        fem = len(forms) > 1 and name[-1:] in ('а', 'я') and name not in SV_MALE
        w = forms[1] if fem else forms[0]
        if m.group(1)[0].isupper():
            w = w[0].upper() + w[1:]
        # Името не се поглъща (поглед напред) — инак втората от две титли
        # („Свв. мчч. Гурий") оставаше неразгъната.
        return w + (m.group(2) or ' ')
    return _TITLE_RE.sub(rep, txt)


def expand_abbr(txt):
    """Съкращенията — с думи: гласът чете „св." като „света" (10.10.2026,
    „чудеса на св. Йоан"). „св." става „свети"/„света" по името след него."""
    for bad, good in TEXT_FIXES.items():
        txt = txt.replace(bad, good)
    # „Арх. Михаил“ → „Архангел Михаил“ (c10, автора 30.11.2026). „арх.“ е и
    # архимандрит — затова само пред име на архангел.
    txt = ARH_RE.sub(lambda m: m.group(1) + 'рхангел ', txt)
    # Препратките към Писанието — с думи, ПРЕДИ „св. ап." в имената на книгите.
    txt = bible_text(txt)

    def sv(m):
        low = m.group(3).lower()
        # „Св. мц. Татяна“ — родът е по титлата/името СЛЕД нея, не по „мц“
        # (29.11.2026; беше „Свети мъченица“).
        if low in TITLES and m.string[m.end():m.end() + 1] == '.':
            forms = TITLES[low]
            nxt = re.match(r'\.\s*([А-Яа-я]+)', m.string[m.end():])
            name = nxt.group(1).lower() if nxt else ''
            if len(forms) > 1:
                low = name
            elif forms[0].endswith('а'):
                low = 'а'
            else:
                low = forms[0]
        w = 'света' if low[-1:] in ('а', 'я') and low not in SV_MALE else 'свети'
        if m.group(3).lower() in PLURAL_TITLES and m.string[m.end():m.end() + 1] == '.':
            w = 'светите'
        if m.group(1)[0] == 'С':
            w = w.capitalize()
        return w + (m.group(2) or ' ') + m.group(3)
    txt = re.sub(r'(?<![А-Яа-я])([Сс]в)\.(\s+)?([А-Яа-я]+)', sv, txt)
    # Годините и вековете — с думи, ПРЕДИ „г." да стане „година" (numbers_bg).
    txt = re.sub(r'(\d)\s*год\.', r'\1 г.', txt)     # „2025 год.“ (заглавната страница)
    txt = years_text(txt)
    txt = re.sub(r'(\d)\s*гг\.', r'\1 години', txt)
    txt = re.sub(r'(\d)\s*г\.', r'\1 година', txt)
    txt = re.sub(r'([IVXLC])\s*вв\.', r'\1 век', txt)
    txt = re.sub(r'([IVXLC])\s*в\.', r'\1 век', txt)
    txt = re.sub(r'(?<![А-Яа-я])т\.\s?е\.', 'тоест', txt)
    txt = re.sub(r'(?<![А-Яа-я])равноап\.', 'равноапостол', txt)
    txt = re.sub(r'(?<![А-Яа-я])т\.\s?н\.(?=\s+[А-Я„])', 'така нататък.', txt)
    txt = re.sub(r'(?<![А-Яа-я])т\.\s?н\.', 'така нататък', txt)
    txt = re.sub(r'(?<![А-Яа-я])напр\.', 'например', txt)
    txt = re.sub(r'(?<![А-Яа-я])с\.\s*(?=[А-Я])', 'село ', txt)   # „с.Якимово“ (заглавната)
    txt = re.sub(r'(?<![А-Яа-я])ап\.', 'апостол', txt)
    txt = re.sub(r'(?<![А-Яа-я])и сл\.', 'и следващите', txt)
    txt = re.sub(r'(?<![А-Яа-я])и др\.', 'и други', txt)
    txt = re.sub(r'(?<![А-Яа-я])([Вв])ж\.', lambda m: 'Виж' if m.group(1) == 'В' else 'виж', txt)
    txt = re.sub(r'(?<![А-Яа-я])([Сс])рв\.', lambda m: m.group(1) + 'равни', txt)
    txt = re.sub(r'(\d)\s*гл\.', r'\1 глава', txt)
    # Титлите — СЛЕД годините: „(ок. 306–373)" е тяхно правило.
    txt = titles_text(txt)
    # Знаци, които гласът би прочел като нещо странно (11.10.2026).
    txt = re.sub(r'^\s*[•▪◦·]\s*', '', txt)          # булет — редът и без това е абзац
    txt = re.sub(r'\s*[•▪◦]\s*', ', ', txt)
    txt = re.sub(r'\s*-+>\s*', ' – ', txt)            # „помисъл -> словесност"
    txt = re.sub(r'§\s*(\d+)', lambda m: 'параграф ' + cardinal(int(m.group(1))), txt)
    return txt


def load_lexicon():
    """Ръчният речник: (израз в малки букви, изписване за гласа).

    Ред с една дума важи навсякъде; ред с няколко думи — само в този израз
    (за двузначни думи: „прОсти дрехи", но „простИ ми"). Ударената гласна е
    ГЛАВНА буква и се удвоява — гласът не слуша нито знака за ударение, нито
    фонетичния запис; удвоената гласна тегли ударението (проверено на слух
    с Калина, 10.10.2026). Изразите се прилагат ПРЕДИ отделните думи."""
    lex = {}
    for line in LEXICON.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' in line:
            # Точно изписване — когато ударението е вярно, но гласът бърка
            # буквите („блатиста = бла-тиста").
            k, v = (x.strip() for x in line.split('=', 1))
            lex[k.lower()] = v
            continue
        words = line.split()
        new = [_doubled(w) or w.lower() for w in words]
        if all(_doubled(w) is None for w in words):
            sys.exit(f'stress.txt: „{line}" — няма главна (ударена) гласна')
        lex[' '.join(w.lower() for w in words)] = ' '.join(new)
    return dict(sorted(lex.items(), key=lambda kv: -kv[0].count(' ')))


def load_dict(lex):
    """Общият речник, допълнен с ръчния; ръчният има предимство."""
    out = {}
    for line in DICT.read_text().splitlines():
        w, vs = line.split('\t')
        vs = vs.split('|')
        if len(vs) != 1 or sum(c in VOWELS for c in w) < 2:
            continue
        i = vs[0].index('`') - 1
        out[w] = w[:i + 1] + w[i] + w[i + 1:]
    out.update(lex)
    return out


def apply_lexicon(txt, lex):
    def keep_case(orig, new):
        if not orig[0].isupper():
            return new
        # Първата БУКВА — изписването може да почва със запетая.
        m = re.search(r'\w', new)
        return new[:m.start()] + new[m.start()].upper() + new[m.start() + 1:] if m else new
    for key, new in lex.items():
        if re.fullmatch(r'\w+', key):
            continue  # отделните думи — по-долу
        # Изрази и думи с тире („по-късно") — като израз.
        pat = r'(?<!\w)' + r'\s+'.join(map(re.escape, key.split())) + r'(?!\w)'
        def phrase(m, new=new):
            o, n = m.group(0).split(), new.split()
            if len(o) != len(n):
                return keep_case(m.group(0), new)
            return ' '.join(keep_case(a, b) for a, b in zip(o, n))
        txt = re.sub(pat, phrase, txt, flags=re.I)

    def sub(m):
        word = m.group(0)
        new = lex.get(word.lower())
        return word if new is None or ' ' in word else keep_case(word, new)
    txt = re.sub(r'\w+', sub, txt)
    # Изписване, започващо със запетая („кожена = , кожена") — кратка пауза
    # пред думата. Без интервал пред запетаята и без втори знак след друг.
    txt = re.sub(r'([.,;:!?–—…])\s*,\s*', r'\1 ', txt)
    txt = re.sub(r'^\s*,\s*', '', txt)
    return re.sub(r'\s+,', ',', txt)


def ssml(voice, parts):
    body = []
    for kind, txt in parts:
        body.append(html.escape(txt, quote=False))
        body.append(f'<break time="{PAUSE_HEAD if kind == "head" else PAUSE_PARA}"/>')
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
            'xml:lang="bg-BG">'
            f'<voice name="{voice}">{_lang_open(voice)}<prosody rate="{RATE}">{"".join(body)}'
            f'</prosody>{_lang_close(voice)}</voice></speak>')


def _lang_open(voice):
    return '<lang xml:lang="bg-BG">' if 'Multilingual' in voice else ''


def _lang_close(voice):
    return '</lang>' if 'Multilingual' in voice else ''


def chunks(parts):
    cur, size = [], 0
    for p in parts:
        if cur and size + len(p[1]) > CHUNK:
            yield cur
            cur, size = [], 0
        cur.append(p)
        size += len(p[1])
    if cur:
        yield cur


def synth(key, region, doc, dest):
    r = requests.post(
        f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',
        headers={'Ocp-Apim-Subscription-Key': key,
                 'Content-Type': 'application/ssml+xml',
                 'X-Microsoft-OutputFormat': 'audio-24khz-96kbitrate-mono-mp3',
                 'User-Agent': 'orthodox-calendar-tts-pilot'},
        data=doc.encode('utf-8'), timeout=180)
    if r.status_code != 200:
        sys.exit(f'Azure отказа: HTTP {r.status_code} {r.text[:200]}')
    dest.write_bytes(r.content)


def concat(files, dest):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as lst:
        for f in files:
            lst.write(f"file '{f}'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                    '-i', lst.name, '-c', 'copy', str(dest)], check=True)
    os.unlink(lst.name)


def stress_test(key, region, voice_names):
    # Едно и също изречение по три начина: голо, с ударение в текста (U+0301)
    # и с изричното произношение в SSML. Слуша се кое гласът спазва.
    s = [
        ('Голо:', 'Свети Иоаникий Велики и свети Пахомий. Тя има пара. Платих с пара.'),
        ('С ударение в текста:', 'Свети Иоани́кий Вели́ки и свети Пахо́мий. Тя има па́ра. Платих с пара́.'),
    ]
    for name in voice_names:
        voice = VOICES[name]
        parts = []
        for label, txt in s:
            parts += [('head', label), ('text', txt)]
        dest = OUT / f'ударения_{name}.mp3'
        synth(key, region, ssml(voice, parts), dest)
        print('→', dest)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--voices', nargs='+', default=['Kalina', 'Borislav'], choices=list(VOICES))
    ap.add_argument('--stress-test', action='store_true')
    ap.add_argument('--no-lexicon', dest='lexicon', action='store_false',
                    help='без stress.txt (по подразбиране се прилага)')
    ap.add_argument('--dict', action='store_true',
                    help='и общия речник (work/stress_dict.tsv) — ⚠ звучи по-зле, само за опити')
    ap.add_argument('--chars', type=int, help='само началото на житието, толкова знака')
    ap.add_argument('--month', type=int, help='друг том: номер на месеца (1–12)')
    ap.add_argument('--chapter', help='друга глава в тома, напр. Text/index_split_920.xhtml')
    ap.add_argument('--name', default='Никандър_Псковски', help='име на изходния файл')
    a = ap.parse_args()
    key, region = creds()
    OUT.mkdir(exist_ok=True)
    if a.stress_test:
        return stress_test(key, region, a.voices)
    book, chapter = BOOK, CHAPTER
    if a.month:
        book = next(ROOT.glob(f'assets/books/*- {a.month:02d}(*.epub'))
    if a.chapter:
        chapter = 'OEBPS/' + a.chapter if not a.chapter.startswith('OEBPS/') else a.chapter
    parts = blocks(book, chapter)
    if a.chars:
        cut, n = [], 0
        for p in parts:
            if n >= a.chars:
                break
            cut.append(p)
            n += len(p[1])
        parts = cut
    tag = ''
    if a.lexicon:
        lex = load_lexicon()
        if a.dict:
            lex = load_dict(lex)
        parts = [(k, apply_lexicon(expand_abbr(t), lex)) for k, t in parts]
        tag = '_пълен_речник' if a.dict else ''
    if a.chars:
        tag = f'_откъс{tag}'
    print(f'{len(parts)} блока, {sum(len(t) for _, t in parts)} знака')
    for name in a.voices:
        with tempfile.TemporaryDirectory() as tmp:
            files = []
            for i, ch in enumerate(chunks(parts)):
                f = Path(tmp) / f'{i:03d}.mp3'
                synth(key, region, ssml(VOICES[name], ch), f)
                files.append(f)
                print(f'  {name}: част {i + 1}', flush=True)
            dest = OUT / f'{a.name}_{name}{tag}.mp3'
            concat(files, dest)
            print('→', dest)


if __name__ == '__main__':
    main()
