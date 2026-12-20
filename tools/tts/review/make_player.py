#!/usr/bin/env python3
"""Страница за слушане на пробна беседа — звукът е вграден (11.10.2026).

    python3 make_player.py c13        → review/slushai.html
    python3 make_player.py index_split_1136 zhitia12 64   → review/slushai_zhitia12/
    (книга и kbit/s по желание; при друга книга изходът е отделна папка)

Прототип на плейъра в приложението: маркира изречението, което се чете,
пуска от докоснато изречение, ±5 секунди, бележките след изречението си.
"""
import base64
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
name = sys.argv[1] if len(sys.argv) > 1 else 'c13'
book = sys.argv[2] if len(sys.argv) > 2 else 'razgovori'
kbps = sys.argv[3] if len(sys.argv) > 3 else '32'
OUT = HERE.parent / 'out' / book
DEST = HERE if book == 'razgovori' else HERE / f'slushai_{book}'
DEST.mkdir(exist_ok=True)
d = json.loads((OUT / f'{name}.json').read_text())
notes = {}
for p in sorted(OUT.glob('note*.json')):
    n = int(p.stem[4:])
    notes[n] = {'s': json.loads(p.read_text())['sents'][0]['s'],
                'a': 'data:audio/mpeg;base64,' + base64.b64encode((OUT / f'note{n}.mp3').read_bytes()).decode()}
# Дълга беседа не се побира вградена (страницата е до 16 MB): звукът отива в
# отделен файл, свит за говор, и се публикува заедно със страницата.
mp3 = OUT / f'{name}.mp3'
if mp3.stat().st_size > 8_000_000:
    small = DEST / f'{name}_{kbps}k.mp3'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(mp3), '-ac', '1',
                    '-ar', '22050', '-b:a', f'{kbps}k', str(small)], check=True)
    audio = small.name
    print('звукът е отделно:', audio, small.stat().st_size // 1024, 'KB')
else:
    audio = 'data:audio/mpeg;base64,' + base64.b64encode(mp3.read_bytes()).decode()
data = {'chapter': d, 'audio': audio, 'notes': notes}
head = (HERE / 'player_head.html').read_text()
tail = (HERE / 'player_tail.html').read_text()
page = DEST / ('slushai.html' if book == 'razgovori' else 'index.html')
page.write_text(head + json.dumps(data, ensure_ascii=False) + tail)
print(page, page.stat().st_size // 1024, 'KB')
