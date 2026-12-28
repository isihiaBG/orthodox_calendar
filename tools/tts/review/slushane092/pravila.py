# Правилата за кръпките на 092: одобрените проби + правилата за думи → (входен откъс, краен текст)
import json,re,sys,io,contextlib
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E, krapki as K
E.SGLOBKA_D=Path('/tmp/claude-1000/razlika092_sg')
B,CH='zhitia01','index_split_092'
with contextlib.redirect_stdout(io.StringIO()): vh,sent=K.vhodove(B,CH)
vs=list(dict.fromkeys(a for a,b in vh))
O=json.load(open(Path(__file__).parent/'odobreni.json'))
rules=[];pokr=[]   # покрити участъци (парче, начало, край) — правилата за думи не ги пипат
for x in O:
    old=x.get('sega'); new=x['seg']
    if x['key']=='korab1b|kr': old=next(y for y in O if y['key']=='korab3|Г') and json.load(open(Path(__file__).parent/'probi_rez.json'))
    if not isinstance(old,str):
        old=[y for y in json.load(open(Path(__file__).parent/'probi_rez.json')) if y['id']=='korab1'][0]['sega']
    if x['key'].startswith('kalinik'):
        old=[t for t in sent if t.strip()[:25].replace(',','')==new.strip()[:25].replace(',','')]
        assert len(old)==1,x['key']; old=old[0].strip()
    if x['key']=='rabite2|А': old=old.replace('случи́ло','слу́чило')
    hits=[i for i,t in enumerate(sent) if old in t]
    if len(hits)!=1: print('⚠ не е единствено:',x['key'],len(hits)); continue
    if old==new: continue
    pat,nov=K.pravilo(old,new,vs,vh)
    rules.append((re.escape(pat),nov,x['key']))
    i=hits[0]; a=sent[i].find(old); pokr.append((i,a,a+len(old)))
W=[(r'(?<!\w)ко́раб','ко̀раб'),(r'(?<!\w)([Пп])о́сле(?!\w)',r'\1о̀сле'),(r'(?<!\w)([Нн])а́ш',r'\1а̀ш'),
   (r'(?<!\w)мона́си','мо-на́си'),(r'(?<!\w)мона́шеск','мо-на́шеск'),(r'(?<!\w)объъ?́рн','у-бъ̀рн'),(r'(?<!\w)Объъ?́рн','У-бъ̀рн'),
   (r'(?<!\w)([Оо])́тче',r'\1̀тче'),(r'(?<!\w)раби\u0300те|(?<!\w)раби́те','ра-би́те')]
for i,t in enumerate(sent):
    for rx,rep in W:
        for m in re.finditer(rx,t):
            if any(i==pi and pa<=m.start()<pb for pi,pa,pb in pokr): continue
            # изречението около думата
            st=max([q.end() for q in re.finditer(r'[.!?;:,–]\s+',t[:m.start()])]+[0])
            q=re.search(r'[.!?;:,–]',t[m.end():]); en=m.end()+q.end() if q else len(t)
            old=t[st:en]; new=old[:m.start()-st]+m.expand(rep)+old[m.end()-st:]
            try: pat,nov=K.pravilo(old,new,vs,vh)
            except SystemExit:
                st=max([q.end() for q in re.finditer(r'[.!?;:]\s+',t[:m.start()])]+[0])
                q=re.search(r'[.!?;]',t[m.end():]); en=m.end()+q.end() if q else len(t)
                old=t[st:en]; new=old[:m.start()-st]+m.expand(rep)+old[m.end()-st:]
                try: pat,nov=K.pravilo(old,new,vs,vh)
                except SystemExit as e: print('⚠',i,old,e); continue
            rules.append((re.escape(pat),nov,'дума: '+m.group(0)))
print(len(rules),'правила')
json.dump(rules,open(Path(__file__).parent/'pravila.json','w'),ensure_ascii=False,indent=1)
