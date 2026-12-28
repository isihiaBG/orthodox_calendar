# Страницата с пробите за 092 → probi/index.html (публикува се с mp3-ките)
import json,html
from pathlib import Path
D=Path(__file__).resolve().parent
rez=json.load(open(D/'probi_rez.json'))
sp={x['n']:x for x in json.load(open(D/'spisak.json'))}
IME={'korab':'Правило за „кораб“','posle':'Правило за „после“','obarna':'Правило за „обърн-“','otche':'Правило за „о́тче“','nash':'Правило за „наш-“','monas':'Правило за „мона́х-“','shiiata':'Правило за „мона́х-“','rabi':'Правило за „раби́“'}
grupi={}
for x in rez: grupi.setdefault(x['id'],[]).append(x)
def zaglavie(id_,xs):
    nn=[n for n in xs[0]['nn'] if isinstance(n,int)]
    if id_.startswith('kalinik'): return 'Старецът с гласа на о. Калиник'
    for k,v in IME.items():
        if id_.startswith(k) and k!='shiiata': return v
    return 'Поправка'
sec=[]
for i,(id_,xs) in enumerate(grupi.items(),1):
    nn=[n for n in xs[0]['nn'] if isinstance(n,int)]
    avt=' · '.join(f"№{n}: {sp[n]['avtor']}" for n in nn if n in sp)
    izb=[[x['lab'],'Одобрявам '+x['lab']] for x in xs]+[['otkaz','Отхвърлям'],['drugo','Друго (в коментара)']]
    h=f"<section data-id='{id_}' data-izbori='{html.escape(json.dumps(izb,ensure_ascii=False))}'>"
    h+=f"<h2>{i}. {html.escape(zaglavie(id_,xs))}</h2>"
    if avt: h+=f"<p class='a'>{html.escape(avt)}</p>"
    h+=f"<p class='t'><b>Сега</b> — {html.escape(xs[0]['sega'])}</p><audio controls preload='none' src='{id_}_sega.mp3'></audio>"
    for x in xs:
        h+=f"<p class='t'><b>{html.escape(x['lab'])}</b> — {html.escape(x['seg'])}</p><audio controls preload='none' src='{x['mp3']}'></audio>"
    sec.append(h+"</section>")
tpl=open(D.parent/'slushane023c_stranica'/'index.html').read()
head,rest=tpl.split('<main>',1)
script=rest[rest.index('</main>'):]
head=head.replace('Богоявление (023) — „подобие на гълъб“ — проби за поправка','Ксенофонт и Мария (092) — проби по слушане').replace('slushane023c_stranica','slushane092')
head=head.replace('</style>','.a{color:#7a3b1e;font-size:14px;margin:4px 0}</style>',1)
uvod=("<h1>Ксенофонт и Мария (092): проби по слушане</h1>"
 "<p class='t'>За всяко място: как звучи сега и пробите. Където в едно изречение има няколко поправки, пробата е с всичките наведнъж. "
 "Избери „Одобрявам …“, „Отхвърлям“ или „Друго“; коментар може да се пише при всеки избор. Изборът се запазва сам.</p>"
 "<p class='t'>При правилата („кораб“, „после“, „обърн-“, „о́тче“, „наш-“, „мона́х-“, „раби́“) одобреният вариант ще се приложи на всички места в житието.</p>"
 "<p class='t'>Без проба (ще се чуят в кръпките): №6, 12, 14, 18, 20, 22–24, 32, 34, 36, 42, 44, 48, 50, 52–56, 72–74, 76, „моряците“.</p>")
out=head+'<main>'+uvod+''.join(sec)+script
# коментарът — винаги видим
out=out.replace("u.ko.classList.toggle('on', d.izbor === 'drugo');","u.ko.classList.add('on');")
out=out.replace("stan[u.id] = {...(stan[u.id] || {izbor: 'drugo'}), komentar: u.ta.value}","stan[u.id] = {...(stan[u.id] || {}), komentar: u.ta.value}")
out=out.replace("const id = GL + '_' + String(i + 1).padStart(2, '0');","const id = GL + '_' + s.dataset.id;")
(D/'probi'/'index.html').write_text(out)
print(len(sec),'раздела')
