# Страницата за кръг 9 (всички ударения от слушането): дума → изречението ѝ → вариантите
# с ▶ и „Става / Не става“, коментар за думата. db: otzivi/k10_w<№>_<вариант> {o}, otzivi/k10_w<№> {k}.
import json,html,os
D=os.path.dirname(os.path.abspath(__file__))
W=json.load(open(f'{D}/varianti.json'))
# Докато гласът още работи — от varianti.json и готовите mp3 (rez.json се пише в края).
R=json.load(open(f'{D}/rez.json')) if os.path.exists(f'{D}/rez.json') else [
  {'w':wi,'v':vi,'label':l,'x':x,'f':(f'w{wi}_{vi}.mp3' if os.path.exists(f'{D}/w{wi}_{vi}.mp3') else None)}
  for wi,w in enumerate(W) for vi,(l,x) in enumerate(w['v'])]
cards=''
for wi,w in sorted(enumerate(W),key=lambda t:t[1]['izr']):   # по реда в повестта; ключовете са по № в varianti.json
    rows=''
    for r in [x for x in R if x['w']==wi]:
        pok=('IPA: /'+r['x'][1:]+'/') if r['x'].startswith('§') else r['x']   # IPA — произношението, думата е както в текста
        sent=html.escape(w['ramka']).replace('{X}','<b>'+html.escape(w['duma'] if r['x'].startswith('§') else r['x'])+'</b>')
        btn=(f'<div class="ctl"><button type="button" class="pl" data-f="{r["f"]}" aria-label="Пусни вариант {r["v"]+1}">▶</button>'
             f'<div class="sk"><button type="button" class="skb" data-d="-5" aria-label="5 секунди назад">−5</button>'
             f'<button type="button" class="skb" data-d="5" aria-label="5 секунди напред">+5</button></div></div>' if r['f']
             else '<span class="pl off" title="още се прави">…</span>')
        rows+=(f'<div class="row" data-id="k10_w{wi}_{r["v"]}">{btn}<div class="tx"><span class="n">{r["v"]+1}.</span> '
               f'<span class="x">{html.escape(pok)}</span> <span class="lab">{html.escape(r["label"])}</span>'
               f'<div class="sent">{sent}</div></div>'
               f'<div class="fb"><button type="button" data-o="da">Става</button><button type="button" data-o="ne">Не става</button></div></div>')
    meta=f'изречение {w["izr"]+1}'+(', от кръг 9' if w['ot9'] is not None else ', нова')+(' — '+w['bel'] if w['bel'] else '')
    cards+=(f'<section class="card" data-w="k10_w{wi}"><h2>{html.escape(w["duma"])}</h2><p class="meta">{meta}</p>{rows}'
            f'<input class="kom" type="text" placeholder="Коментар за думата (по желание)" aria-label="Коментар за {html.escape(w["duma"])}"><span class="st"></span></section>')
page=f'''<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Калина — ударенията, кръг 10</title>
<meta name="claude:search" content="Страница за избор как да се подаде всяка дума на синтетичен глас, за да я каже с вярно ударение. За всяка дума има изречение, няколко варианта с бутон за пускане и „Става“ / „Не става“, и коментар.">
<link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f3f0ea,#131211);--ink:light-dark(#26211d,#ece5dc);--mute:light-dark(#6d645b,#a79c91);--card:light-dark(#fff,#1e1b19);--acc:light-dark(#2f5e7a,#8cc2e0);--line:light-dark(#e6ded3,#2e2925);--ok:light-dark(#2e7d4f,#7fd1a0);--no:light-dark(#a33a2a,#ee8f7d);--hl:light-dark(#fbeec2,#3b3420)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.5 "Alegreya Sans",system-ui,sans-serif}}
header{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}}
header .in{{max-width:820px;margin:0 auto;display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;justify-content:space-between}}
h1{{font:700 22px/1.15 Alegreya,serif;margin:0}} #db{{color:var(--mute);font-size:14px}}
label.f{{font-size:15px;display:flex;gap:6px;align-items:center;min-height:44px;cursor:pointer}}
main{{max-width:820px;margin:0 auto;padding:16px 16px 60px}}
.lead{{color:var(--mute);margin:0 0 14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:14px}}
.card.gotovo{{border-color:color-mix(in srgb,var(--ok) 55%,var(--line))}}
body.samo .card.gotovo{{display:none}}
.card h2{{font:700 24px/1.2 Alegreya,serif;margin:0;color:var(--acc)}} .meta{{color:var(--mute);font-size:14px;margin:0 0 4px}}
.row{{display:grid;grid-template-columns:96px minmax(0,1fr) auto;gap:6px 10px;align-items:center;padding:8px 0;border-top:1px solid var(--line)}}
.row.now{{background:var(--hl);border-radius:6px}}
.pl{{width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:transparent;color:var(--acc);font-size:18px;cursor:pointer;display:grid;place-items:center}}
.pl.off{{color:var(--mute);cursor:default}}
.ctl{{display:flex;flex-direction:column;align-items:center;gap:4px}}
.sk{{display:flex;gap:4px}}
.skb{{min-width:44px;min-height:36px;padding:0 4px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--acc);font:500 14px inherit;cursor:pointer}}
.pl{{margin:0 auto}}
.n{{font-weight:700;color:var(--acc)}} .x{{font-weight:700}} .lab{{color:var(--mute);font-size:14px}}
.sent{{color:var(--mute);font-size:15px;line-height:1.45;margin-top:2px}} .sent b{{color:var(--ink)}}
.fb{{display:flex;gap:6px}}
.fb button{{min-height:44px;padding:0 12px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;cursor:pointer}}
.fb button[data-o=da].on{{background:var(--ok);border-color:var(--ok);color:var(--card)}}
.fb button[data-o=ne].on{{background:var(--no);border-color:var(--no);color:var(--card)}}
.kom{{width:100%;margin-top:8px;min-height:44px;font:16px inherit;padding:0 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}}
.st{{color:var(--mute);font-size:14px}}
button:focus-visible,input:focus-visible{{outline:2px solid var(--acc);outline-offset:2px}}
@media(max-width:620px){{.row{{grid-template-columns:96px minmax(0,1fr)}}.fb{{grid-column:2}}}}
</style></head><body>
<header><div class="in"><h1>Калина: ударенията, кръг 10</h1>
<label class="f"><input type="checkbox" id="samo"> само неоценените думи</label>
<div id="db">Свързвам се за обратната връзка…</div></div></header>
<main>
<p class="lead">Думите без нито едно „Става“ от кръг 9, твоите предложения и новите думи от коментарите. Пробвам още латиница с ударение и IPA (произношение в знаци; там удебелената дума е както в текста). Препратките към Писанието в скоби вече не се четат. Думите са по реда в повестта. Всяка е в своето изречение; удебелено е какво точно получава гласът. С ▶ пускаш варианта, после „Става“ или „Не става“. Стига да отбележиш поне един, който става. Ако нищо не става, напиши в коментара как я казва — ще пробвам други начини. Думата се смята за оценена, щом има поне една оценка или коментар.</p>
{cards}
</main>
<audio id="a" preload="none"></audio>
<script>
{{
const st=document.getElementById('db'),a=document.getElementById('a'),rows=[...document.querySelectorAll('.row')],cards=[...document.querySelectorAll('.card')];
let db=null,data={{}},curRow=null;
// ▶/⏸ следи самия плейър: пуснатият ред показва ⏸, всички други — ▶.
const ikona=()=>rows.forEach(r=>{{const b=r.querySelector('.pl[data-f]');if(!b)return;const on=r===curRow&&!a.paused;b.textContent=on?'⏸':'▶';b.setAttribute('aria-label',(on?'Пауза, вариант ':'Пусни вариант ')+r.querySelector('.n').textContent.replace('.',''))}});
const pusni=(r,skok)=>{{const b=r.querySelector('.pl[data-f]');if(curRow!==r){{if(curRow)curRow.classList.remove('now');curRow=r;r.classList.add('now');a.src=b.dataset.f}}
 if(skok){{const go=()=>{{a.currentTime=Math.max(0,Math.min((a.duration||1e9)-0.05,a.currentTime+skok))}};if(a.readyState>=1)go();else a.addEventListener('loadedmetadata',go,{{once:true}})}}
 a.play().catch(()=>{{}})}};
document.querySelectorAll('.pl[data-f]').forEach(b=>b.addEventListener('click',()=>{{const r=b.closest('.row');if(curRow===r&&!a.paused){{a.pause();return}}
 if(curRow===r&&a.ended)a.currentTime=0;pusni(r,0)}}));
document.querySelectorAll('.skb').forEach(b=>b.addEventListener('click',()=>pusni(b.closest('.row'),+b.dataset.d)));
['play','pause','ended','emptied'].forEach(e=>a.addEventListener(e,ikona));
a.addEventListener('ended',()=>{{if(curRow)curRow.classList.remove('now')}});
const paint=()=>{{let n=0;rows.forEach(r=>{{const d=data[r.dataset.id]||{{}};r.querySelectorAll('.fb button').forEach(b=>b.classList.toggle('on',d.o===b.dataset.o))}});
 cards.forEach(c=>{{const k=c.querySelector('.kom'),d=data[c.dataset.w]||{{}};if(document.activeElement!==k)k.value=d.k||'';
  const g=!!d.k||[...c.querySelectorAll('.row')].some(r=>(data[r.dataset.id]||{{}}).o);c.classList.toggle('gotovo',g);if(g)n++}});
 st.textContent=`Оценени думи: ${{n}} от ${{cards.length}}.`}};
const save=async(id,patch,s)=>{{if(!db)return;const d={{...(data[id]||{{}}),...patch,t:Date.now()}};data[id]=d;paint();if(s)s.textContent='пази се…';
 try{{await db.doc('otzivi/'+id).set(d);if(s)s.textContent='запазено'}}catch(e){{if(s)s.textContent='не се запази'}}}};
rows.forEach(r=>r.querySelectorAll('.fb button').forEach(b=>b.addEventListener('click',()=>{{const cur=(data[r.dataset.id]||{{}}).o;save(r.dataset.id,{{o:cur===b.dataset.o?null:b.dataset.o}},r.closest('.card').querySelector('.st'))}})));
cards.forEach(c=>{{const k=c.querySelector('.kom');k.addEventListener('change',()=>save(c.dataset.w,{{k:k.value.trim()}},c.querySelector('.st')))}});
document.getElementById('samo').addEventListener('change',e=>document.body.classList.toggle('samo',e.target.checked));
// Докъде е стигнал (автора): първата видима дума се пази в otzivi/_poz (и в браузъра), при връщане — пак там.
const H=()=>document.querySelector('header').getBoundingClientRect().bottom;
const gornaDuma=()=>{{const h=H();const c=cards.find(c=>c.offsetParent&&c.getBoundingClientRect().bottom>h+20);return c?c.dataset.w:null}};
let pozT=null,pozLast=null,pozDone=false;
const otidi=w=>{{const c=w&&cards.find(c=>c.dataset.w===w);if(c){{c.scrollIntoView({{block:'start'}});scrollBy(0,-H()-8)}}}};
addEventListener('scroll',()=>{{if(!pozDone)return;clearTimeout(pozT);pozT=setTimeout(()=>{{const w=gornaDuma();if(!w||w===pozLast)return;pozLast=w;
 try{{localStorage.setItem('k10_poz',w)}}catch(e){{}}if(db)db.doc('otzivi/_poz').set({{w,t:Date.now()}}).catch(()=>{{}})}},1200)}},{{passive:true}});
const vrani=w=>{{if(pozDone)return;pozDone=true;pozLast=w;if(w)otidi(w)}};
try{{const w=localStorage.getItem('k10_poz');if(w){{otidi(w)}}}}catch(e){{}}
const timer=setTimeout(()=>{{st.textContent='Обратната връзка не се свърза. Изборите можеш да ми пишеш в чата.'}},10000);
window.claude?.use?.('db').then(x=>{{if(!x){{clearTimeout(timer);st.textContent='Обратната връзка не е достъпна тук.';pozDone=true;return}}
 db=x;x.collection('otzivi').onSnapshot(q=>{{clearTimeout(timer);data={{}};q.docs.forEach(d=>data[d.id]=d.data());paint();vrani((data._poz||{{}}).w)}},()=>{{clearTimeout(timer);st.textContent='Грешка при връзката.'}})}}).catch(()=>{{clearTimeout(timer);pozDone=true}});
setTimeout(()=>{{pozDone=true}},10000);
}}
</script></body></html>'''
open(f'{D}/index.html','w').write(page); print('ok',len(W),len(R))
