# Междинната страница за прослушване на финалния запис на Теофил (автора, 02.01.2027): плейър,
# бързи скокове към ключовите места, текстът с осветено текущо изречение (докосни → оттам),
# бележка към мястото (db: belejki/<id> {t, s, k}). Вход: index_split_536.json + proslushvane.mp3.
import json,html,os
D=os.path.dirname(os.path.abspath(__file__)); j=json.load(open(f'{D}/index_split_536.json')); S=j['sents']
def nam(t): return next(i for i,s in enumerate(S) if t in s['s'])
mm=lambda x:f'{int(x//60)}:{int(x%60):02d}'
skok=[('Начало (интро)',0.0),('Сатаната: „Защо си довел…“',S[nam('Защо си довел')]['t']),
      ('Сатаната: „Как мога да помогна…“',S[nam('Как мога да помогна')]['t']),('Сатаната: „Нека се отрече…“',S[nam('Нека се отрече')]['t']),
      ('Сатаната: „Радвай се…“',S[nam('Радвай се, искрени')]['t']),('Изгарянето',S[nam('което Теофил и изпълнил')]['t']),
      ('Краят (outro)',S[nam('И веднага лицето на Теофила')]['t']-10)]
sk=''.join(f'<button type="button" class="sk" data-t="{t:.2f}">{html.escape(l)} <span>{mm(t)}</span></button>' for l,t in skok)
txt='';pp=-1
for i,s in enumerate(S):
    if s['p']!=pp: txt+=('</p>' if pp>=0 else '')+'<p>'; pp=s['p']
    txt+=f'<span class="s" data-i="{i}" data-t="{s["t"]}" data-e="{s["e"]}">{html.escape(s["s"])}</span> '
txt+='</p>'
page=f'''<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Теофил — финалният запис</title>
<meta name="claude:search" content="Страница за прослушване на готов аудиозапис на житие преди качване: плейър, бързи скокове към ключовите места, текстът с осветено текущо изречение и бележки към място в записа.">
<link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@400;700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f1eb,#131211);--ink:light-dark(#27221d,#ebe4da);--mute:light-dark(#6d645b,#a69b90);--card:light-dark(#fffdf9,#1e1b19);--acc:light-dark(#2f5e7a,#8cc2e0);--hl:light-dark(#fbeec2,#3b3420);--line:light-dark(#e3dbd0,#302a26)}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Alegreya Sans",system-ui,sans-serif}}
header{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}}
.in{{max-width:820px;margin:0 auto}}
h1{{font:700 22px/1.2 Alegreya,serif;margin:0 0 6px}}
audio{{width:100%}}
.sks{{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}}
.sk{{min-height:40px;padding:0 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink);font:500 14px inherit;cursor:pointer}}
.sk span{{color:var(--mute)}}
.bel{{display:flex;gap:6px;margin-top:8px;flex-wrap:wrap}}
.bel input{{flex:1 1 240px;min-height:44px;font:16px inherit;padding:0 10px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--ink)}}
.bel button{{min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--acc);background:var(--acc);color:var(--card);font:500 15px inherit;cursor:pointer}}
#st{{color:var(--mute);font-size:14px}}
main{{max-width:820px;margin:0 auto;padding:16px 16px 80px}}
.lead{{color:var(--mute)}}
main p{{font:18px/1.7 Alegreya,serif;margin:0 0 12px}}
.s{{cursor:pointer;border-radius:4px}} .s.now{{background:var(--hl)}}
#spisak{{margin:0 0 18px;padding:0;list-style:none}} #spisak li{{padding:6px 0;border-bottom:1px solid var(--line);font-size:15px}}
#spisak button{{background:none;border:0;color:var(--acc);font:inherit;cursor:pointer;padding:0 6px 0 0}}
button:focus-visible,input:focus-visible,.s:focus-visible{{outline:2px solid var(--acc);outline-offset:2px}}
</style></head><body>
<header><div class="in"><h1>Повест за покаянието на Теофил — финалният запис ({mm(j["duration"])})</h1>
<audio id="a" controls preload="metadata" src="proslushvane.mp3"></audio>
<div class="sks">{sk}</div>
<div class="bel"><input id="bk" type="text" placeholder="Бележка към мястото, където е плейърът сега" aria-label="Бележка към текущото място"><button type="button" id="bz">Запиши</button></div>
<div id="st">Свързвам се за бележките…</div></div></header>
<main>
<p class="lead">Калина с ударенията от кръговете 9–16, сатаната с глас №5 (темпо ×0,9, тон −1, лек отек, опашката стихва под следващите думи), интрото, изгарянето и краят с музиката, която леко се отдръпва под гласа. Тук звукът е в 96 kbps заради размера; качва се от пълния файл. Докосни изречение — записът тръгва оттам.</p>
<ul id="spisak"></ul>
{txt}
</main>
<script>
{{
const a=document.getElementById('a'),st=document.getElementById('st'),ss=[...document.querySelectorAll('.s')],bk=document.getElementById('bk'),sp=document.getElementById('spisak');
let db=null,cur=-1,bel={{}};
const mm=x=>`${{Math.floor(x/60)}}:${{String(Math.floor(x%60)).padStart(2,'0')}}`;
const idi=t=>{{a.currentTime=t;a.play().catch(()=>{{}})}};
document.querySelectorAll('.sk').forEach(b=>b.addEventListener('click',()=>idi(+b.dataset.t)));
ss.forEach(s=>{{s.tabIndex=0;s.addEventListener('click',()=>idi(+s.dataset.t));s.addEventListener('keydown',e=>{{if(e.key==='Enter')idi(+s.dataset.t)}})}});
a.addEventListener('timeupdate',()=>{{const t=a.currentTime;let k=-1;for(let i=0;i<ss.length;i++){{if(+ss[i].dataset.t<=t+0.05)k=i;else break}}
 if(k!==cur){{if(cur>=0)ss[cur].classList.remove('now');cur=k;if(k>=0){{ss[k].classList.add('now');const r=ss[k].getBoundingClientRect(),h=document.querySelector('header').getBoundingClientRect().bottom;if(r.top<h||r.bottom>innerHeight)scrollBy({{top:r.top-h-40,behavior:'smooth'}})}}}}}});
const risuvai=()=>{{const L=Object.entries(bel).filter(([k,v])=>v&&v.k).sort((x,y)=>x[1].t-y[1].t);sp.replaceChildren();
 L.forEach(([k,v])=>{{const li=document.createElement('li'),b=document.createElement('button');b.type='button';b.textContent=mm(v.t);b.addEventListener('click',()=>idi(v.t));
  li.append(b,document.createTextNode(v.k));sp.append(li)}});st.textContent=L.length?`Бележки: ${{L.length}}.`:'Бележките се пазят тук; засега няма.'}};
document.getElementById('bz').addEventListener('click',async()=>{{const k=bk.value.trim();if(!k)return;if(!db){{st.textContent='Бележките не са свързани — пиши ми в чата.';return}}
 const t=Math.round(a.currentTime*10)/10,id='b'+Date.now(),d={{t,s:cur,k,at:Date.now()}};bel[id]=d;risuvai();st.textContent='пази се…';
 try{{await db.doc('belejki/'+id).set(d);bk.value='';st.textContent='Запазено.'}}catch(e){{st.textContent='Не се запази.'}}}});
const timer=setTimeout(()=>{{st.textContent='Бележките не се свързаха. Пиши ми ги в чата.'}},10000);
window.claude?.use?.('db').then(x=>{{if(!x){{clearTimeout(timer);st.textContent='Бележките не са достъпни тук.';return}}db=x;
 x.collection('belejki').onSnapshot(q=>{{clearTimeout(timer);bel={{}};q.docs.forEach(d=>bel[d.id]=d.data());risuvai()}},()=>{{clearTimeout(timer);st.textContent='Грешка при връзката.'}})}}).catch(()=>clearTimeout(timer));
}}
</script></body></html>'''
open(f'{D}/index.html','w').write(page); print('ok',len(S))
