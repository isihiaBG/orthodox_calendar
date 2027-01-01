# Страницата „Калина — трикове за ударенията“: всички кръгове + обратна връзка (db: otzivi/<id>).
import json,html,re,os
D=os.path.dirname(os.path.abspath(__file__))
KR=[('k7','Кръг 7: „Теофила“ и „Теофил“'),('k6','Кръг 6: „причастил“, „животворящи“ и „иконом“'),('k5','Кръг 5: „причастил“ и „животворящи“'),('k4','Кръг 4: „епископът“ в изреченията от сцената'),('k3','Кръг 3: „съборната“'),('k2','Кръг 2: „епиискуп-“ и „Гооспуди“'),('','Кръг 1')]
def rows(pref,W,R):
    out=''
    for wi,w in enumerate(W):
        rr=''
        for r in [x for x in R if x['w']==wi]:
            x=r['x']
            if w['ramka']!='{X}':
                if x.startswith('<'): x='IPA: '+re.search(r'ph="([^"]+)"',x).group(1)
                sent=html.escape(w['ramka']).replace('{X}','<b>'+html.escape(x)+'</b>')
            else: sent=html.escape(x)
            lab=chr(1040+r['v']) if not pref else str(r['v']+1)
            rid=f'{pref or "k1"}_w{wi}_{r["v"]}'
            src=(pref+'/' if pref else '')+r['f']
            rr+=(f'<div class="row" data-id="{rid}"><div><span class="n">{lab}</span> {html.escape(r["label"])}<div class="sent">{sent}</div></div>'
                 f'<audio controls preload="none" src="{src}"></audio>'
                 f'<div class="fb"><button type="button" data-o="da">Става</button><button type="button" data-o="ne">Не става</button>'
                 f'<input type="text" placeholder="Коментар" aria-label="Коментар"><span class="st"></span></div></div>')
        out+=f'<section class="card"><h2>{html.escape(w["duma"])}</h2>{rr}</section>'
    return out
body=''
for pref,title in KR:
    W=json.load(open(f'{D}/{pref}/varianti.json' if pref else f'{D}/varianti.json'))
    R=json.load(open(f'{D}/{pref}/rez.json' if pref else f'{D}/rez.json'))
    body+=f'<h2 class="kr">{title}</h2>'+rows(pref,W,R)
page=f'''<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Калина — трикове за ударенията</title>
<meta name="claude:search" content="Страница за сравнение на начини да се подаде дума на синтетичен глас, за да я каже с вярно ударение. За всяка дума има няколко варианта с плейър, показано какво точно е подадено, и бутони „Става“ / „Не става“ с поле за коментар.">
<link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f3f0ea,#131211);--ink:light-dark(#26211d,#ece5dc);--mute:light-dark(#6d645b,#a79c91);--card:light-dark(#fff,#1e1b19);--acc:light-dark(#2f5e7a,#8cc2e0);--line:light-dark(#e6ded3,#2e2925);--ok:light-dark(#2e7d4f,#7fd1a0);--no:light-dark(#a33a2a,#ee8f7d)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "Alegreya Sans",system-ui,sans-serif}}
main{{max-width:860px;margin:0 auto;padding:28px 18px 48px}}
h1{{font:700 32px/1.1 Alegreya,serif;margin:0 0 8px}} .kr{{font:700 28px/1.2 Alegreya,serif;margin:26px 0 12px}}
.lead{{color:var(--mute);margin:0 0 10px}} #db{{color:var(--mute);font-size:15px;margin:0 0 16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:16px}}
.card h2{{font:700 26px/1.2 Alegreya,serif;margin:0 0 6px;color:var(--acc)}}
.row{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,260px);gap:8px 12px;align-items:center;padding:10px 0;border-top:1px solid var(--line)}}
.fb{{grid-column:1/-1;display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.fb button{{min-height:40px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;cursor:pointer}}
.fb button[data-o=da].on{{background:var(--ok);border-color:var(--ok);color:var(--card)}}
.fb button[data-o=ne].on{{background:var(--no);border-color:var(--no);color:var(--card)}}
.fb input{{flex:1 1 200px;min-height:40px;font:16px inherit;padding:0 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}}
button:focus-visible,input:focus-visible{{outline:2px solid var(--acc);outline-offset:2px}}
.st{{color:var(--mute);font-size:14px}} .fb.off button,.fb.off input{{opacity:.5;pointer-events:none}}
.n{{display:inline-block;width:1.6em;font-weight:700;color:var(--acc)}}
.sent{{color:var(--mute);font-size:15px;margin-left:1.6em}} .sent b{{color:var(--ink)}}
audio{{width:100%}}
@media(max-width:600px){{.row{{grid-template-columns:1fr}}}}
</style></head><body><main>
<h1>Калина: трикове за ударенията</h1>
<p class="lead">Отгоре е най-новият кръг. Под всеки вариант е показано какво точно получава гласът. Натисни „Става“ или „Не става“ и ако искаш, напиши коментар: той се пази, щом излезеш от полето. Аз виждам отговорите ти направо оттук.</p>
<p id="db">Свързвам се за обратната връзка…</p>
{body}
</main>
<script>
{{
const st=document.getElementById('db');
const fbs=[...document.querySelectorAll('.row')];
fbs.forEach(r=>r.querySelector('.fb').classList.add('off'));
let db=null,data={{}};
const paint=r=>{{const d=data[r.dataset.id]||{{}};r.querySelectorAll('button').forEach(b=>b.classList.toggle('on',d.o===b.dataset.o));const i=r.querySelector('input');if(document.activeElement!==i)i.value=d.k||''}};
const save=async(r,patch)=>{{const id=r.dataset.id,s=r.querySelector('.st');const d={{...(data[id]||{{}}),...patch,t:Date.now()}};data[id]=d;paint(r);s.textContent='пази се…';
 try{{await db.doc('otzivi/'+id).set(d);s.textContent='запазено'}}catch(e){{s.textContent='не се запази: '+(e&&e.code||'грешка')}}}};
fbs.forEach(r=>{{r.querySelectorAll('button').forEach(b=>b.addEventListener('click',()=>{{if(!db)return;const cur=(data[r.dataset.id]||{{}}).o;save(r,{{o:cur===b.dataset.o?null:b.dataset.o}})}}));
 const i=r.querySelector('input');i.addEventListener('change',()=>{{if(db)save(r,{{k:i.value.trim()}})}})}});
const timer=setTimeout(()=>{{st.textContent='Обратната връзка не се свърза. Слушането работи, а изборите можеш да ми пишеш в чата.'}},10000);
window.claude?.use?.('db').then(x=>{{
 if(!x){{clearTimeout(timer);st.textContent='Обратната връзка не е достъпна тук. Пиши ми изборите в чата.';return}}
 db=x;x.collection('otzivi').onSnapshot(q=>{{clearTimeout(timer);data={{}};q.docs.forEach(d=>data[d.id]=d.data());fbs.forEach(r=>{{r.querySelector('.fb').classList.remove('off');paint(r)}});st.textContent='Обратната връзка е свързана.'}},e=>{{clearTimeout(timer);st.textContent='Грешка при връзката: '+(e&&e.code||'')}});
}}).catch(()=>{{clearTimeout(timer);st.textContent='Обратната връзка не е достъпна тук.'}});
}}
</script></body></html>'''
open(f'{D}/index.html','w').write(page)
print('ok')
