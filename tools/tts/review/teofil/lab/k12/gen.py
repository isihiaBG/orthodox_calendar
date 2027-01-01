# Кръг 12 (автора, 01.01.2027, след кръг 11 — 21 думи без „Става“): предложенията му
# дословно и МОНТАЖ (автора: „да каже отделни срички … и да ги монтираме“).
# Гласът — през Speech SDK (дава границите на думите): пробата е фразата от кръг 11; при
# монтаж думата в нея се заменя с парче, сглобено от отделно казани срички (IPA) или от
# части на два варианта. Безплатно (Azure). Пускане: ~/claude-tmp/venv_speech/bin/python gen.py
import sys,re,json,html,hashlib,subprocess,array,math
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import pilot as P
import azure.cognitiveservices.speech as SP
D='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k12'
L='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab'
sys.path.insert(0,f'{L}/k11')
RATE=24000
GL='аъоуеиюяѝ'
V11=json.load(open(f'{L}/k11/varianti.json'))
O11={}
for l in open(f'{L}/k11/otzivi/otzivi_20270101_final.jsonl'):
    d=json.loads(l); m=re.match(r'k11_w(\d+)_(\d+)$',d['id'])
    if m: O11[(int(m[1]),int(m[2]))]=d.get('data',{}).get('o')

# — IPA (като в кръг 11) —
IPA_U={'а':'ɐ','ъ':'ɐ','о':'o','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_S={'а':'a','ъ':'ɤ','о':'ɔ','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_C={'б':'b','в':'v','г':'g','д':'d','ж':'ʒ','з':'z','й':'j','к':'k','л':'l','м':'m','н':'n','п':'p','р':'r',
       'с':'s','т':'t','ф':'f','х':'x','ц':'ts','ч':'tʃ','ш':'ʃ','щ':'ʃt'}
def ipa_chast(lo,v,od,do,dl=False):
    out=[]
    for i in range(od,do):
        c=lo[i]
        if c in 'юя':
            pre='ʲ' if i>0 and lo[i-1] in IPA_C else 'j'
            out.append(pre+(IPA_S if i==v else IPA_U)['у' if c=='ю' else 'а']+('ː' if dl and i==v else ''))
        elif c=='ь': out.append('ʲ')
        elif c in IPA_S: out.append((IPA_S if i==v else IPA_U)[c]+('ː' if dl and i==v else ''))
        elif c=='д' and lo[i+1:i+2]=='ж': out.append('d')
        elif c in IPA_C: out.append(IPA_C[c])
    return ''.join(out)
def sricki(lo):
    gl=[i for i,c in enumerate(lo) if c in GL]; gr=[0]
    for a,b in zip(gl,gl[1:]):
        gr.append(b-1 if b-1>a and lo[b-1] not in GL else b)
    return gr+[len(lo)]
def udarenie(f):
    v=f.index('\u0301')-1; return f.replace('\u0301',''),v

# — гласът през SDK —
key,region=P.creds()
cfg=SP.SpeechConfig(subscription=key,region=region)
cfg.set_speech_synthesis_output_format(SP.SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm)
cache=__import__('pathlib').Path(D)/'cache'; cache.mkdir(exist_ok=True)
def ssml(inner):
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="bg-BG">'
            f'<voice name="{P.VOICES["Kalina"]}"><prosody rate="-12%">{inner}</prosody></voice></speak>')
def glas(inner):
    """(pcm като array('h'), [(начало s, край s, текст)]) — с кеш по SSML."""
    doc=ssml(inner); h=hashlib.sha1(doc.encode()).hexdigest()[:16]
    fp,fj=cache/f'{h}.pcm',cache/f'{h}.json'
    if not fp.exists():
        for t in range(4):
            syn=SP.SpeechSynthesizer(speech_config=cfg,audio_config=None); wb=[]
            syn.synthesis_word_boundary.connect(lambda e: wb.append((e.audio_offset/1e7,e.audio_offset/1e7+e.duration.total_seconds(),e.text)))
            r=syn.speak_ssml_async(doc).get()
            if r.reason==SP.ResultReason.SynthesizingAudioCompleted: break
            print('  опит',t+1,'неуспешен:',r.cancellation_details.error_details[:120] if r.cancellation_details else r.reason,flush=True)
            __import__('time').sleep(15*(t+1))
        else: raise SystemExit('гласът не отговаря')
        fp.write_bytes(r.audio_data); fj.write_text(json.dumps(wb,ensure_ascii=False))
        __import__('time').sleep(3.2)
    a=array.array('h'); a.frombytes(fp.read_bytes()); return a,json.loads(fj.read_text())

# — рязане и лепене —
def rms(a): return math.sqrt(sum(x*x for x in a)/max(len(a),1)) if len(a) else 0.0
def obrezhi(a,th=250,pre=0.004,post=0.012):
    s=next((i for i,v in enumerate(a) if abs(v)>th),0); e=next((i for i in range(len(a)-1,-1,-1) if abs(a[i])>th),len(a)-1)
    return a[max(s-int(pre*RATE),0):min(e+int(post*RATE),len(a))]
def sili(a,g): return array.array('h',[max(-32767,min(32767,int(x*g))) for x in a])
def slej(chasti,xf=0.008):
    """Слепва парчетата с кратко преливане (xf s)."""
    n=int(xf*RATE); out=array.array('h',chasti[0])
    for c in chasti[1:]:
        k=min(n,len(out),len(c))
        for i in range(k):
            t=i/k; out[len(out)-k+i]=int(out[len(out)-k+i]*(1-t)+c[i]*t)
        out.extend(c[k:])
    return out
def duma_v(a,wb,tekst):
    """Парчето на думата във фразата (по границите от SDK)."""
    for s,e,t in wb:
        if t.lower()==tekst.lower(): return int(s*RATE),int(e*RATE)
    raise KeyError((tekst,[t for *_,t in wb]))
def zameni(a,wb,tekst,parche):
    s,e=duma_v(a,wb,tekst)
    g=(rms(a[s:e])/max(rms(parche),1)) if rms(parche) else 1
    return slej([a[:s],sili(parche,g),a[e:]],0.006)
def minimum(a,od,do):
    """Най-тихото място (10 ms прозорци) между od и do (в проби)."""
    w=int(0.01*RATE); best=None
    for i in range(od,max(od+1,do-w),w//2):
        r=rms(a[i:i+w])
        if best is None or r<best[0]: best=(r,i+w//2)
    return best[1]

def tempo(x,f):
    """Свиване f пъти без промяна на височината (ffmpeg atempo)."""
    if abs(f-1)<0.02: return x
    fl=[]; 
    while f>2.0: fl.append('atempo=2.0'); f/=2.0
    fl.append(f'atempo={f:.4f}')
    r=subprocess.run(['ffmpeg','-v','error','-f','s16le','-ar','24000','-ac','1','-i','-','-af',','.join(fl),'-f','s16le','-'],
                     input=x.tobytes(),capture_output=True,check=True)
    y=array.array('h'); y.frombytes(r.stdout); return y
def montazh_sricki(plain,v,silno=1.0,cel=None):
    """Всяка сричка — отделно казана (IPA, ударената дълга), после слепени. cel — дължината (s),
    към която се свиват: отделно казаните срички се проточват (в кръг 12 — двойно по-дълги от
    думата в изречението); свиват се неударените, ударената — най-много до 45 % от думата."""
    lo=plain.lower(); gr=sricki(lo); ch=[]
    for a,b in zip(gr,gr[1:]):
        ud=a<=v<b
        ph=('ˈ' if ud else '')+ipa_chast(lo,v,a,b,dl=ud)
        x,_=glas(f'<phoneme alphabet="ipa" ph="{html.escape(ph)}">{html.escape(plain[a:b])}</phoneme>')
        x=obrezhi(x)
        if ud and silno!=1.0: x=sili(x,silno)
        ch.append((ud,x))
    if cel:
        T=cel*RATE; S=sum(len(x) for u,x in ch if u); U=sum(len(x) for u,x in ch if not u)
        fs=max(1.0,S/(0.45*T)) if U else S/T
        ost=T-S/fs
        fu=max(1.0,U/ost) if U and ost>0 else 1.0
        ch=[(u,tempo(x,fs if u else fu)) for u,x in ch]
    return slej([x for _,x in ch])

# 2) Думите (номерата на k11 → k12 свои, стабилни).
A12={0:['у-ко́о'],1:['престуя́а'],3:['§bɛˈsɔɔvs.ki'],7:[',по лошия'],9:['укайънийът','у-кайънийът'],
     14:['иудеейскйът','иудейскйът'],17:['§uˈkaajɐnɐtɐ'],18:['у-милусти-вя́а','умилусти-вя́аа'],
     24:['у-кайънния','укайънния'],25:['милусъъртствъйки'],27:['§Е|ˈvaangɛliɛ','§Е|ˈvaːngɛliɛ']}
BEZ_SRICKI={15,21,33,35,7}
W=[]
for wi,w in enumerate(V11):
    r=[O11.get((wi,vi)) for vi in range(len(w['v']))]
    if 'da' in r and wi!=21: continue
    plain,v=udarenie(w['duma'])
    vv=[('твоето предложение',x) for x in A12.get(wi,[])]
    if wi==33: vv=[tuple(x) for x in w['v']]            # „дума“ — неоценена в кръг 11
    if wi==35: vv=[('IPA','§ˈɔ'),('IPA, дълго','§ˈɔː')]
    if wi==15: vv=[('монтаж: „Гур“ от „гур-ко́о“ + „ко“ от „Горко“','⧉sliv:гур-ко́о|Горко'),
                  ('монтаж: „Гур“ от „гур-ко́о“ + „ко“ от „Горкоо“','⧉sliv:гур-ко́о|Горкоо')]
    if wi==21: vv=[('„нузеете“, скъсено „ее“ (малко)','⧉skrati:нузеете|0.3'),('„нузеете“, скъсено „ее“ (повече)','⧉skrati:нузеете|0.5')]
    if wi not in BEZ_SRICKI:
        lo=plain.lower(); gr=sricki(lo)
        pok='·'.join(plain[a:b]+('\u0301' if a<=v<b else '') for a,b in zip(gr,gr[1:]))
        pok=re.sub('(['+GL+'])(\\w*)\u0301',lambda m:m[1]+'\u0301'+m[2],pok,flags=re.I)
        vv+=[('монтаж по срички',f'⧉sricki:1.0|{pok}'),('монтаж по срички, по-силна ударена',f'⧉sricki:1.4|{pok}')]
    W.append({'duma':w['duma'],'ramka':w['ramka'],'izr':w['izr'],'ot11':wi,'bel':'','v':vv})
json.dump(W,open(f'{D}/varianti.json','w'),ensure_ascii=False,indent=1)
print('думи',len(W),'проби',sum(len(w['v']) for w in W),flush=True)
if '--samo-ramki' in sys.argv: sys.exit()

# 3) Звукът.
def vatre(x,plain):
    if x.startswith('§') and '|' in x:
        pre,ph=x[1:].split('|'); return html.escape(pre)+f'<phoneme alphabet="ipa" ph="{html.escape(ph)}">{html.escape(plain[len(pre):])}</phoneme>'
    if x.startswith('§'): return f'<phoneme alphabet="ipa" ph="{html.escape(x[1:])}">{html.escape(plain)}</phoneme>'
    return html.escape(x,quote=False)
def fraza(w,x,plain): return html.escape(w['ramka'],quote=False).replace('{X}',vatre(x,plain))
def mp3(a,fn):
    subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','24000','-ac','1','-i','-','-b:a','64k',f'{D}/{fn}'],input=a.tobytes(),check=True)
out=[];n=0
for wi,w in enumerate(W):
    plain,v=udarenie(w['duma'])
    for vi,(label,x) in enumerate(w['v']):
        fn=f'w{wi}_{vi}.mp3'
        try:
            if x.startswith('⧉'):
                kind,arg=x[1:].split(':',1)
                base,wb=glas(fraza(w,plain,plain))
                if kind=='sricki':
                    g,_=arg.split('|'); s0,e0=duma_v(base,wb,plain)
                    parche=montazh_sricki(plain,v,float(g),cel=1.15*(e0-s0)/RATE)
                elif kind=='sliv':
                    A_,B_=arg.split('|')
                    a1,wb1=glas(fraza(w,A_,plain)); a2,wb2=glas(fraza(w,B_,plain))
                    s1,e1=duma_v(a1,wb1,wb1[[t for *_,t in wb1].index(next(t for *_,t in wb1 if t.lower().startswith('гур')))][2])
                    # „Гур“: ако SDK е разделил „гур-ко́о“ — първата дума; иначе до най-тихото място
                    if e1-s1>0.45*RATE: e1=minimum(a1,s1+int(0.12*RATE),s1+int(0.3*RATE))
                    s2,e2=duma_v(a2,wb2,B_); k=minimum(a2,s2+int(0.12*RATE),s2+int(0.3*RATE))
                    parche=slej([obrezhi(a1[s1:e1]),a2[k:e2]])
                elif kind=='skrati':
                    t_,dol=arg.split('|'); a1,wb1=glas(fraza(w,t_,plain)); s1,e1=duma_v(a1,wb1,t_)
                    dd=a1[s1:e1]; fr=int(0.01*RATE)
                    # най-дългият звучен отрязък (ее) — махни средата му
                    en=[rms(dd[i:i+fr]) for i in range(0,len(dd)-fr,fr)]; th=max(en)*0.45
                    best=(0,0,0); st=None
                    for i,e in enumerate(en+[0]):
                        if e>th and st is None: st=i
                        if e<=th and st is not None:
                            if i-st>best[0]: best=(i-st,st,i)
                            st=None
                    L_,a_,b_=best; cut=int(L_*float(dol)); m=(a_+b_)//2
                    parche=slej([dd[:(m-cut//2)*fr],dd[(m+cut-cut//2)*fr:]],0.012)
                a=zameni(base,wb,plain,parche)
            else:
                a,_=glas(fraza(w,x,plain))
            mp3(a,fn); ok=True
        except Exception as e:
            print('  ГРЕШКА',wi,vi,x,repr(e)[:200],flush=True); ok=False
        out.append({'w':wi,'v':vi,'label':label,'x':x,'f':fn if ok else None}); n+=1
        print(n,wi,vi,w['duma'],x,'ok' if ok else 'ОТКАЗ',flush=True)
json.dump(out,open(f'{D}/rez.json','w'),ensure_ascii=False,indent=1)
print('край')
