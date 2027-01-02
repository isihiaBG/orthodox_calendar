# Репликите на сатаната (глас №5, glas/satana/*_t09_r009_p1_d2 — настройката, избрана от автора на
# 02.01.2027) — вградени в записа на Калина. Думите на разказвача вътре в репликите са отделни
# парчета на Калина (Azure, темпо −12 %, речникът на главата). Силата на сатаната — по Калина.
# Опашката на отека (~2 с) стихва ПОД следващите думи: следващото парче тръгва 0,6 с след
# последната дума на сатаната. Изход: final/glas.wav (44,1 kHz моно) + final/glas.json
# (времената на изреченията — преизчислени). После: sglobi_final.py.
import sys,json,os,html,time,subprocess,numpy as np
TT='/home/mypc/orthodox_calendar/tools/tts'; sys.path.insert(0,TT)
import azure_life as A
D=os.path.dirname(os.path.abspath(__file__)); G=f'{D}/glas/satana'; SR=44100
T=f'{TT}/out/zhitia06/index_split_536'
j=json.load(open(T+'.json')); S=j['sents']
VID='_t09_r009_p1_d2'; KRAI=json.load(open(f'{G}/krai.json'))
SLED=0.6                                   # след последната дума на сатаната — до следващото парче
def dekod(f,sr=SR):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','s16le','-'],capture_output=True,check=True)
    return np.frombuffer(r.stdout,'<i2').astype(float)/32768
zap=dekod(T+'.mp3')
rms=lambda a:np.sqrt((a**2).mean())
def govor_rms(a):                          # RMS само на звучните 20-ms прозорци
    n=882; w=np.array([rms(a[i:i+n]) for i in range(0,len(a)-n,n)]); return np.sqrt((w[w>w.max()*0.1]**2).mean())
# Калина — разказвачът вътре в репликите (свой кеш)
key,region=A.P.creds()
lex=A.P.load_lexicon(); keep=A.P.LEXICON; A.P.LEXICON=A.Path(f'{TT}/stress_zhitia06_index_split_536.txt')
own=A.P.load_lexicon(); A.P.LEXICON=keep; lex=dict(sorted({**lex,**own}.items(),key=lambda kv:-kv[0].count(' ')))
def kalina(ime,txt,inner=None):
    f=f'{G}/kalina_{ime}.pcm'
    if not os.path.exists(f):
        sp=A.P.apply_lexicon(A.P.expand_abbr(txt),lex)
        open(f,'wb').write(A.trim(A.synth_pcm(key,region,sp,'-12%',inner))); time.sleep(3.2)
    x=np.frombuffer(open(f,'rb').read(),'<i2').astype(float)/32768
    return np.interp(np.arange(int(len(x)*SR/24000))*24000/SR,np.arange(len(x)),x)
ref=govor_rms(zap[int(S[50]['t']*SR):int(S[54]['e']*SR)])      # Калина около сцената
def satana(n):
    y=np.load(f'{G}/{n}{VID}.npy').mean(1); return y*ref/govor_rms(y), KRAI[n+VID]
# Групите: изречения → парчета [(звук, „напредък“ до следващото парче)] и кое изречение къде е.
def nam(i,t):
    assert t in S[i]['s'],(i,S[i]['s']); return i
GR={nam(55,'Защо си довел'):[('s','s1'),('k','n55','– попита влъхвата князът на тъмнината.')],
    nam(57,'Как мога'):[('s','s2')],
    nam(62,'Нека се отрече'):[('s','s3a'),('k','n62','– каза дяволът на влъхвата, –'),('s','s3b')],
    nam(68,'Радвай се'):[('s','s4'),('k','n68','– му рече той.',
        '– му <phoneme alphabet="ipa" ph="ˈrɛtʃɛ">рече</phoneme> той.')]}
KRAJ_GR={55:55,57:58,62:64,68:68}          # групата покрива изреченията до тук
# Пренареждането: всяко изречение (или група) е на нов старт; паузите помежду — както в записа.
out=np.zeros(len(zap)+SR*60); poz=S[0]['t']; nov=[]; i=0
def sloji(a,p):
    global out
    if p+len(a)>len(out): out=np.concatenate([out,np.zeros(p+len(a)-len(out)+SR)])
    out[p:p+len(a)]+=a
while i<len(S):
    if i>0: poz+=S[i]['t']-S[i-1]['e']
    if i in GR:
        k=KRAJ_GR[i]; st=poz; gran=[]
        for ch in GR[i]:
            if ch[0]=='s': a,adv=satana(ch[1]); adv+=SLED
            else: a=kalina(ch[1],ch[2],ch[3] if len(ch)>3 else None); adv=len(a)/SR+0.15
            sloji(a,int(poz*SR)); gran.append((poz,poz+adv-(SLED if ch[0]=='s' else 0.15))); poz+=adv
        # времената на изреченията в групата — по дела на знаците
        ch=[len(S[x]['s']) for x in range(i,k+1)]; tot=sum(ch); t0=st; dl=poz-st
        for x in range(i,k+1):
            t1=t0+dl*ch[x-i]/tot; nov.append({**S[x],'t':round(t0,3),'e':round(t1 if x<k else gran[-1][1],3)}); t0=t1
        i=k+1; continue
    a=zap[int(S[i]['t']*SR):int(S[i]['e']*SR)]; sloji(a,int(poz*SR))
    nov.append({**S[i],'t':round(poz,3),'e':round(poz+len(a)/SR,3)}); poz+=len(a)/SR; i+=1
out=out[:int((poz+0.5)*SR)]; out/=max(1,np.abs(out).max()/0.98)
os.makedirs(f'{D}/final',exist_ok=True)
subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','-',f'{D}/final/glas.wav'],
               input=(out*32767).astype('<i2').tobytes(),check=True)
nj=dict(j); nj['sents']=nov; nj['duration']=round(len(out)/SR,3)
json.dump(nj,open(f'{D}/final/glas.json','w'),ensure_ascii=False)
print(f'готово: {len(out)/SR/60:.2f} мин (беше {j["duration"]/60:.2f}); изречения {len(nov)}')
for x in (54,55,56,57,58,59,62,64,65,68,69): print(x,nov[x]['t'],nov[x]['e'],nov[x]['s'][:50])
