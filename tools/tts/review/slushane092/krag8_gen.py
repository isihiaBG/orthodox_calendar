# 092, парче 170 „Ста́рецът ка́за на това́:“ — по-бавно (автора, 28.12.2026; ПЛАЩА СЕ — изрична молба)
import json,os,sys,subprocess
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import eleven as E
from pathlib import Path
D=Path(__file__).resolve().parent; O=D/'krag8'
B,CH='zhitia01','index_split_092'; E.GLAVA['tek']=(B,CH); E.GLAVA['zapis']=None; E.PINS[:]=[]
z=json.loads((E.ZAPIS_D/f'{B}__{CH}.json').read_text()); k=E.key(); bud={'reserve':2000,'spent':0}
t=z[170]['t']; prev=z[169]['t']; nxt=z[171]['t']
def mp3(f,o): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(E.RATE),'-ac','1','-i',str(E.CACHE/f'{f}.pcm'),'-b:a','64k',str(O/o)],check=True)
R={}
for v,sp in (('A',0.85),('B',0.8)):
    E.VOICES['narrator_slovo']['speed']=sp; os.environ['ELEVEN_POPRAVKA']=f'{B}/{CH}:'+t
    E._synth(k,'narrator_slovo',t,bud,prev,nxt,'text'); R[v]=E.GLAVA['fajl']; mp3(R[v],f'170{v}.mp3')
R['C']=z[170]['f']; mp3(R['C'],'170C.mp3')
json.dump({'170':R},open(D/'krag8_rez.json','w'),indent=1); print(R,'кредити:',E.remaining(k))
