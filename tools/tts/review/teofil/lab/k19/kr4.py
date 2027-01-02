import sys,json,subprocess; sys.dont_write_bytecode=True
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import azure_life as Z, pilot as PL, numpy as np
P=Path('/tmp/claude-1000/s/438895706709/scratchpad')
try: key,reg=Z.P.creds()
except AttributeError: key,reg=PL.creds()
lex=PL.load_lexicon(); k=PL.LEXICON; PL.LEXICON=Path('stress_zhitia06_index_split_536.txt'); own=PL.load_lexicon(); PL.LEXICON=k
lex=dict(sorted({**lex,**own}.items(),key=lambda kv:-kv[0].count(' ')))
SS=json.load(open('review/teofil/final/index_split_536.json'))['sents']; M=json.load(open('mesta_zhitia06_index_split_536.json'))
i=147; w='посрамиш'; base=SS[i]['s']; a=base.index(w)
V=[None,'посра́миш','посра-миш','посраамиш','посрааамиш','§poˈsramiʃ','§poˈsraamiʃ','§puˈsraaamiʃ']
def one(n):
    x=V[n]; m=[q for q in M if q['s']==i and q['a']!=a]+([{'s':i,'a':a,'b':a+len(w),'w':w,'x':x}] if x else [])
    sp,zam=Z.postavi(base,m,i); sp=PL.apply_lexicon(PL.expand_abbr(sp),lex); inner,_=Z.razgani(sp,zam)
    if n==0: print(_)
    pcm=Z.trim(Z.synth_pcm(key,reg,_,'-12%',inner)); (P/f'p/{n}.pcm').write_bytes(pcm)
    c=pcm[-int(4.2*24000)*2:]
    subprocess.run(['ffmpeg','-y','-v','error','-f','s16le','-ar','24000','-ac','1','-i','-','-af','afade=in:d=0.05','-b:a','96k',str(P/f'str6/posramish-{n}.mp3')],input=c,check=True)
    return n,x,round(len(pcm)/48000,2)
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(one,range(len(V))): print(*r)
g=np.frombuffer((P/'p/0.pcm').read_bytes(),np.int16).astype(float)
b=subprocess.run(['ffmpeg','-v','error','-ss',str(SS[i]['t']),'-t',str(SS[i]['e']-SS[i]['t']+.3),'-i','out/zhitia06/index_split_536.mp3','-f','s16le','-ar','24000','-ac','1','-'],capture_output=True).stdout
y=np.frombuffer(b,np.int16).astype(float); L=len(g)+len(y); c=np.fft.irfft(np.fft.rfft(y,2*L)*np.conj(np.fft.rfft(g,2*L))); q=int(np.argmax(c[:L])); s=y[q:q+len(g)]; h=g[:len(s)]
print('„сега“ спрямо качения: корелация',round(float(s@h/np.sqrt((s@s)*(h@h))),4),'отместване',q)
