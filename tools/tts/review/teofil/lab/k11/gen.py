# Кръг 11 (автора, 01.01.2027, след кръг 10: IPA стана 27/47, латиницата 0/51 — отпада).
# Оттук: кръг 10: думите без нито едно „Става“,
# предложенията му от коментарите (дословно), „яа“ за ударено „я“, латиница с ударение
# и IPA (<phoneme>). Рамките — от НОВИЯ том (поправките в изр. 147/186/242/245), и без
# препратките към Писанието (azure_life.BEZ_PREPRATKI). Пробата е кратка фраза около думата,
# не цялото изречение (автора). Безплатно (Azure).
# Номерата на думите в k10 са свои (k10_w<№>) — не се пренареждат след показване.
# Пускане: python3 gen.py [--samo-ramki]
import sys,re,json,time,html,subprocess,hashlib
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import azure_life as A
P=A.P
D='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k11'
K10='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k10'
K9='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k9'
DUMA=re.compile(r'[А-Яа-яЁёЍѝ\u0300\u0301]+(?:-[А-Яа-яЁёЍѝ\u0300\u0301]+)*')
GL='аъоуеиюяѝ'
V9=json.load(open(f'{K9}/varianti.json'))
O9={}
for l in open(f'{K9}/otzivi/otzivi_20270101_final.jsonl'):
    d=json.loads(l); m=re.match(r'k9_w(\d+)_(\d+)$',d['id'])
    if m: O9[(int(m[1]),int(m[2]))]=d.get('data',{}).get('o')
def pobeditel(wi):
    for vi,v in enumerate(V9[wi]['v']):
        if O9.get((wi,vi))=='da': return v[1]
    raise SystemExit(f'w{wi}: няма „Става“')

# 1) Изреченията — номерацията като в кръг 9 (с препратките), текстът за гласа — без тях.
lex=P.load_lexicon()
gl=A.Path(A.__file__).resolve().parent/'stress_zhitia06_index_split_536.txt'
keep=P.LEXICON;P.LEXICON=gl
try: own=P.load_lexicon()
finally: P.LEXICON=keep
lex=dict(sorted({**lex,**own}.items(),key=lambda kv:-kv[0].count(' ')))
sents=[]
for kind,txt in A.blocks(A.BOOKS['zhitia06'],'OEBPS/Text/index_split_536.xhtml'):
    for piece in A.split_sentences(txt):
        spoken=A.NOTE.sub('',piece).strip(); spoken=re.sub(r'^Превод:\s*','',spoken)
        if not re.search(r'[А-Яа-я]',P.apply_lexicon(P.expand_abbr(spoken),lex)): continue
        sents.append(spoken)

def glas(t):
    t=P.apply_lexicon(P.expand_abbr(A.bez_prepratki(t)),lex)
    assert t.count('ЖЖЖЖ')==1,t
    return t
def ramka(i,j=None,duma=None,zam=()):
    """Рамка с {X} на мястото на j-тата дума (или на първата „duma“); zam — замени за гласа
    в останалото изречение (напр. „та като“ → „тъ като“, по думите на автора)."""
    sp=sents[i]; ms=list(DUMA.finditer(sp))
    if j is None:
        j=next(k for k,m in enumerate(ms) if m.group().lower()==duma.lower())
    m=ms[j]; t=sp[:m.start()]+'ЖЖЖЖ'+sp[m.end():]
    for a,b in zam:
        assert t.count(a)==1,(i,a); t=t.replace(a,b)
    return glas(t).replace('ЖЖЖЖ','{X}'),m.group()

LAT={'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ж':'zh','з':'z','и':'i','й':'y','к':'k','л':'l','м':'m',
     'н':'n','о':'o','п':'p','р':'r','с':'s','т':'t','у':'u','ф':'f','х':'h','ц':'ts','ч':'ch','ш':'sh','щ':'sht',
     'ъ':'a','ь':'y','ю':'yu','я':'ya','ѝ':'i','-':'-',' ':' '}
OSTR={'a':'á','e':'é','i':'í','o':'ó','u':'ú'}
def latinica(w,v):
    out=''
    for i,c in enumerate(w):
        t=LAT[c.lower()]
        if i==v: t=t[:-1]+OSTR[t[-1]]
        out+=t.capitalize() if c.isupper() else t
    return out
IPA_U={'а':'ɐ','ъ':'ɐ','о':'o','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_S={'а':'a','ъ':'ɤ','о':'ɔ','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_C={'б':'b','в':'v','г':'g','д':'d','ж':'ʒ','з':'z','й':'j','к':'k','л':'l','м':'m','н':'n','п':'p','р':'r',
       'с':'s','т':'t','ф':'f','х':'x','ц':'ts','ч':'tʃ','ш':'ʃ','щ':'ʃt'}
def ipa(w,v):
    lo=w.lower(); out=[]
    k=v
    if k>0 and lo[k-1] not in GL and lo[k-1].isalpha(): k-=1
    if not any(c in GL for c in lo[:k]): k=0   # първа сричка — знакът в началото
    for i,c in enumerate(lo):
        if i==k: out.append('ˈ')
        if c in 'юя':
            pre='ʲ' if i>0 and lo[i-1] in IPA_C else 'j'
            out.append(pre+(IPA_S if i==v else IPA_U)['у' if c=='ю' else 'а'])
        elif c=='ь': out.append('ʲ')
        elif c in IPA_S: out.append((IPA_S if i==v else IPA_U)[c])
        elif c=='д' and lo[i+1:i+2]=='ж': out.append('d')
        elif c in IPA_C: out.append(IPA_C[c])
        elif c in ' -': out.append(' ' if c==' ' else '')
    return ''.join(out)
def tire(w,v):
    lo=w.lower(); k=v
    if k>0 and lo[k-1] not in GL and lo[k-1].isalpha(): k-=1
    if k==0 or not any(c in GL for c in lo[:k]) or w[k-1]=='-': return None
    return w[:k]+'-'+w[k:]
def avto(w,v):
    """Триковете от кръг 9 — за думи, които там не са пробвани."""
    out=[]; t=tire(w,v)
    if t: out.append(('тире пред ударената сричка',t))
    out.append(('удвоена ударена гласна',w[:v+1]+w[v].lower()+w[v+1:]))
    return out
def ya(w,v):
    """Ударено „я“: „яа“ (автора) — и с тире пред сричката."""
    if w[v].lower()!='я': return []
    x=w[:v+1]+'а'+w[v+1:]; out=[('„яа“',x)]
    t=tire(x,v)
    if t: out.append(('тире + „яа“',t))
    return out
def udarenie(f):
    v=f.index('\u0301')-1; return f.replace('\u0301',''),v

# 2) Кръг 11: думите от кръг 10 без „Става“ (и неоценените) — със същата рамка/фраза.
V10=json.load(open(f'{K10}/varianti.json'))
O10={}
for l in open(f'{K10}/otzivi/otzivi_20270101_final.jsonl'):
    d=json.loads(l); m=re.match(r'k10_w(\d+)_(\d+)$',d['id'])
    if m: O10[(int(m[1]),int(m[2]))]=d.get('data',{}).get('o')
def sricki(w):
    """Границите на сричките (CV: съгласната пред гласната отива към нея)."""
    lo=w.lower(); gl=[i for i,c in enumerate(lo) if c in GL]; gr=[0]
    for a,b in zip(gl,gl[1:]):
        k=b-1 if b-1>a and lo[b-1] not in GL else b
        gr.append(k)
    return gr
def ipa2(w,v,dl=False,red=False,dots=False):
    """IPA като в кръг 10; dl — ударената гласна дълга (ː); red — неударено о → u;
    dots — точки между сричките (автора: „тирета и в IPA“)."""
    lo=w.lower().replace('-',''); gr=sricki(lo); out=[]
    st=max(g for g in gr if g<=v)
    for i,c in enumerate(lo):
        if i==st: out.append('ˈ')
        elif dots and i in gr and i>0: out.append('.')
        if c in 'юя':
            pre='ʲ' if i>0 and lo[i-1] in IPA_C else 'j'
            out.append(pre+(IPA_S if i==v else IPA_U)['у' if c=='ю' else 'а'])
        elif c=='ь': out.append('ʲ')
        elif c in IPA_S:
            t=(IPA_S if i==v else IPA_U)[c]
            if red and i!=v and c=='о': t='u'
            out.append(t+('ː' if dl and i==v else ''))
        elif c=='д' and lo[i+1:i+2]=='ж': out.append('d')
        elif c in IPA_C: out.append(IPA_C[c])
    return ''.join(out)
# Предложенията на автора от коментарите в кръг 10 — дословно (IPA — със §).
A11={1:['у-ко́'],5:['престуяаа','престоя́а'],18:['бо́гооотстъпничество','бо́го-отстъпничество','бо́го-оотстъпничество'],
     20:['юде́ейският'],21:['Горко́о','Гурко́','гур-ко́','гур-ко́о'],25:['Заблуди́их'],26:['укаайънъта'],
     28:['умилустивя́а','у-милустивя́','умилусти-вя́а'],29:['ока́аяния','укаайъния'],31:['при-бе́жището'],
     35:['нузеете','ну-зеете'],36:['а-посту-лът'],39:['§oˈkaajɐnnijɐt'],42:['§oˈkaajɐnnijɐ','у-кааянния'],
     43:['§miluˈsɤrdstvɐjki'],48:['§dɐlbiˈnaatɐ'],50:['§ɛˈvaangɛliɛ'],53:['обле-че-те','об-ле-чете'],
     73:['причисльъ']}
W=[]
for wi,w in enumerate(V10):
    r=[O10.get((wi,vi)) for vi in range(len(w['v']))]
    if 'da' in r and wi not in (73,): continue
    plain,v=udarenie(w['duma'])
    m=re.search(r'\{X\}',w['ramka'])
    vv=[]; bel=''
    if all(x is None for x in r):
        vv=[tuple(x) for x in w['v']]; bel='не беше оценена в кръг 10'
    vv+=[('твоето предложение',x) for x in A11.get(wi,[])]
    if wi==73: bel='IPA стана; тук — „причисльъ“, както искаш'
    if wi==73: vv.append(('IPA, неударено „ъ“ накрая','§'+ipa2(plain,v).replace('ˈlʲa','ˈlʲɐ')))
    elif any(x.startswith('§') for _,x in w['v']):   # там, където в кръг 10 е имало IPA
        vv.append(('IPA, дълга ударена гласна','§'+ipa2(plain,v,dl=True)))
        x=ipa2(plain,v,red=True)
        if 'o' in ipa2(plain,v).replace(ipa2(plain,v)[:0],''): vv.append(('IPA, неударено о → у','§'+x))
        vv.append(('IPA по срички','§'+ipa2(plain,v,dots=True)))
    # без латиница (0/51 в кръг 10) и без отхвърленото вече в кръг 10
    ne={w['v'][vi][1] for vi in range(len(w['v'])) if O10.get((wi,vi))=='ne'}
    seen=set(ne); vv=[x for x in vv if x[0]!='латиница с ударение' and not (x[1] in seen or seen.add(x[1]))]
    W.append({'duma':w['duma'],'ramka':w['ramka'],'cyalo':w.get('cyalo',''),'izr':w['izr'],'ot10':wi,'ot9':w['ot9'],'bel':bel,'v':vv})
json.dump(W,open(f'{D}/varianti.json','w'),ensure_ascii=False,indent=1)
print('думи',len(W),'проби',sum(len(w['v']) for w in W),flush=True)
if '--samo-ramki' in sys.argv: sys.exit()

# 3) Звукът (кешът — по SSML; повторното пускане доплаща само липсващите).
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
        print('HTTP',r.status_code,r.text[:200],flush=True); return None
cache=A.Path(D)/'cache'; cache.mkdir(exist_ok=True)
out=[];n=0
for wi,w in enumerate(W):
    plain,v=udarenie(w['duma'])
    for vi,(label,x) in enumerate(w['v']):
        if x.startswith('§'):
            # IPA: думата, както е в изречението, с произношение от ph
            body=f'<phoneme alphabet="ipa" ph="{html.escape(x[1:])}">{html.escape(plain)}</phoneme>'
        else:
            body=html.escape(x,quote=False)
        inner=html.escape(w['ramka'],quote=False).replace('{X}',body)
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
