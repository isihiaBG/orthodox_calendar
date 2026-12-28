# Кръпките на 092 (ПЛАЩА СЕ; автора: кръпки, не нов запис, 28.12.2026). Изход: work/eleven_cache/kr092_<парче>
import json,os,sys,re,difflib
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent
B,CH='zhitia01','index_split_092'; R=E.RATE; C=E.CACHE
E.GLAVA['tek']=(B,CH); E.GLAVA['zapis']=None; E.PINS[:]=[]
z=json.loads((E.ZAPIS_D/f'{B}__{CH}.json').read_text())
sent=json.load(open('/tmp/claude-1000/razlika092_sent.json'))
plan=json.load(open(D/'krapki_plan.json'))
CHAKA=set(int(x) for x in os.environ.get('CHAKA','').split(',') if x)   # парчета с неизбрани проби
k=E.key(); bud={'reserve':2000,'spent':0}
def gen(sp,text,prev,nxt,speed=None):
    old=E.VOICES[sp].get('speed')
    if speed: E.VOICES[sp]['speed']=speed
    os.environ['ELEVEN_POPRAVKA']=f'{B}/{CH}:'+text
    pcm,al=E._synth(k,sp,text,bud,prev,nxt,'text'); E.VOICES[sp]['speed']=old
    return pcm,al,E.GLAVA['fajl']
rez={}
for p in plan:
    ci=p['ci']
    if ci in CHAKA: continue
    nt=sent[ci]
    if p['cel']:
        f=p['proba'] or gen('kalinik',nt,''.join(sent[max(0,ci-2):ci])[-600:],''.join(sent[ci+1:ci+3])[:600],0.85)[2]
        al=json.loads((C/f'{f}.json').read_text()); assert ''.join(al['chars'])==nt,(ci,''.join(al['chars'])[:60],nt[:60])
        rez[ci]=f; print(ci,'старецът',f,flush=True); continue
    ot=z[ci]['t']; of=z[ci]['f']
    o=json.loads((C/f'{of}.json').read_text()); po=(C/f'{of}.pcm').read_bytes(); assert ''.join(o['chars'])==ot
    sm=difflib.SequenceMatcher(None,ot,nt,autojunk=False); ops=sm.get_opcodes()
    def m(x,kraj):   # позиция в новия → в стария
        for tag,a0,a1,b0,b1 in ops:
            if tag=='equal' and (b0<=x<b1 or (kraj and b0<x<=b1)): return a0+x-b0
            if tag!='equal' and ((not kraj and x==b0) or (kraj and x==b1)): return a0 if not kraj else a1
        raise SystemExit(f'⚠ {ci}: граница {x} в сменен текст')
    U=[]
    for u in p['units']:
        if u['proba']:
            a=nt.find(u['seg']); b=a+len(u['seg']); f=u['proba']
        else:
            a,b=u['a'],u['b']
            while nt[b-1].isspace(): b-=1
            while nt[a].isspace(): a+=1
            f=gen('narrator_slovo',nt[a:b],nt[:a][-600:],nt[b:][:600])[2]
        U.append((a,b,f))
    U.sort()
    pcm,chs,st,en,t=[b''],[],[],[],[0.0]
    def add(al,pp,a,b,ca,cb):
        seg=pp[int(a*R)*2:int(b*R)*2]
        for q in range(ca,cb):
            chs.append(al['chars'][q]); st.append(max(0,al['start'][q]-a)+t[0]); en.append(max(0,min(al['end'][q],b)-a)+t[0])
        pcm[0]+=seg; t[0]+=len(seg)/2/R
    tc,cc=0.0,0
    for a,b,f in U:
        n=json.loads((C/f'{f}.json').read_text()); pn=(C/f'{f}.pcm').read_bytes()
        assert ''.join(n['chars'])==nt[a:b],(ci,''.join(n['chars']),nt[a:b])
        oa,ob=m(a,False),m(b,True)
        lead,tail=n['start'][0],len(pn)/2/R-n['end'][-1]
        if oa>0:
            pe=max(q for q in range(oa) if not ot[q].isspace())
            add(o,po,tc,max(o['end'][pe]+0.03,o['start'][oa]-lead),cc,oa)
        add(n,pn,0,len(pn)/2/R,0,len(n['chars']))
        if ob<len(ot):
            nx=min(q for q in range(ob,len(ot)) if not ot[q].isspace())
            tc=max(o['end'][ob-1],min(o['start'][nx]-0.03,o['end'][ob-1]+tail))
        else: tc=len(po)/2/R
        cc=ob
    if cc<len(ot): add(o,po,tc,len(po)/2/R,cc,len(ot))
    got=''.join(chs)
    # знаците: старите извън кръпките + новите — трябва да дадат точно новия текст
    if got!=nt:
        q=next((i for i,(x,y) in enumerate(zip(got,nt)) if x!=y),min(len(got),len(nt)))
        sys.exit(f'⚠ знаците не съвпадат (парче {ci}, знак {q}):\n{got[max(0,q-60):q+60]}\n{nt[max(0,q-60):q+60]}')
    fn=f'kr092_{ci}'
    (C/f'{fn}.pcm').write_bytes(pcm[0]); (C/f'{fn}.json').write_text(json.dumps({'chars':chs,'start':st,'end':en},ensure_ascii=False))
    rez[ci]=fn; print(ci,len(U),'кръпки',flush=True)
json.dump(rez,open(D/'krapki_rez.json','w'),ensure_ascii=False,indent=1)
print('готово:',len(rez),'| кредити:',E.remaining(k))
