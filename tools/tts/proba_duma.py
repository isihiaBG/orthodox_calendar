#!/usr/bin/env python3
"""Бърза проба за дума(и) в глава + страница за автора (26.12.2026).
    python3 proba_duma.py <книга> <глава> "<откъс с думата, както е в текста за гласа>" <име> '<варианти>' "<заглавие>"
Вариантите са като в probi.py: '{"1":[["А","нова"],["Б","старо=>ново"]]}'. Думата за смяна е първата дума на откъса.
Записва review/<име>/ (items.json, 00.mp3 — сегашното изречение) и review/probi_<име>/ (страницата; пробите и „Сега“ —
цялото изречение). Пробите се плащат (probi.py)."""
import sys,json,subprocess,os,re
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); os.chdir(HERE)
S='/tmp/claude-1000/s/636397629503/scratchpad'
book,ch,otk,name,var,title=sys.argv[1:7]
os.environ['ELEVEN_SAMO_KESH']='1'
import eleven as E, udarenie_ot_zvuka as U
calls=U.collect(book,ch)
hit=[(i,c[0]) for i,c in enumerate(calls) if otk in c[0]]
assert len(hit)==1 and hit[0][1].count(otk)==1, f'откъсът е в {len(hit)} парчета'
ci,text=hit[0]; pos=text.index(otk); w=otk.split()[0]
it={'n':0,'w':w,'ctx':text[max(0,pos-60):pos+len(otk)+40],'alarm':0.0,'ci':ci,'t':0.0}
assert it['ctx'].find(w)==min(60,pos), 'думата се среща по-рано в контекста — дай по-дълъг откъс'
os.makedirs(f'review/{name}',exist_ok=True)
json.dump([it],open(f'review/{name}/items.json','w'),ensure_ascii=False)
out=f'{S}/probi_{name}.json'
subprocess.run(['python3','probi.py',book,ch,name,out,var],check=True)
P=json.load(open(out)); RT=E.RATE
def mp3(pcm,o): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(RT),'-ac','1','-i','-','-b:a','64k',o],input=pcm,check=True)
_,pcm,al,_,_=calls[ci]
a=max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])]+[0])
m=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); b=pos+m.end() if m else len(text); b=len(text[:b].rstrip())
mp3(pcm[int(max(0,al['start'][a]-0.1)*RT)*2:int((al['end'][b-1]+0.3)*RT)*2],f'review/{name}/00.mp3')
pg=f'probi_{name}'
subprocess.run(['python3','udarenie_probi_stranica.py',out,name,pg,title,pg],check=True,capture_output=True)
for p in P: mp3((E.CACHE/f"{p['h']}.pcm").read_bytes(),f'review/{pg}/01_'+{'А':'A','Б':'B','В':'V'}[p['lab']]+'.mp3')
subprocess.run(['cp',f'review/{name}/00.mp3',f'review/{pg}/01_sega.mp3'],check=True)
print('СТРАНИЦА', pg, sorted(os.listdir(f'review/{pg}')))
for p in P: print(p['lab'],p['seg'])
