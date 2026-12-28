# Генерира пробите от probi_plan.json (ПЛАЩА СЕ; автора: „Пускай“, 28.12.2026) + „сега“ от записа (безплатно).
import json,os,sys,subprocess,difflib
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent; O=D/'probi'; O.mkdir(exist_ok=True)
B,CH='zhitia01','index_split_092'
E.GLAVA['tek']=(B,CH); E.PINS[:]=[]
plan=json.load(open(D/(sys.argv[1] if len(sys.argv)>1 else 'probi_plan.json')))
z=json.loads((E.ZAPIS_D/f'{B}__{CH}.json').read_text())
sent=json.load(open('/tmp/claude-1000/razlika092_sent.json'))
k=E.key(); bud={'reserve':2000,'spent':0}
def mp3(pcm,f):
    subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(E.RATE),'-ac','1','-i','-','-b:a','64k',str(f)],input=pcm,check=True)
def sega(x):
    """Същото място от каченото парче (по подравняването му)."""
    zt=z[x['ci']]['t']; tt=sent[x['ci']]; a=tt.find(x['sega']); b=a+len(x['sega'])
    sm=difflib.SequenceMatcher(None,tt,zt,autojunk=False)
    def m(i):
        for p,q,n in sm.get_matching_blocks():
            if p<=i<p+n: return q+(i-p)
        best=min(sm.get_matching_blocks(),key=lambda r:abs(r[0]-i)); return best[1]
    za,zb=m(a),m(max(a,b-1))+1
    f=z[x['ci']]['f']; al=json.loads((E.CACHE/f'{f}.json').read_text()); pcm=(E.CACHE/f'{f}.pcm').read_bytes()
    t0=max(0,al['start'][za]-0.08); t1=min(al['end'][-1],al['end'][min(zb,len(al['end'])-1)]+0.25)
    return pcm[int(t0*E.RATE)*2:int(t1*E.RATE)*2]
done=set()
res=[]
for x in plan:
    if x['id'] not in done:
        mp3(sega(x),O/f"{x['id']}_sega.mp3"); done.add(x['id'])
    sp=x['sp']; old=E.VOICES[sp].get('speed')
    if x['speed']: E.VOICES[sp]['speed']=x['speed']
    os.environ['ELEVEN_POPRAVKA']=f'{B}/{CH}:'+x['seg']
    E.GLAVA['zapis']=None
    pcm,al=E._synth(k,sp,x['seg'],bud,x['prev'],x['nxt'],'text')
    E.VOICES[sp]['speed']=old
    lab={'А':'A','Б':'B','В':'V','Г':'G','К 0.92':'K092','К 0.85':'K085'}[x['lab']]
    f=O/f"{x['id']}_{lab}.mp3"; mp3(pcm,f)
    res.append({**x,'mp3':f.name,'fajl':E.GLAVA['fajl']})
    print(x['id'],x['lab'],len(x['seg']),flush=True)
json.dump(res,open(D/(sys.argv[2] if len(sys.argv)>2 else 'probi_rez.json'),'w'),ensure_ascii=False,indent=1)
print('кредити сега:',E.remaining(k))
