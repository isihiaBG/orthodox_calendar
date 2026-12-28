# Страницата за втория кръг на кръпките на 092 (безплатно: само сглобява mp3 от кеша)
import json,sys,subprocess,html
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent; O=D/'krag7'; O.mkdir(exist_ok=True); C=E.CACHE; R=E.RATE
rez=json.load(open(D/'krag7_rez.json'))
# ci → (заглавие, бележка, начало, край(изкл.))
B='„о̀тче“ залепено: А — от края на 154 (вариант Б, който одобри), Б — от 61 А („Мо́ля те, о̀тче,“); В — досегашното'
M={'154':('Изречение',B,'– Умоля́вам','Душа́та'),'164':('Изречение',B,'– Аз','За изпълне́нието'),
 '174':('Изречение',B,'–',None),'190':('Изречение',B,'–','О, да'),'194':('Изречение',B,'– Аз','пала́ти.')}
LAB={'A':'А','B':'Б','C':'В (досега)','':''}
def mp3(pcm,f): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(R),'-ac','1','-i','-','-b:a','64k',str(f)],input=pcm,check=True)
red=sorted(rez,key=int); sec=[]; files=[]
for n,ci in enumerate(red,1):
    ttl,bel,a0,b0=M[ci]; kl=[]; tx=None
    for v,f in rez[ci].items():
        al=json.loads((C/f'{f}.json').read_text()); pcm=(C/f'{f}.pcm').read_bytes(); t=''.join(al['chars'])
        a=t.find(a0); b=(t.find(b0,a)+(len(b0) if b0.endswith('.') else 0)) if b0 else len(t); assert a>=0 and b>0,(ci,v)
        t0=max(0,al['start'][a]-0.25); t1=al['end'][b-1]+0.4 if b<len(t) else len(pcm)/2/R
        fn=f'{ci}{v}.mp3'; mp3(pcm[int(t0*R)*2:int(t1*R)*2],O/fn); files.append(fn)
        kl.append((v,fn)); tx=tx or t[a:b].strip()
    izb=[[f'v{v}',f'Одобрявам {LAB[v]}'] for v,_ in kl] if len(kl)>1 else [['da','Одобрявам']]
    izb+= [['otkaz','Отхвърлям (остава досегашното)'],['drugo','Друго (в коментара)']]
    s=f"<section data-id='p{ci}' data-izbori='{html.escape(json.dumps(izb,ensure_ascii=False),quote=True)}'><h2>{n}. {html.escape(ttl)}</h2><p class='a'>{html.escape(bel)}</p><p class='t'>{html.escape(tx)}</p>"
    for v,fn in kl: s+=(f"<p class='t'><b>{LAB[v]}</b></p>" if v else '')+f"<audio controls preload='none' src='{fn}'></audio>"
    sec.append(s+'</section>')
st=open(D/'krapki_str/index.html').read()
head=st[:st.index('<body')]; scr=st[st.index('<script>'):]
head=head.replace('кръпките — прослушване','кръпките, „о̀тче“ на компромисните места')
body=("<body data-glava='slushane092_kr7' data-probi='1'><main><h1>Ксенофонт и Мария (092): кръпките, „о̀тче“ на компромисните места</h1>"
 f"<p class='t'>Компромисните места, където оставихме досегашното: само думата „о́тче“ е сменена с добре изговорено „о̀тче“. Без кредити.</p>"
 "<p class='t'>Нищо не е качено: записът в приложението остава досегашният, докато не одобриш.</p>"+''.join(sec)+'</main>')
open(O/'index.html','w').write(head+body+scr)
json.dump([{'as':f,'path':str(O/f)} for f in files+['index.html']],open(D/'krag7_files.json','w'),indent=0)
print(len(sec),'места,',len(files),'клипа')
