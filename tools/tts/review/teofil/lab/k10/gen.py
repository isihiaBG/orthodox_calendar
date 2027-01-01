# Кръг 10 (автора, 01.01.2027, след оценките на кръг 9): думите без нито едно „Става“,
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
D='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab/k10'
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

# 2) Думите. 'ot9' — думата от кръг 9 (рамката и ударението оттам); 'a' — предложенията на
# автора, дословно; lat/ipa — латиница и IPA; 'ya' — „яа“; 'avto' — триковете от кръг 9.
SP=[
 # — от кръг 9 без нито едно „Става“ —
 dict(ot9=2), dict(ot9=4,a=['уко']), dict(ot9=14,ramka_zam=[(' го ЖЖЖЖ',' го, ЖЖЖЖ')],a=['моолиха','молиха'],bez=True,
      bel='запетая пред думата — да не казва „е“ отпред'),
 dict(ot9=17), dict(ot9=21,a=['видяа']), dict(ot9=23,a=['престуяа']), dict(ot9=28), dict(ot9=33),
 dict(ot9=34,a=['врагъ','врагъъ']), dict(ot9=38,a=['иудееин','и-удеин','и-удееин']), dict(ot9=41,a=['по-гибел','поо-гибел']),
 dict(ot9=45), dict(ot9=46), dict(ot9=50), dict(ot9=51,a=['надбяагвъния']), dict(ot9=61,a=['прустряа']), dict(ot9=64),
 dict(ot9=69,a=['нее дълго']), dict(ot9=70,a=['боогоутстъпничество','боогу-отстъпничество']),
 dict(ot9=76,a=['удрьъйки','уудрьъйки']), dict(ot9=77), dict(ot9=79,a=['гур-ко'],bel='„ми“ е в изречението — твоето „гур-ко ми“'),
 dict(ot9=80,a=['укаьъни','укааьъни']), dict(ot9=82,a=['ут-рекух','ут-рекох']), dict(ot9=84,a=['дуверяа']),
 dict(ot9=85,a=['зъ-блудих','зъ-блудиих']), dict(ot9=88,a=['у-каьънъта','укаьънаъта','укааьънъта']),
 dict(ot9=90,a=['у-каьъна','у-кааьъна']), dict(ot9=94,a=['умилостивяа']), dict(ot9=95,a=['укааьъния']),
 dict(ot9=104), dict(ot9=105,a=['при-беежището','при-бежището']), dict(ot9=120), dict(ot9=121,a=['Хрис-тов']),
 dict(ot9=122,a=['ми-тарите']), dict(ot9=124,a=['нузете','ну-зете']), dict(ot9=125,a=['а-постулът','ъ-постулът','а-постула']),
 dict(ot9=126,a=['ут-робите']), dict(ot9=130), dict(ot9=132,a=['укаьъниьът','у-каьъният']),
 dict(ot9=133,a=['под-крепих','подкре-пих']), dict(ot9=138,a=['животворяащото']), dict(ot9=140,tire_sam=True),
 dict(ot9=144,a=['милусъъртствъйки']), dict(ot9=145), dict(ot9=146,avto=True), dict(ot9=149,a=['Пре-светата','Пре-светатъ']),
 dict(ot9=151,a=['пу-срамен','пу-сраамен']), dict(ot9=153,a=['дъл-бината','дълби-ната']), dict(ot9=154),
 dict(ot9=158,a=['Е-вангелие','е-вангелие']), dict(ot9=171,a=['пувторим','пув-торим']), dict(ot9=172),
 dict(ot9=174,a=['убле-чете']), dict(ot9=179,a=['правед-на']),
 dict(ot9=182,stari=True), dict(ot9=183,stari=True,kakto=True,bel='вече със запетая: „разказа, та поради това“'),
 # — от кръг 9 със „Става“, но с предложение —
 dict(ot9=15,a=['прутив'],samo_a=True), dict(ot9=18,pob=True,ramka_zam=[(' та като',' тъ като')],samo_a=True,
      bel='„та“ → „тъ“ (само за гласа)'),
 dict(ot9=20,a=['пувика'],samo_a=True), dict(ot9=27,a=['дума'],samo_a=True), dict(ot9=43,lat_sam=True),
 dict(ot9=142,pob=True,ramka_zam=[('та и аз','тъ и аз')],samo_a=True,bel='„та и аз“ → „тъ и аз“ (само за гласа)'),
 dict(ot9=170,a=['Муисееей'],samo_a=True),
 # — нови думи от коментарите —
 dict(izr=178,f='Юсти́на',a=['Юстиина'],avto=True), dict(izr=181,f='умоля́',a=['умольъ'],avto=True),
 dict(izr=185,f='роде́н',avto=True), dict(izr=185,f='Отца́',avto=True),
 dict(izr=186,f='па́стир',avto=True), dict(izr=186,f='до́брий',avto=True),
 dict(izr=194,f='О́',a=['Оо'],samo_a=True,bel='възклицанието в началото: „О, колко щастлива…“'),
 dict(izr=209,f='те́лом',a=['телум','теелум'],avto=True), dict(izr=213,f='печа́л',a=['пе-чал'],avto=True),
 dict(izr=245,f='причисля́',a=['причис-ляа'],avto=True),
]
def fraza(fr,tryabva=()):
    """Кратка фраза около {X} (автора: „не цели изречения, а отделни фрази“): до 3 думи
    преди (без да минава през . ! ? ; : –) и до 3 след (спира след дума с препинателен знак).
    tryabva — парчета за гласа, които трябва да влязат (напр. „тъ като“)."""
    t=fr.split(' '); x=next(i for i,w in enumerate(t) if '{X}' in w)
    l=x
    while l>0 and x-l<3 and not re.search(r'[.!?;:]$',t[l-1]) and t[l-1] not in '–—': l-=1
    r=x
    while r<len(t)-1 and r-x<3 and not (r>x and re.search(r'[,.!?;:]$',t[r])) and t[r+1] not in '–—': r+=1
    while r-l<4 and l>0: l-=1          # най-малко 5 думи — през всякакъв знак
    for need in (n.strip() for n in tryabva):
        k=next(i for i in range(len(t)) if ' '.join(t[i:]).startswith(need))
        l=min(l,k); r=max(r,k+len(need.split(' '))-1)
    if len(t)<=6: l,r=0,len(t)-1        # кратко изречение — цялото
    f=' '.join(t[l:r+1]).strip(' ,–—')
    return f[0].upper()+f[1:] if f[0].islower() and l==0 else f
W=[]
for s in SP:
    if 'ot9' in s:
        w9=V9[s['ot9']]; i=w9['izr']; f=w9['duma']
        j=next(j for (ii,j) in w9['mesta'] if ii==i)
        fr,w=ramka(i,j=j)
        if s.get('ramka_zam'):
            sp=sents[i]; m=list(DUMA.finditer(sp))[j]; t=sp[:m.start()]+'ЖЖЖЖ'+sp[m.end():]
            for a,b in s['ramka_zam']:
                assert t.count(a)==1,(i,a,t); t=t.replace(a,b)
            fr,w=glas(t).replace('ЖЖЖЖ','{X}'),m.group()
    else:
        i=s['izr']; f=s['f']; p,v=udarenie(f)
        fr,w=ramka(i,duma=p)
    plain,v=udarenie(f)
    assert w.lower()==plain.lower(),(s,w,plain)
    vv=[]
    if s.get('kakto'): vv.append(('както е написано',w))
    if s.get('stari'): vv+=[tuple(x) for x in w9['v']]
    if s.get('pob'): vv.append(('победителят от кръг 9',pobeditel(s['ot9'])))
    vv+=[('твоето предложение',x) for x in s.get('a',[])]
    if s.get('tire_sam'): vv+=[('тире',x) for x in ['у-каянния','ока-янния','у-кая-нния'] ]
    if not s.get('samo_a') or s.get('lat_sam'):
        if s.get('avto'): vv+=avto(w,v)
        if not any('яа' in x for _,x in vv): vv+=ya(w,v)
        vv.append(('латиница с ударение',latinica(w,v)))
        vv.append(('IPA','§'+ipa(w,v)))
    seen=set();vv=[x for x in vv if not (x[1] in seen or seen.add(x[1]))]
    cyalo=fr; fr=fraza(fr,[b for _,b in s.get('ramka_zam',[]) if 'ЖЖЖЖ' not in b])
    W.append({'duma':f,'ramka':fr,'cyalo':cyalo,'izr':i,'ot9':s.get('ot9'),'bel':s.get('bel',''),'v':vv})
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
