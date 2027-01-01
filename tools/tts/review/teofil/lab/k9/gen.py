# Кръг 9: всички ударения от слушането на цялата повест (автора, 01.01.2027; belejki_udar_k1.jsonl).
# За всяка отбелязана дума (дума+ударение) — рамка от нейното изречение (текстът от НОВИЯ том,
# с речника на главата), и 2–4 варианта: предложението на автора (ако има), тире пред ударената
# сричка, удвоена ударена гласна, удвоена + неударените о→у / а→ъ. Безплатно (Azure).
# Пускане: python3 gen.py [--samo-ramki]
import sys,re,json,time,html,subprocess,collections
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import azure_life as A
P=A.P
D='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k9'
SL='/home/mypc/orthodox_calendar/tools/tts/review/teofil/slushane/belejki_udar_k1.jsonl'
DUMA=re.compile(r'[А-Яа-яЁёЍѝ\u0300\u0301]+(?:-[А-Яа-яЁёЍѝ\u0300\u0301]+)*')
GL='аъоуеиюяѝ'
# Предложенията на автора от коментарите под думите (изречение, дума) → написване за гласа.
AVTOR={(30,3):'врагъ',(81,2):'не дълго',(194,23):'не малка',(213,57):'наай-накраая',(220,3):'любещи'}
SAMO_AVTOR={(81,2),(194,23)}          # „само за четенето“ — без автоматични варианти
PROPUSNI={(46,20)}                     # „пък“ → „пак“: поправка на превода, не ударение
# Поправката на превода в изр. 180 смени думата: отчаяващите → отчайващите (ударението пак на „а“).
ZAMENI={(180,14):'отчайващите'}

# 1) Изреченията от НОВИЯ том — като в azure_life.main (показано / за гласа).
lex=P.load_lexicon()
gl=A.Path(A.__file__).resolve().parent/'stress_zhitia06_index_split_536.txt'
keep=P.LEXICON;P.LEXICON=gl
try: own=P.load_lexicon()
finally: P.LEXICON=keep
lex=dict(sorted({**lex,**own}.items(),key=lambda kv:-kv[0].count(' ')))
sents=[]
for kind,txt in A.blocks(A.BOOKS['zhitia06'],'OEBPS/Text/index_split_536.xhtml'):
    for piece in A.split_sentences(txt):
        shown=A.NOTE.sub(r'\1',piece).strip(); spoken=A.NOTE.sub('',piece).strip()
        spoken=re.sub(r'^Превод:\s*','',spoken)
        if not re.search(r'[А-Яа-я]',P.apply_lexicon(P.expand_abbr(spoken),lex)): continue
        sents.append((shown,spoken))
old=json.load(open('/home/mypc/orthodox_calendar/tools/tts/out/zhitia06/index_split_536.json'))['sents']
assert len(sents)==len(old),(len(sents),len(old))

def ramka(i,j):
    sp=sents[i][1]; ms=list(DUMA.finditer(sp)); m=ms[j]
    t=sp[:m.start()]+'ЖЖЖЖ'+sp[m.end():]
    t=P.apply_lexicon(P.expand_abbr(t),lex)
    assert t.count('ЖЖЖЖ')==1,(i,j,t)
    return t.replace('ЖЖЖЖ','{X}'),m.group()

def varianti(w,v):
    lo=w.lower(); out=[]
    k=v
    if k>0 and lo[k-1] not in GL and lo[k-1].isalpha(): k-=1
    # тирето — само ако преди ударената сричка има гласна (иначе „п-раведно“)
    ima=any(c in GL for c in lo[:k])
    tire=None if k==0 or not ima or w[k-1]=='-' else w[:k]+'-'+w[k:]
    if tire: out.append(('тире пред ударената сричка',tire))
    dv=w[:v+1]+lo[v]+w[v+1:]
    out.append(('удвоена ударена гласна',dv))
    red=''.join(('у' if c=='о' else 'ъ' if c=='а' else 'У' if c=='О' else c) if i!=v else c for i,c in enumerate(w))
    red=red[:v+1]+lo[v]+red[v+1:]
    if red!=dv: out.append(('удвоена + неударените о→у, а→ъ',red))
    elif tire: out.append(('тире + удвоена',tire[:v+2]+lo[v]+tire[v+2:] if k<v+1 else tire))
    return out

# 2) Бележките → думи (дума+ударение, по реда в повестта); рамка от първото срещане.
U=[json.loads(l)['data'] for l in open(SL) if l.strip()]
U.sort(key=lambda u:(u['s'],u['j']))
grupi=collections.OrderedDict()
for u in U:
    key=(u['s'],u['j'])
    if key in PROPUSNI: continue
    w=ZAMENI.get(key,u['w']); f=w[:u['v']+1]+'\u0301'+w[u['v']+1:]
    g=grupi.setdefault((w.lower(),u['v']),{'duma':f,'mesta':[],'avtor':None})
    g['mesta'].append(key)
    if key in AVTOR: g['avtor']=(key,AVTOR[key])
W=[]
for (wl,v),g in grupi.items():
    key=g['avtor'][0] if g['avtor'] else g['mesta'][0]
    fr,w=ramka(*key)
    assert w.lower()==wl,(key,w,wl)
    vv=[]
    if g['avtor']: vv.append(('твоето предложение',g['avtor'][1]))
    if key not in SAMO_AVTOR: vv+=varianti(w,v)
    seen=set();vv=[x for x in vv if not (x[1] in seen or seen.add(x[1]))]
    W.append({'duma':g['duma'],'ramka':fr,'izr':key[0],'mesta':g['mesta'],'v':vv})
json.dump(W,open(f'{D}/varianti.json','w'),ensure_ascii=False,indent=1)
print('думи',len(W),'проби',sum(len(w['v']) for w in W),flush=True)
if '--samo-ramki' in sys.argv: sys.exit()

# 3) Звукът (кешът е по текста — повторното пускане доплаща само липсващите).
import requests
key,region=P.creds()
def ssml(inner):
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="bg-BG">'
            f'<voice name="{P.VOICES["Kalina"]}"><prosody rate="-12%">{inner}</prosody></voice></speak>')
def synth(doc):
    for t in range(5):
        r=requests.post(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',headers={'Ocp-Apim-Subscription-Key':key,'Content-Type':'application/ssml+xml','X-Microsoft-OutputFormat':'raw-24khz-16bit-mono-pcm','User-Agent':'orthodox-calendar-tts'},data=doc.encode(),timeout=60)
        if r.status_code==200: return r.content
        if r.status_code==429: time.sleep(15*(t+1)); continue
        print('HTTP',r.status_code,flush=True); return None
cache=A.Path(D)/'cache'; cache.mkdir(exist_ok=True)
import hashlib
out=[];n=0
for wi,w in enumerate(W):
    for vi,(label,x) in enumerate(w['v']):
        inner=w['ramka'].replace('{X}',html.escape(x,quote=False))
        doc=ssml(inner); h=hashlib.sha1(doc.encode()).hexdigest()[:16]; fn=f'w{wi}_{vi}.mp3'; c=cache/f'{h}.pcm'
        if not c.exists():
            pcm=synth(doc); time.sleep(3.2)
            if pcm: c.write_bytes(A.trim(pcm))
        if c.exists():
            subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','24000','-ac','1','-i',str(c),'-b:a','64k',f'{D}/{fn}'],check=True)
        out.append({'w':wi,'v':vi,'label':label,'x':x,'f':fn if c.exists() else None}); n+=1
        print(n,wi,vi,w['duma'],x,'ok' if c.exists() else 'ОТКАЗ',flush=True)
json.dump(out,open(f'{D}/rez.json','w'),ensure_ascii=False,indent=1)
print('край')
