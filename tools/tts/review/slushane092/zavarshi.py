# 092: окончателните парчета по изборите на автора (кръгове 1–5, 28.12.2026) → zapis (безплатно)
import json,sys,subprocess,difflib,shutil,os
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent; C=E.CACHE
zp=E.ZAPIS_D/'zhitia01__index_split_092.json'; z=json.loads(zp.read_text())
s=json.load(open('/tmp/claude-1000/razlika092_sent.json'))
plan={x['ci']:x for x in json.load(open(D/'krapki_plan.json'))}
kr={int(k):v for k,v in json.load(open(D/'krapki_rez.json')).items()}
def txt(f): return ''.join(json.loads((C/f'{f}.json').read_text())['chars'])
F=dict(kr)
for ci in (86,96,174,175,198): del F[ci]            # остава досегашното цяло (автора)
k2=json.load(open(D/'krag2_rez.json')); izb2={'24':'A','28':'A','31':'B','61':'A','184':'A'}
for ci,v in k2.items():
    if ci in ('97','154'): continue
    F[int(ci)]=v[izb2.get(ci,'')]
F[97]='kr4_97B'; F[154]='kr5_154_2'
# 164, 190, 194: новите изречения — обратно старите; одобрените проби остават
for ci in (164,190,194):
    nt=txt(kr[ci]); ot=z[ci]['t']; tgt=kr[ci]
    sm=difflib.SequenceMatcher(None,nt,ot,autojunk=False)
    def m(i):
        for a,b,n in sm.get_matching_blocks():
            if a<=i<a+n: return b+i-a
        sys.exit(f'⚠ {ci}: позиция {i} без съответствие')
    for j,u in enumerate(x for x in plan[ci]['units'] if not x['proba']):
        a,b=u['a'],u['b']
        while nt[b-1].isspace(): b-=1
        while nt[a].isspace(): a+=1
        wt=nt[a:b]; ws=ot[m(a):m(b-1)+1]
        out=f'kr6_{ci}_{j}'
        subprocess.run([sys.executable,str(E.Path(E.__file__).parent/'krapka_duma.py') if hasattr(E,'Path') else '/home/mypc/orthodox_calendar/tools/tts/krapka_duma.py',z[ci]['f'],tgt,ws,wt,out],check=True)
        tgt=out; nt=txt(tgt); sm=difflib.SequenceMatcher(None,nt,ot,autojunk=False)
    F[ci]=tgt
shutil.copy(zp,os.path.expanduser('~/claude-tmp/zapis_092_predi_krapki_final.json'))
for ci,f in sorted(F.items()):
    z[ci]={'t':txt(f),'f':f}
zp.write_text(json.dumps(z,ensure_ascii=False,indent=1) if zp.read_text().startswith('[\n') else json.dumps(z,ensure_ascii=False))
json.dump({str(k):v for k,v in sorted(F.items())},open(D/'okonchatelni.json','w'),ensure_ascii=False,indent=1)
print(len(F),'парчета сменени в записа')
