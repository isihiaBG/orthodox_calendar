import sys,types,json; sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/orthodox_calendar/tools/tts')
b=types.ModuleType('bible_speak'); b.bible_text=lambda t,*a,**k:t; sys.modules['bible_speak']=b
from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import azure_life as Z, pilot as PL
P=Path('/tmp/claude-0/s/710428518960/scratchpad')
lex=PL.load_lexicon(); k=PL.LEXICON; PL.LEXICON=Path('stress_zhitia06_index_split_536.txt'); own=PL.load_lexicon(); PL.LEXICON=k
lex=dict(sorted({**lex,**own}.items(),key=lambda kv:-kv[0].count(' ')))
S=json.load(open('review/teofil/final/index_split_536.json'))['sents']; M=json.load(open('mesta_zhitia06_index_split_536.json'))
V={('b2',67,'бесовски'):['бесооовски','бесоооовски','бесооооовски','бесо-овски','бес-оовски','§bɛˈsoovski','§bɛˈsɔɔɔɔvski'],
   ('e2',182,'подкрепих'):['подкрепи-их','подкрепииих','подкрепиииих','подкрепи́х','подкрепѝх','пот крипиих','§putkrɛˈpiiiiix']}
def one(z):
    d,i,w,n,x=z; base=S[i]['s']; a=base.index(w)
    m=[q for q in M if q['s']==i and q['a']!=a]+[{'s':i,'a':a,'b':a+len(w),'w':w,'x':x}]
    sp,zam=Z.postavi(base,m,i); sp=PL.apply_lexicon(PL.expand_abbr(sp),lex); inner,_=Z.razgani(sp,zam)
    pcm=Z.trim(Z.synth_pcm('dummy','northeurope',_,'-12%',inner)); (P/d/f'{n}.pcm').write_bytes(pcm); return d,n,x,round(len(pcm)/48000,2)
J=[(d,i,w,n+7,x) for (d,i,w),xs in V.items() for n,x in enumerate(xs)]
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one,J): print(*r)
