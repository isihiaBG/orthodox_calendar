"""Текстът на житията от томовете (.epub) → прост JSON за сайта (02.01.2027, автора: всички
жития да са достъпни за четене; запис има само при част от тях).

    {"t": заглавие, "p": "Памет на 1 октомври", "b": [["p"|"h", html], …], "n": {"22": "текст"}}

HTML-ът е НАШ и малък: само <i>, <b>, <sup class="bel" data-n="22">22</sup>, <span class="tl">
(„Превод:“ при песнопенията); всичко друго се изпуска, текстът се екранира. Бележките — от
`title` на връзката (томът ги носи там). Библейските връзки към azbyka — само текст.
"""
import html
import re
from html.parser import HTMLParser


class _P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.bloc = []          # [[вид, html]]
        self.notes = {}
        self.title = None
        self.cur = None         # текущият блок: [вид, части]
        self.stek = []          # отворени тагове вътре в блока
        self.v_h1 = False
        self.h1 = []
        self.notenum = None
        self.skip = 0           # вътре в <sup> на бележка — числото идва от data-n
        self.h1notes = []       # бележки към заглавието (номерът се показва до него)

    def handle_starttag(self, tag, a):
        a = dict(a)
        cl = a.get('class', '') or ''
        if tag == 'h1':
            self.v_h1 = True; return
        if self.v_h1 and tag == 'a' and re.search(r'note(\d+)', a.get('href') or ''):
            n = re.search(r'note(\d+)', a['href']).group(1)     # бележка към заглавието
            if (a.get('title') or '').strip():
                self.notes[n] = a['title'].strip()
            self.h1notes.append(n); self.skip += 1; return
        if tag in ('div', 'h2', 'h3', 'h4') and (cl == 'paragraph' or tag != 'div'):
            self.cur = ['h' if tag != 'div' else 'p', []]; self.stek = []; return
        if self.cur is None:
            return
        if tag == 'a' and re.search(r'note\d+\.x?html', a.get('href') or ''):
            n = re.search(r'note(\d+)', a['href'])
            t = (a.get('title') or '').strip()
            if n:
                self.notenum = n.group(1)
                if t:
                    self.notes[n.group(1)] = t
            return
        if tag == 'sup' and self.notenum:
            self.cur[1].append(f'<sup class="bel" data-n="{self.notenum}">{self.notenum}</sup>')
            self.skip += 1; return
        if tag == 'em':
            self.cur[1].append('<i>'); self.stek.append('i')
        elif tag == 'strong':
            self.cur[1].append('<b>'); self.stek.append('b')
        elif tag == 'span' and cl == 'translabel':
            self.cur[1].append('<span class="tl">'); self.stek.append('span')
        elif tag == 'span':
            self.stek.append('')
        elif tag == 'br':
            self.cur[1].append(' ')

    def handle_endtag(self, tag):
        if tag == 'h1':
            self.v_h1 = False; return
        if self.v_h1 and tag == 'a' and self.skip:
            self.skip -= 1; return
        if self.cur is None:
            return
        if tag in ('div', 'h2', 'h3', 'h4'):
            for t in reversed(self.stek):
                if t:
                    self.cur[1].append(f'</{t}>')
            tx = re.sub(r'\s+', ' ', ''.join(self.cur[1])).strip()
            if re.sub(r'<[^>]+>', '', tx).strip():
                self.bloc.append([self.cur[0], tx])
            self.cur = None; return
        if tag == 'sup' and self.skip:
            self.skip -= 1; return
        if tag == 'a':
            self.notenum = None; return
        if tag in ('em', 'strong', 'span') and self.stek:
            t = self.stek.pop()
            if t:
                self.cur[1].append(f'</{t}>')

    def handle_data(self, d):
        if self.v_h1:
            if not self.skip:
                self.h1.append(d)
            return
        if self.cur is not None and not self.skip:
            self.cur[1].append(html.escape(d, quote=False))


def izvadi(xhtml):
    p = _P()
    p.feed(xhtml.split('<body', 1)[1] if '<body' in xhtml else xhtml)
    title = re.sub(r'\s+', ' ', ''.join(p.h1)).strip()
    b = p.bloc
    pamet = ''
    # „Памет на 1 октомври“ — първият кратък абзац; горе в заглавието, не в текста.
    for i, (k, h) in enumerate(b[:3]):
        t = re.sub(r'<[^>]+>', '', h).strip()
        if re.match(r'Памет (на )?\d+', t) and len(t) < 60:
            pamet = t; del b[i]; break
    d = {'t': title, 'p': pamet, 'b': b, 'n': p.notes}
    if p.h1notes:
        d['tn'] = p.h1notes
    return d
