# Кои изречения в сменените парчета трябват наново (платено) и кои се покриват от одобрени проби
import json,re,difflib,sys
from pathlib import Path
D=Path(__file__).resolve().parent
z=json.load(open('/home/mypc/orthodox_calendar/tools/tts/zapis/zhitia01__index_split_092.json'))
sent=json.load(open('/tmp/claude-1000/razlika092_sent.json'))
O=json.load(open(D/'odobreni.json'))
mp=json.load(open('/home/mypc/orthodox_calendar/tools/tts/work/zhitia01_marked.json'))
B=[c for c in mp if c['file']=='index_split_092'][0]['blocks']
STAREC=[113,114,115,117,121,125,127,131,136,141,143,147,151,157]
pl=lambda s:re.sub('[\u0301\u0300]','',s).replace('-','')
st_pieces=set()
for b in STAREC:
    t=pl(B[b]['text']).strip()
    h=[i for i,s in enumerate(sent) if pl(s).strip().startswith(t[:30]) ]
    assert len(h)==1,(b,h); st_pieces.add(h[0])
def izrecheniya(t):
    out=[];st=0
    for m in re.finditer(r'[.!?;]["“”«»]?(\s+|$)',t):
        out.append((st,m.end())); st=m.end()
    if st<len(t): out.append((st,len(t)))
    return out
plan=[];tot=0
for i,(zz,nt) in enumerate(zip(z,sent)):
    ot=zz['t']
    if ot==nt and i not in st_pieces: continue
    if i in st_pieces:
        pr=[x for x in O if x['key'].startswith('kalinik') and x['seg'].strip()==nt.strip()]
        plan.append({'ci':i,'cel':True,'sp':'kalinik','proba':pr[0]['fajl'] if pr else None,'t':nt})
        if not pr: tot+=len(nt)
        continue
    sm=difflib.SequenceMatcher(None,ot,nt,autojunk=False)
    reg=[(j1,j2) for tag,i1,i2,j1,j2 in sm.get_opcodes() if tag!='equal']
    units=[]
    for a,b in izrecheniya(nt):
        if not any(a<=j1<b or a<j2<=b or (j1<=a and j2>=b) for j1,j2 in reg): continue
        # покрито ли е от одобрена проба (откъсът на пробата обхваща всички разлики в изречението)
        rr=[(j1,j2) for j1,j2 in reg if a<=j1<b or a<j2<=b]
        cov=None
        for x in O:
            p=nt.find(x['seg'])
            if p>=0 and all(p<=j1 and j2<=p+len(x['seg']) for j1,j2 in rr): cov=x; break
        units.append({'a':a,'b':b,'proba':cov['fajl'] if cov else None,'seg':cov['seg'] if cov else nt[a:b].strip()})
        if not cov: tot+=len(nt[a:b])
    plan.append({'ci':i,'cel':False,'sp':'narrator_slovo','units':units})
json.dump(plan,open(D/'krapki_plan.json','w'),ensure_ascii=False,indent=1)
n_new=sum(1 for p in plan if not p['cel'] for u in p['units'] if not u['proba'])+sum(1 for p in plan if p['cel'] and not p['proba'])
n_pr=sum(1 for p in plan if not p['cel'] for u in p['units'] if u['proba'])+sum(1 for p in plan if p['cel'] and p['proba'])
print('парчета:',len(plan),'| изречения наново:',n_new,'| от одобрени проби:',n_pr,'| знаци наново:',tot,'≈ кредити',tot//2)
print('старецът:',sorted(st_pieces))
