# Страницата за слушане на цялата повест (Калина): записът + изреченията с „Става / Не става“
# и коментар (db: belejki/s<№>). Вход: out/zhitia06/index_split_536.{mp3,json}.
import json,html,os,shutil,sys
D=os.path.dirname(os.path.abspath(__file__)); T='/home/mypc/orthodox_calendar/tools/tts/out/zhitia06/index_split_536'
kr=sys.argv[1] if len(sys.argv)>1 else '1'
j=json.load(open(T+'.json')); shutil.copy(T+'.mp3',f'{D}/povest.mp3')
rows=[];pp=-1
for i,s in enumerate(j['sents']):
    if s['p']!=pp and rows: rows.append('</div><div class="par">')
    pp=s['p']
    rows.append(f'<span class="s" data-i="{i}" data-t="{s["t"]}" data-e="{s["e"]}">{html.escape(s["s"])}</span> ')
body='<div class="par">'+''.join(rows)+'</div>'
page=f'''<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Теофил — слушане на цялата повест</title>
<meta name="claude:search" content="Страница за слушане на аудиозапис на житие със синтетичен глас. Текстът е разделен на изречения, текущото се осветява, а с докосване на изречение се пуска оттам и се отбелязва „Става“ или „Не става“ с коментар.">
<link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@400;700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f1eb,#131211);--ink:light-dark(#27221d,#ebe4da);--mute:light-dark(#6d645b,#a69b90);--card:light-dark(#fff,#1e1b19);--acc:light-dark(#2f5e7a,#8cc2e0);--hl:light-dark(#fbeec2,#3b3420);--line:light-dark(#e3dbd0,#302a26);--ok:light-dark(#2e7d4f,#7fd1a0);--no:light-dark(#a33a2a,#ee8f7d)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "Alegreya Sans",system-ui,sans-serif}}
header{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}}
header .in{{max-width:780px;margin:0 auto}} h1{{font:700 24px/1.15 Alegreya,serif;margin:0 0 6px}}
audio{{width:100%}} #st{{color:var(--mute);font-size:14px;margin-top:4px}}
main{{max-width:780px;margin:0 auto;padding:18px 16px 60vh}}
.par{{font:19px/1.7 Alegreya,serif;margin:0 0 14px}}
.s{{cursor:pointer;border-radius:4px;padding:1px 0}} .s:hover{{background:var(--line)}}
.s.now{{background:var(--hl)}} .s.da{{box-shadow:inset 0 -2px var(--ok)}} .s.ne{{box-shadow:inset 0 -3px var(--no);background:color-mix(in srgb,var(--no) 12%,transparent)}}
.s.kom::after{{content:" ✎";color:var(--acc);font-size:.8em}}
#box{{position:fixed;left:50%;bottom:12px;transform:translateX(-50%);width:min(760px,calc(100% - 20px));background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px;box-shadow:0 6px 24px rgb(0 0 0/.18);display:none;z-index:3}}
#box.on{{display:block}} #bt{{font:16px/1.4 Alegreya,serif;margin:0 0 8px;max-height:5.6em;overflow:auto}}
.fb{{display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.fb button{{min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;cursor:pointer}}
.fb button.da.on{{background:var(--ok);border-color:var(--ok);color:var(--card)}} .fb button.ne.on{{background:var(--no);border-color:var(--no);color:var(--card)}}
.fb input{{flex:1 1 220px;min-height:44px;font:16px inherit;padding:0 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}}
button:focus-visible,input:focus-visible,.s:focus-visible{{outline:2px solid var(--acc);outline-offset:2px}}
#bs{{color:var(--mute);font-size:14px}}
</style></head><body>
<header><div class="in"><h1>Повест за покаянието на Теофил: Калина, кръг {kr}</h1>
<audio id="a" controls preload="metadata" src="povest.mp3"></audio>
<div id="st">Докосни изречение: записът тръгва оттам и се отваря прозорчето за оценка.</div></div></header>
<main>{body}</main>
<div id="box" role="dialog" aria-label="Оценка на изречението"><p id="bt"></p>
<div class="fb"><button type="button" class="da">Става</button><button type="button" class="ne">Не става</button>
<input id="bk" type="text" placeholder="Коментар: коя дума и как я казва" aria-label="Коментар"><button type="button" id="bx" aria-label="Затвори">✕</button><span id="bs"></span></div></div>
<script>
{{
const a=document.getElementById('a'),S=[...document.querySelectorAll('.s')],box=document.getElementById('box'),bt=document.getElementById('bt'),bk=document.getElementById('bk'),bs=document.getElementById('bs'),st=document.getElementById('st');
const KR='k{kr}_';let db=null,data={{}},cur=null,now=-1;
const paint=i=>{{const d=data['s'+i]||{{}},e=S[i];e.classList.toggle('da',d.o==='da');e.classList.toggle('ne',d.o==='ne');e.classList.toggle('kom',!!d.k)}};
const open=i=>{{cur=i;const d=data['s'+i]||{{}};bt.textContent=(i+1)+'. '+S[i].textContent;box.classList.add('on');bk.value=d.k||'';bs.textContent=db?'':'оценките не са свързани';
 box.querySelector('.da').classList.toggle('on',d.o==='da');box.querySelector('.ne').classList.toggle('on',d.o==='ne')}};
S.forEach((e,i)=>{{e.tabIndex=0;const go=()=>{{a.currentTime=+e.dataset.t;a.play().catch(()=>{{}});open(i)}};e.addEventListener('click',go);e.addEventListener('keydown',k=>{{if(k.key==='Enter')go()}})}});
a.addEventListener('timeupdate',()=>{{const t=a.currentTime;let i=S.findIndex(e=>t>=+e.dataset.t&&t<+e.dataset.e+0.3);if(i!==now){{if(now>=0)S[now].classList.remove('now');now=i;if(i>=0){{S[i].classList.add('now');const r=S[i].getBoundingClientRect();if(r.top<140||r.bottom>innerHeight-180)S[i].scrollIntoView({{block:'center',behavior:'smooth'}})}}}}}});
const save=async patch=>{{if(!db||cur===null)return;const id='s'+cur,d={{...(data[id]||{{}}),...patch,t:Date.now(),kr:KR}};data[id]=d;paint(cur);open(cur);bs.textContent='пази се…';
 try{{await db.doc('belejki/'+id).set(d);bs.textContent='запазено'}}catch(e){{bs.textContent='не се запази'}}}};
box.querySelector('.da').addEventListener('click',()=>save({{o:(data['s'+cur]||{{}}).o==='da'?null:'da'}}));
box.querySelector('.ne').addEventListener('click',()=>save({{o:(data['s'+cur]||{{}}).o==='ne'?null:'ne'}}));
bk.addEventListener('change',()=>save({{k:bk.value.trim()}}));
document.getElementById('bx').addEventListener('click',()=>{{box.classList.remove('on');cur=null}});
const timer=setTimeout(()=>{{st.textContent='Оценките не се свързаха. Слушането работи, а грешките можеш да ми пишеш в чата.'}},10000);
window.claude?.use?.('db').then(x=>{{if(!x){{clearTimeout(timer);st.textContent='Оценките не са достъпни тук. Пиши ми в чата.';return}}
 db=x;x.collection('belejki').onSnapshot(q=>{{clearTimeout(timer);data={{}};q.docs.forEach(d=>data[d.id]=d.data());S.forEach((e,i)=>paint(i));const n=Object.values(data).filter(d=>d.o==='ne').length;st.textContent='Оценките са свързани. Отбелязани като „не става“: '+n+'.'}},()=>{{clearTimeout(timer);st.textContent='Грешка при връзката с оценките.'}})}}).catch(()=>{{clearTimeout(timer)}});
}}
</script></body></html>'''
open(f'{D}/index.html','w').write(page); print('ok',len(j['sents']))
