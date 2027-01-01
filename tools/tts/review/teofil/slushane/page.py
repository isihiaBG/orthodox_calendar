# Страницата за слушане на цялата повест (Калина) с бележки по ударенията и превода.
# Думите са докосваеми: избираш вярната ударена гласна (db: udar/s<№>_w<№>),
# към изречението — друг превод и бележка (db: prevod/s<№>).
# Вход: out/zhitia06/index_split_536.{mp3,json}. Пускане: python3 page.py [кръг]
import json,html,os,re,shutil,sys
D=os.path.dirname(os.path.abspath(__file__)); T='/home/mypc/orthodox_calendar/tools/tts/out/zhitia06/index_split_536'
kr=sys.argv[1] if len(sys.argv)>1 else '1'
j=json.load(open(T+'.json')); shutil.copy(T+'.mp3',f'{D}/povest.mp3')
DUMA=re.compile(r'[А-Яа-яЁёЍѝ\u0300\u0301]+(?:-[А-Яа-яЁёЍѝ\u0300\u0301]+)*')
def izrechenie(i,s):
    # думите стават <span class="w">, останалото (препинателни, интервали) се пази дословно
    out=[];pos=0;w=0
    for m in DUMA.finditer(s):
        out.append(html.escape(s[pos:m.start()]))
        out.append(f'<span class="w" data-j="{w}">{html.escape(m.group())}</span>')
        pos=m.end();w+=1
    out.append(html.escape(s[pos:]))
    return f'<span class="s" data-i="{i}" data-t="{s_t(i)}" data-e="{s_e(i)}">{"".join(out)}</span> '
S=j['sents']; s_t=lambda i:S[i]['t']; s_e=lambda i:S[i]['e']
rows=[];pp=-1
for i,s in enumerate(S):
    if s['p']!=pp and rows: rows.append('</div><div class="par">')
    pp=s['p']; rows.append(izrechenie(i,s['s']))
body='<div class="par">'+''.join(rows)+'</div>'
page=f'''<!DOCTYPE html><html lang="bg"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Теофил — ударенията и преводът</title>
<meta name="claude:search" content="Страница за преглед на аудиозапис на житие със синтетичен глас. Текстът е разделен на изречения и думи; с докосване на дума се отбелязва вярното ударение, а към изречението се предлага друг превод и бележка.">
<link href="https://fonts.googleapis.com/css2?family=Alegreya:wght@400;700&family=Alegreya+Sans:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#f4f1eb,#131211);--ink:light-dark(#27221d,#ebe4da);--mute:light-dark(#6d645b,#a69b90);--card:light-dark(#fff,#1e1b19);--acc:light-dark(#2f5e7a,#8cc2e0);--hl:light-dark(#fbeec2,#3b3420);--line:light-dark(#e3dbd0,#302a26);--no:light-dark(#a33a2a,#ee8f7d);--pr:light-dark(#6a4a9a,#c3a6ef)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 "Alegreya Sans",system-ui,sans-serif}}
header{{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}}
header .in{{max-width:780px;margin:0 auto}} h1{{font:700 22px/1.15 Alegreya,serif;margin:0 0 6px}}
audio{{width:100%}} #st{{color:var(--mute);font-size:14px;margin-top:4px}}
main{{max-width:780px;margin:0 auto;padding:18px 16px 70vh}}
.par{{font:19px/1.75 Alegreya,serif;margin:0 0 14px}}
.s{{border-radius:4px;padding:1px 0;scroll-margin-top:170px}} .s.now{{background:var(--hl)}}
.s.pr{{box-shadow:inset 0 -2px var(--pr)}} .s.pr::after{{content:" ✎";color:var(--pr);font-size:.8em}}
.w{{cursor:pointer;border-radius:3px}} .w:hover{{background:var(--line)}}
.w.ud{{color:var(--no);font-weight:700;text-decoration:underline wavy var(--no) 1px;text-underline-offset:4px}}
.w.km{{text-decoration:underline dotted var(--pr) 2px;text-underline-offset:4px}}
.w.sel{{outline:2px solid var(--acc);outline-offset:1px}}
#box{{position:fixed;left:50%;bottom:10px;transform:translateX(-50%);width:min(760px,calc(100% - 16px));max-height:min(72vh,640px);overflow:auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;box-shadow:0 6px 24px rgb(0 0 0/.18);display:none;z-index:3}}
#box.on{{display:block}}
.top{{display:flex;gap:8px;align-items:center;justify-content:space-between;margin-bottom:6px}}
.top b{{font-size:14px;color:var(--mute);font-weight:500}}
#bt{{font:18px/1.6 Alegreya,serif;margin:0 0 10px}}
h3{{font:500 14px/1.3 "Alegreya Sans",sans-serif;color:var(--mute);margin:10px 0 6px;text-transform:none}}
#lw{{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:6px}}
#lw button{{min-width:40px;min-height:44px;font:700 22px/1 Alegreya,serif;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);cursor:pointer}}
#lw button:disabled{{opacity:.45;cursor:default;border-color:transparent}}
#lw button.on{{background:var(--no);border-color:var(--no);color:var(--card)}}
.row{{display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
button.b{{min-height:44px;padding:0 14px;border-radius:8px;border:1px solid var(--line);background:transparent;color:var(--ink);font:inherit;cursor:pointer}}
input,textarea{{font:16px/1.45 inherit;padding:8px 10px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink);width:100%}}
input{{min-height:44px}} textarea{{font-family:Alegreya,serif;font-size:17px;min-height:4.8em;resize:vertical}}
.row input{{flex:1 1 220px;width:auto}}
#ws,#ps{{color:var(--mute);font-size:14px}}
#nowd{{font:700 20px Alegreya,serif}}
button:focus-visible,input:focus-visible,textarea:focus-visible,.w:focus-visible{{outline:2px solid var(--acc);outline-offset:2px}}
</style></head><body>
<header><div class="in"><h1>Повест за покаянието на Теофил: ударенията и преводът (кръг {kr})</h1>
<audio id="a" controls preload="metadata" src="povest.mp3"></audio>
<div id="st">Докосни дума: записът тръгва от нейното изречение и се отваря прозорчето.</div></div></header>
<main>{body}</main>
<div id="box" role="dialog" aria-label="Бележки към изречението">
<div class="top"><b id="bn"></b><div class="row"><button type="button" class="b" id="pl">▶ Изречението</button><button type="button" class="b" id="bx" aria-label="Затвори">✕</button></div></div>
<p id="bt"></p>
<div id="wbox"><h3>Ударението: докосни гласната, която трябва да е ударена, в <span id="nowd"></span></h3>
<div id="lw"></div>
<div class="row"><input id="wk" type="text" placeholder="Бележка за думата (по желание): как я казва" aria-label="Бележка за думата"><button type="button" class="b" id="wc">Махни отметката</button></div>
<div id="ws"></div></div>
<h3>Друг превод на изречението (поправи текста направо)</h3>
<textarea id="pt" aria-label="Друг превод на изречението"></textarea>
<div class="row" style="margin-top:6px"><input id="pk" type="text" placeholder="Бележка за изречението (по желание)" aria-label="Бележка за изречението"><button type="button" class="b" id="ps1">Запази</button><button type="button" class="b" id="pr0">Върни оригинала</button></div>
<div id="ps"></div>
</div>
<script>
{{
const a=document.getElementById('a'),S=[...document.querySelectorAll('.s')],$=id=>document.getElementById(id);
const box=$('box'),bt=$('bt'),lw=$('lw'),wk=$('wk'),ws=$('ws'),pt=$('pt'),pk=$('pk'),ps=$('ps'),st=$('st');
const VOW='аъоуеиюяѝАЪОУЕИЮЯЍ',KR='k{kr}';
let db=null,U={{}},P={{}},ci=null,cj=null,now=-1,stopAt=null;
const W=i=>[...S[i].querySelectorAll('.w')];
const orig=e=>e.dataset.o??(e.dataset.o=e.textContent);
const chisto=w=>w.replace(/[\\u0300\\u0301]/g,'');
const forma=(w,v)=>w.slice(0,v+1)+'\\u0301'+w.slice(v+1);
const paintW=(i,j)=>{{const e=W(i)[j],d=U[`s${{i}}_w${{j}}`];const o=orig(e);const sv=!!d&&d.v!=null;e.classList.toggle('ud',sv);e.classList.toggle('km',!!d&&!sv);e.textContent=sv?d.f:o;e.title=d?('вярно: '+d.f+(d.k?' — '+d.k:'')):''}};
const paintS=i=>{{const d=P['s'+i];S[i].classList.toggle('pr',!!(d&&(d.nov||d.k)))}};
const paintAll=()=>{{S.forEach((e,i)=>{{W(i).forEach((_,j)=>paintW(i,j));paintS(i)}});const nu=Object.keys(U).length,np=Object.values(P).filter(d=>d.nov||d.k).length;st.textContent=`Бележките са свързани. Ударения: ${{nu}}, изречения с превод или бележка: ${{np}}.`}};
const play=(i,samo)=>{{a.currentTime=+S[i].dataset.t;stopAt=samo?+S[i].dataset.e+0.35:null;a.play().catch(()=>{{}})}};
function renderBox(full){{
 const i=ci;$('bn').textContent='Изречение '+(i+1)+' от '+S.length;
 bt.replaceChildren();const src=S[i];
 src.childNodes.forEach(n=>{{if(n.nodeType===1&&n.classList.contains('w')){{const j=+n.dataset.j,b=document.createElement('span');b.className='w'+(n.classList.contains('ud')?' ud':'')+(j===cj?' sel':'');b.textContent=n.textContent;b.tabIndex=0;const go=()=>{{W(i).forEach(x=>x.classList.remove('sel'));W(i)[j].classList.add('sel');cj=j;renderBox(false)}};b.onclick=go;b.onkeydown=k=>{{if(k.key==='Enter')go()}};bt.append(b)}}else bt.append(n.textContent)}});
 const wb=$('wbox');if(cj===null){{wb.style.display='none'}}else{{wb.style.display='';const e=W(i)[cj],w=chisto(orig(e)),d=U[`s${{i}}_w${{cj}}`];
  $('nowd').textContent=d?d.f:w;lw.replaceChildren();[...w].forEach((c,v)=>{{const b=document.createElement('button');b.type='button';b.textContent=c;if(VOW.includes(c)){{b.setAttribute('aria-label','ударение на '+c+', буква '+(v+1));if(d&&d.v===v)b.classList.add('on');b.onclick=()=>saveW({{v}})}}else b.disabled=true;lw.append(b)}});
  wk.value=d?.k||'';ws.textContent=db?'':'бележките не са свързани'}}
 if(full){{if(!src.dataset.orig)src.dataset.orig=[...src.childNodes].map(n=>n.nodeType===1?orig(n):n.textContent).join('');const p=P['s'+i];pt.value=p?.nov||src.dataset.orig;pk.value=p?.k||'';ps.textContent=''}}
 box.classList.add('on')}}
const open=(i,j)=>{{if(mrasen())saveP(pt.value.trim());if(document.activeElement===wk||document.activeElement===pk)document.activeElement.blur();if(ci!==null&&S[ci])W(ci).forEach(e=>e.classList.remove('sel'));ci=i;cj=j;if(j!==null)W(i)[j].classList.add('sel');renderBox(true)}};
S.forEach((s,i)=>{{W(i).forEach((e,j)=>{{e.tabIndex=0;const go=ev=>{{ev.stopPropagation();play(i,false);open(i,j)}};e.addEventListener('click',go);e.addEventListener('keydown',k=>{{if(k.key==='Enter')go(k)}})}});
 s.addEventListener('click',()=>{{play(i,false);open(i,null)}})}});
a.addEventListener('timeupdate',()=>{{const t=a.currentTime;if(stopAt!==null&&t>=stopAt){{a.pause();stopAt=null}}
 let i=S.findIndex(e=>t>=+e.dataset.t&&t<+e.dataset.e+0.3);if(i!==now){{if(now>=0)S[now].classList.remove('now');now=i;if(i>=0){{S[i].classList.add('now');const r=S[i].getBoundingClientRect(),dolu=box.classList.contains('on')?box.getBoundingClientRect().top:innerHeight;if(r.top<150||r.bottom>dolu-10)S[i].scrollIntoView({{block:'start',behavior:'smooth'}})}}}}}});
$('pl').onclick=()=>play(ci,true);
$('bx').onclick=()=>{{if(mrasen())saveP(pt.value.trim());if(document.activeElement===wk)wk.blur();box.classList.remove('on');if(ci!==null)W(ci).forEach(e=>e.classList.remove('sel'));ci=cj=null}};
async function saveW(patch){{if(!db){{ws.textContent='бележките не са свързани';return}}const i=ci,j=cj,id=`s${{i}}_w${{j}}`,w=chisto(orig(W(i)[j]));const d={{...(U[id]||{{}}),...patch,w,s:i,j,kr:KR,t:Date.now()}};
 if(d.v==null&&!d.k){{delete U[id];paintW(i,j);renderBox(false);try{{await db.doc('udar/'+id).delete()}}catch(e){{}}return}}d.f=d.v!=null?forma(w,d.v):w;U[id]=d;paintW(i,j);renderBox(false);ws.textContent='пази се…';
 try{{await db.doc('udar/'+id).set(d);ws.textContent=d.v!=null?'запазено: '+d.f:'коментарът е запазен'}}catch(e){{ws.textContent='не се запази'}}}}
wk.addEventListener('change',()=>saveW({{k:wk.value.trim()}}));
$('wc').onclick=async()=>{{if(!db)return;const id=`s${{ci}}_w${{cj}}`;delete U[id];paintW(ci,cj);renderBox(false);try{{await db.doc('udar/'+id).delete();ws.textContent='махнато'}}catch(e){{ws.textContent='не се махна'}}}};
async function saveP(nov){{if(!db){{ps.textContent='бележките не са свързани';return}}const i=ci,id='s'+i,o=S[i].dataset.orig;const d={{orig:o,nov:(nov&&nov!==o)?nov:'',k:pk.value.trim(),s:i,kr:KR,t:Date.now()}};
 ps.textContent='пази се…';try{{if(!d.nov&&!d.k){{await db.doc('prevod/'+id).delete();delete P[id]}}else{{await db.doc('prevod/'+id).set(d);P[id]=d}}paintS(i);ps.textContent=d.nov||d.k?'запазено':'върнато към оригинала'}}catch(e){{ps.textContent='не се запази'}}}}
$('ps1').onclick=()=>saveP(pt.value.trim());
const mrasen=()=>ci!==null&&S[ci].dataset.orig!==undefined&&pt.value.trim()!==((P['s'+ci]?.nov)||S[ci].dataset.orig).trim();
pt.addEventListener('change',()=>{{if(mrasen())saveP(pt.value.trim())}});
pk.addEventListener('change',()=>saveP(pt.value.trim()));
$('pr0').onclick=()=>{{pt.value=S[ci].dataset.orig;saveP('')}};
const timer=setTimeout(()=>{{st.textContent='Бележките не се свързаха. Слушането работи, а грешките можеш да ми пишеш в чата.'}},10000);
let got=0;const ready=()=>{{if(++got>=2){{clearTimeout(timer)}}paintAll();if(ci!==null)renderBox(false)}};
window.claude?.use?.('db').then(x=>{{if(!x){{clearTimeout(timer);st.textContent='Бележките не са достъпни тук. Пиши ми в чата.';return}}db=x;
 x.collection('udar').onSnapshot(q=>{{U={{}};q.docs.forEach(d=>U[d.id]=d.data());ready()}},()=>{{clearTimeout(timer);st.textContent='Грешка при връзката с бележките.'}});
 x.collection('prevod').onSnapshot(q=>{{P={{}};q.docs.forEach(d=>P[d.id]=d.data());ready()}},()=>{{clearTimeout(timer);st.textContent='Грешка при връзката с бележките.'}});
}}).catch(()=>clearTimeout(timer));
}}
</script></body></html>'''
open(f'{D}/index.html','w').write(page); print('ok',len(S))
