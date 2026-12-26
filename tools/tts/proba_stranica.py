#!/usr/bin/env python3
"""Обща страница с проби за поправки по слушане (26.12.2026).
    python3 proba_stranica.py <книга> <глава> <spec.json> <папка> "<заглавие>"
spec.json: [["<откъс от текста за гласа; първата дума е за смяна>", [["А","нова"],["Б","старо=>ново"]]], ...]
Пробите се плащат само за нови изречения (кешът на eleven пази старите — пускай наново с допълнен spec).
Пробите и „Сега“ на страницата са цялото изречение. Страницата — review/<папка>_stranica/."""
import sys,json,subprocess,os,re
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); os.chdir(HERE)
book,ch,spec,name,title=sys.argv[1:6]
SP=json.load(open(spec))
os.environ['ELEVEN_SAMO_KESH']='1'
import eleven as E, udarenie_ot_zvuka as U
calls=U.collect(book,ch); RT=E.RATE
def mp3(pcm,o): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(RT),'-ac','1','-i','-','-b:a','64k',o],input=pcm,check=True)
os.makedirs(f'review/{name}',exist_ok=True)
items=[]; var={}
for k,(otk,vs) in enumerate(SP):
    hit=[(i,c[0]) for i,c in enumerate(calls) if otk in c[0]]
    assert len(hit)==1 and hit[0][1].count(otk)==1, f'„{otk}“ е в {len(hit)} парчета'
    ci,text=hit[0]; pos=text.index(otk); w=otk.split()[0]
    ctx=text[max(0,pos-60):pos+len(otk)+40]; assert ctx.find(w)==min(60,pos), f'„{w}“ се среща по-рано в контекста'
    items.append({'n':k,'w':w,'ctx':ctx,'alarm':0.0,'ci':ci,'t':0.0})
    var[str(k+1)]=vs
    _,pcm,al,_,_=calls[ci]
    a=max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])]+[0])
    m=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); b=pos+m.end() if m else len(text); b=len(text[:b].rstrip())
    mp3(pcm[int(max(0,al['start'][a]-0.1)*RT)*2:int((al['end'][b-1]+0.3)*RT)*2],f'review/{name}/{k:02d}.mp3')
# ръчни кръпки без генериране (изрязан звук и пр.): review/<папка>/ruchni.json —
# [["<откъс>", [["А","<ключ в кеша>","<какво е сменено>"], ...]], ...] (26.12.2026)
RU=json.load(open(f'review/{name}/ruchni.json')) if os.path.exists(f'review/{name}/ruchni.json') else []
ruchni=[]
for otk,vs in RU:
    k=len(items); hit=[(i,c[0]) for i,c in enumerate(calls) if otk in c[0]]; assert len(hit)==1
    ci,text=hit[0]; pos=text.index(otk); w=otk.split()[0]
    items.append({'n':k,'w':w,'ctx':text[max(0,pos-60):pos+len(otk)+40],'alarm':0.0,'ci':ci,'t':0.0})
    _,pcm,al,_,_=calls[ci]
    a=max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])]+[0])
    m=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); b=pos+m.end() if m else len(text); b=len(text[:b].rstrip())
    mp3(pcm[int(max(0,al['start'][a]-0.1)*RT)*2:int((al['end'][b-1]+0.3)*RT)*2],f'review/{name}/{k:02d}.mp3')
    for lab,key,nw in vs:
        ruchni.append({'n':k+1,'duma':w,'lab':lab,'nw':nw,'seg':text[a:b],'kind':'text','sp':'narrator_slovo','ci':ci,'st':a,'en':b,'h':key,'ruchno':(a,b)})
json.dump(items,open(f'review/{name}/items.json','w'),ensure_ascii=False)
out=f'review/{name}/probi.json'
# пробите се плащат — без ELEVEN_SAMO_KESH (той е само за сглобяването тук)
subprocess.run(['python3','probi.py',book,ch,name,out,json.dumps(var,ensure_ascii=False)],check=True,
               env={k:v for k,v in os.environ.items() if k!='ELEVEN_SAMO_KESH'})
P=json.load(open(out))+ruchni; json.dump(P,open(out,'w'),ensure_ascii=False,indent=1); pg=f'{name}_stranica'
subprocess.run(['python3','udarenie_probi_stranica.py',out,name,pg,title,pg],check=True,capture_output=True)
def zvuk(p):
    b=(E.CACHE/f"{p['h']}.pcm").read_bytes()
    if 'ruchno' not in p: return b
    al=json.loads((E.CACHE/f"{p['h']}.json").read_text()); a,e=p['ruchno']   # само изречението от парчето
    return b[int(max(0,al['start'][a]-0.1)*RT)*2:int((al['end'][e-1]+0.3)*RT)*2]
for p in P: mp3(zvuk(p),f"review/{pg}/{p['n']:02d}_"+{'А':'A','Б':'B','В':'V','Г':'G'}[p['lab']]+'.mp3')
for k in range(len(items)): subprocess.run(['cp',f'review/{name}/{k:02d}.mp3',f'review/{pg}/{k+1:02d}_sega.mp3'],check=True)
print('СТРАНИЦА', pg, len(os.listdir(f'review/{pg}')))
