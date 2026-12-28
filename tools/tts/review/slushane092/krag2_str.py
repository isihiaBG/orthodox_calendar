# Страницата за втория кръг на кръпките на 092 (безплатно: само сглобява mp3 от кеша)
import json,sys,subprocess,html
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent; O=D/'krag2'; C=E.CACHE; R=E.RATE
rez=json.load(open(D/'krag2_rez.json'))
# ci → (заглавие, бележка, начало, край(изкл.))
M={'24':('Изречение','„го́рко“ със запетая пред него: А — с остро ударение, Б — с тежко (го̀рко); залепено в новия запис','Вси́чки, кои́то',None),
 '28':('Изречение','само думата, залепена в новия запис: А — „утго́ре“, Б — „ут-го́ре“, В — „отго̀ре“','като́ че жела́ейки','побъ́рзаха'),
 '31':('Изречение','запетая пред „о́тче“: А — о̀тче, Б — о́тче; останалото е старото','– Жела́ем','Ня́ма да ни'),
 '61':('Изречение','по-бавно: А — 0,85, Б — 0,8 (досега 0,92)','–',None),
 '63':('Изречение','„сто̀риш“ с тежко ударение; първото изречение е старото','По̀сле',None),
 '77':('Изречение','новото + краят „заради́ мона́шески живо́т.“ от стария запис','Вси́чки дру́ги','Ще до́йде'),
 '97':('Изречение','„ръбѝте“, залепено в новото; „вси́чки на́ши наде́жди…“ — от стария','Ни́е се','Какво́ да'),
 '101':('Изречение','„домъ́“','Като́ вля́зъл',None),
 '111':('Изречение','новото + краят „и вси́чки се уда́вили.“ от стария','– Две́те',None),
 '144':('Изречение','началото от новото, останалото от стария; „дали́“ — одобреното','– Кога́то','Са̀мо аз'),
 '145':('Изречение','старият запис + „по Бо́жий про́мисъл“ от новото','Кога́то вървя́ха',None),
 '154':('Изречение','„ако́ не благоволѝ да сто́ри това́, днес“ (само за гласа; текстът в книгата не се мени); първата част е старата','Но гуспо́т',None),
 '184':('Изречение','по-бавно (0,85): А — както е, Б — с тире за пауза след „свети́“','–',None),
 '186':('Старецът — гласът на о. Калиник (0.85)','„до̀блестно“ с тежко ударение','–',None),
 '201':('Изречение','новото + краят „и да се наслажда́ва на виде́нието на Лице́то Бо́жие.“ от стария','Преподо́бни',None),
 '202':('Последното изречение','„послу́жиха“; записано като заключение — по-бавно (0,86), както е заключението на главите','Тъй',None)}
LAB={'A':'А','B':'Б','C':'В','':''}
def mp3(pcm,f): subprocess.run(['ffmpeg','-y','-loglevel','error','-f','s16le','-ar',str(R),'-ac','1','-i','-','-b:a','64k',str(f)],input=pcm,check=True)
red=sorted(rez,key=int); sec=[]; files=[]
for n,ci in enumerate(red,1):
    ttl,bel,a0,b0=M[ci]; kl=[]; tx=None
    for v,f in rez[ci].items():
        al=json.loads((C/f'{f}.json').read_text()); pcm=(C/f'{f}.pcm').read_bytes(); t=''.join(al['chars'])
        a=t.find(a0); b=t.find(b0,a) if b0 else len(t); assert a>=0 and b>0,(ci,v)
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
head=head.replace('кръпките — прослушване','кръпките, втори кръг')
body=("<body data-glava='slushane092_kr2' data-probi='1'><main><h1>Ксенофонт и Мария (092): кръпките, втори кръг</h1>"
 f"<p class='t'>Само местата с коментар от първия кръг ({len(sec)}). Одобрените (63) и тези, при които оставяш досегашното (13), не са тук.</p>"
 "<p class='t'>Нищо не е качено: записът в приложението остава досегашният, докато не одобриш.</p>"+''.join(sec)+'</main>')
open(O/'index.html','w').write(head+body+scr)
json.dump([{'as':f,'path':str(O/f)} for f in files+['index.html']],open(D/'krag2_files.json','w'),indent=0)
print(len(sec),'места,',len(files),'клипа')
