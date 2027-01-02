"""Картинката за споделяне на НАЧАЛОТО — истинска снимка на сайта (cover-flow с отраженията),
квадратна като изгледа на телефон, 1200×1200 (600×600 при двойна плътност) (автора, 02.01.2027: „нещо от сорта … по-компактна“).
Пуска се СЛЕД build.py: вдига временен сървър върху docs/, снима с headless Chrome
страница с добавен стил (без горната лента и списъка) и пише docs/zhitia/og/nachalo.jpg.
"""
import http.server, subprocess, sys, threading, functools, time
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs'; OUT = DOCS / 'zhitia'
STIL = '''<style>
header.gore, .uvod p, .uvod .orn, .spisak-gore, #spisak, .app-karta, footer, #pleyar, .cf-ime + * { display: none !important; }
body { overflow: hidden !important; }
.uvod { margin-top: 30px !important; }
.uvod h1 { font-size: 50px !important; }
.uvod h1 span { font-size: 21px !important; margin-top: 6px !important; }
.cf { --w: 210px !important; margin-top: 10px !important; }
.cf-ime { display: none !important; }
*, *::before, *::after { animation: none !important; transition: none !important; }
</style>'''
# Юни в средата, по 5 корици от двете страни (12-тата е скрита — симетрия, автора) (декември, сегашният, е последният — ветрилото е едностранно).
SKRIPT = '<script>addEventListener("load",()=>setTimeout(()=>{cancelAnimationFrame(cfRaf);cfPoz=cfCel=5;cfRisuvai();const k=document.querySelectorAll(".cf-k");k[k.length-1].style.visibility="hidden";},800))</script>'


class Tih(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    h = (OUT / 'index.html').read_text()
    (OUT / '_og.html').write_text(h.replace('</head>', STIL + '</head>').replace('</body>', SKRIPT + '</body>'))
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(
        Tih, directory=str(DOCS)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    png = OUT / 'og' / '_nachalo.png'
    try:
        for opit in range(4):
            subprocess.run(['google-chrome', '--headless=new', '--disable-gpu', '--hide-scrollbars',
                            '--window-size=600,600', '--force-device-scale-factor=2', '--virtual-time-budget=12000', f'--screenshot={png}',
                            f'http://127.0.0.1:{srv.server_port}/zhitia/_og.html#/'],
                           check=True, capture_output=True, timeout=120)
            if png.stat().st_size > 60000:       # празен/недорисуван кадър е малък — опитай пак
                break
            time.sleep(1)
        else:
            sys.exit('снимката остана празна — провери ръчно')
        Image.open(png).convert('RGB').save(OUT / 'og' / 'nachalo.jpg', quality=86, optimize=True, progressive=True)
        # Същата картинка — и иконата при „Добави към началния екран“ / на десктопа (автора).
        im = Image.open(OUT / 'og' / 'nachalo.jpg')
        for r in (180, 192, 512):
            im.resize((r, r), Image.LANCZOS).save(OUT / f'ikona-{r}.png', optimize=True)
        import spodelyane
        print('og/nachalo.jpg — снимка на сайта; ikona-180/192/512.png; v=%s (%d страници)' % spodelyane.obnovi_og(OUT))
    finally:
        srv.shutdown(); (OUT / '_og.html').unlink(missing_ok=True); png.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
