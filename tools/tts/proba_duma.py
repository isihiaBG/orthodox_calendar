# бърза проба за една дума в 634: python3 proba1.py <дума в R> <имe> '<варианти json>' "<заглавие>"
import sys,json,subprocess,os
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts'); os.chdir('/home/mypc/orthodox_calendar/tools/tts')
S='/tmp/claude-1000/s/636397629503/scratchpad'
w,name,var,title=sys.argv[1:5]
R=json.load(open('work/udarenie_w2v_zhitia07_index_split_634.json'))
x=[r for r in R if r['w']==w and (len(sys.argv)<6 or sys.argv[5] in r['ctx'])]; assert len(x)==1,len(x)
os.makedirs(f'review/{name}634',exist_ok=True)
json.dump([dict(x[0],n=0)],open(f'review/{name}634/items.json','w'),ensure_ascii=False)
out=f'{S}/probi_634_{name}.json'
subprocess.run(['python3','probi.py','zhitia07','index_split_634',f'{name}634',out,var],check=True)
os.environ['ELEVEN_SAMO_KESH']='1'
import eleven as E, udarenie_ot_zvuka as U
P=json.load(open(out)); RT=E.RATE
def mp3(pcm,o): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(RT),'-ac','1','-i','-','-b:a','64k',o],input=pcm,check=True)
calls=U.collect('zhitia07','index_split_634')
text,pcm,al,kind,sp=calls[P[0]['ci']]
st=P[0]['st'] if 'st' in P[0] else None
# изречението в сегашния запис: по позицията на думата
pos=text.find(x[0]['ctx'])+x[0]['ctx'].find(w)
import re
a=max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])]+[0])
m=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); b=pos+m.end() if m else len(text)
b=len(text[:b].rstrip())
mp3(pcm[int(max(0,al['start'][a]-0.1)*RT)*2:int((al['end'][b-1]+0.3)*RT)*2],f'review/{name}634/00.mp3')
pg=f'probi634_{name}'
subprocess.run(['python3','udarenie_probi_stranica.py',out,f'{name}634',pg,title,pg],check=True,capture_output=True)
for p in P: mp3((E.CACHE/f"{p['h']}.pcm").read_bytes(),f'review/{pg}/01_'+{'А':'A','Б':'B','В':'V'}[p['lab']]+'.mp3')
subprocess.run(['cp',f'review/{name}634/00.mp3',f'review/{pg}/01_sega.mp3'],check=True)
print('СТРАНИЦА', pg, sorted(os.listdir(f'review/{pg}')))
for p in P: print(p['lab'],p['seg'])
