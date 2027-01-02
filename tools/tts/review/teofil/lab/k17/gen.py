# Кръг 17 (автора, 02.01.2027, от финалния запис): изр. 245 — „записа́лият → запи́салият; пе́чал → печа́л“
# (печал беше поправено само в 195 и 213 — отбелязаните места). По-старото описание:
# Кръг 16 (автора, 02.01.2027): „погибелта́ го казва погрешно поги́белта“ (изр. 5, „син на
# погибелта“). IPA ×1–×6 на ударената, с „о“ като o и u. По-старото описание:
# Кръг 15 (автора, 02.01.2027, след кръг 14 — остана само „юдеин“): предложенията му „юд-еейн,
# ю-дееейн“ дословно и IPA ×4–×6 (×3 свърши работа при „юдеина“). По-старото описание:
# Кръг 14 (автора, 02.01.2027, след кръг 13): думите без „Става“, по бележките му — последният
# вариант (×3, „о“→„у“) „е най-близо“ → още повторения на ударената; „апостолът“ — по-отворено „о“;
# „окаянния“ — „с едно н“; „юдеин“ — „ю-деейн, юд-ейн“ (дословно).
# Безплатно (Azure). Пускане: ~/claude-tmp/venv_speech/bin/python gen.py
import sys,re,json,html,hashlib,subprocess,array
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import pilot as P
import azure.cognitiveservices.speech as SP
L='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab'
D=f'{L}/k17'
GL='аъоуеиюяѝ'
V14=json.load(open(f'{L}/k14/varianti.json'))
O14={}
for l in open(f'{L}/k14/otzivi/otzivi_20270102_final.jsonl'):
    d=json.loads(l); m=re.match(r'k14_w(\d+)_(\d+)$',d['id'])
    if m: O14[(int(m[1]),int(m[2]))]=d.get('data',{}).get('o')

# — IPA: ударената гласна n пъти; неударените „о“ — o или u (ou) —
IPA_U={'а':'ɐ','ъ':'ɐ','о':'o','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_S={'а':'a','ъ':'ɤ','о':'ɔ','е':'ɛ','и':'i','у':'u','ѝ':'i'}
IPA_C={'б':'b','в':'v','г':'g','д':'d','ж':'ʒ','з':'z','й':'j','к':'k','л':'l','м':'m','н':'n','п':'p','р':'r',
       'с':'s','т':'t','ф':'f','х':'x','ц':'ts','ч':'tʃ','ш':'ʃ','щ':'ʃt'}
def sricki(lo):
    gl=[i for i,c in enumerate(lo) if c in GL]; gr=[0]
    for a,b in zip(gl,gl[1:]):
        gr.append(b-1 if b-1>a and lo[b-1] not in GL else b)
    return gr+[len(lo)]
def ipa(lo,v,n,ou):
    nach=max(g for g in sricki(lo)[:-1] if g<=v)     # ˈ — пред ударената сричка
    out=[]
    for i,c in enumerate(lo):
        if i==nach: out.append('ˈ')
        if c in 'юя':
            pre='ʲ' if i>0 and lo[i-1] in IPA_C else 'j'
            g=(IPA_S if i==v else IPA_U)['у' if c=='ю' else 'а']
            out.append(pre+g*(n if i==v else 1))
        elif c=='ь': out.append('ʲ')
        elif c in IPA_S:
            g=IPA_S[c] if i==v else ('u' if c=='о' and ou else IPA_U[c])
            out.append(g*(n if i==v else 1))
        elif c=='д' and lo[i+1:i+2]=='ж': out.append('d')
        elif c in IPA_C: out.append(IPA_C[c])
    return ''.join(out)
def udarenie(f):
    v=f.index('\u0301')-1; return f.replace('\u0301',''),v

W=[]
W.append({'duma':'запи́салият','ramka':'грешен Евтихиан – казва {X} тази повест, – възпитан','izr':245,'bel':'от бележката ти на финалния запис','v':[
 ('удвоена ударена гласна','запиисалият'),('тире пред ударената сричка','за-писалият'),('удвоена + неударените а→ъ','зъпиисълийът'),
 ('IPA','§zɐˈpisɐlijɐt'),('IPA, ударената ×2','§zɐˈpiisɐlijɐt'),('IPA, ударената ×3','§zɐˈpiiisɐlijɐt')]})
W.append({'duma':'печа́л','ramka':'господаря си в неговата {X} и скръб и навсякъде','izr':245,'bel':'в 195 и 213 стана „пе-чал“','v':[
 ('както в 195 и 213','пе-чал'),('удвоена ударена гласна','печаал'),('IPA','§pɛˈtʃal'),('IPA, ударената ×2','§pɛˈtʃaal')]})
json.dump(W,open(f'{D}/varianti.json','w'),ensure_ascii=False,indent=1)
print('думи',len(W),'проби',sum(len(w['v']) for w in W),flush=True)
for w in W: print(' ',w['duma'],' | '.join(x for _,x in w['v']))
if '--samo-ramki' in sys.argv: sys.exit()

key,region=P.creds()
cfg=SP.SpeechConfig(subscription=key,region=region)
cfg.set_speech_synthesis_output_format(SP.SpeechSynthesisOutputFormat.Raw24Khz16BitMonoPcm)
cache=__import__('pathlib').Path(D)/'cache'; cache.mkdir(exist_ok=True)
def ssml(inner):
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="bg-BG">'
            f'<voice name="{P.VOICES["Kalina"]}"><prosody rate="-12%">{inner}</prosody></voice></speak>')
def glas(inner):
    doc=ssml(inner); h=hashlib.sha1(doc.encode()).hexdigest()[:16]; fp=cache/f'{h}.pcm'
    if not fp.exists():
        for t in range(4):
            syn=SP.SpeechSynthesizer(speech_config=cfg,audio_config=None)
            r=syn.speak_ssml_async(doc).get()
            if r.reason==SP.ResultReason.SynthesizingAudioCompleted: break
            print('  опит',t+1,'неуспешен:',r.cancellation_details.error_details[:120] if r.cancellation_details else r.reason,flush=True)
            __import__('time').sleep(15*(t+1))
        else: raise SystemExit('гласът не отговаря')
        fp.write_bytes(r.audio_data); __import__('time').sleep(3.2)
    return fp.read_bytes()
def vatre(x,plain):
    if x.startswith('§') and '|' in x:
        pre,ph=x[1:].split('|'); return html.escape(pre)+f'<phoneme alphabet="ipa" ph="{html.escape(ph)}">{html.escape(plain[len(pre):])}</phoneme>'
    if x.startswith('§'): return f'<phoneme alphabet="ipa" ph="{html.escape(x[1:])}">{html.escape(plain)}</phoneme>'
    return html.escape(x,quote=False)
out=[];n=0
for wi,w in enumerate(W):
    plain,v=udarenie(w['duma'])
    for vi,(label,x) in enumerate(w['v']):
        fn=f'w{wi}_{vi}.mp3'
        try:
            pcm=glas(html.escape(w['ramka'],quote=False).replace('{X}',vatre(x,plain)))
            subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','24000','-ac','1','-i','-','-b:a','64k',f'{D}/{fn}'],input=pcm,check=True)
            ok=True
        except Exception as e:
            print('  ГРЕШКА',wi,vi,x,repr(e)[:200],flush=True); ok=False
        out.append({'w':wi,'v':vi,'label':label,'x':x,'f':fn if ok else None}); n+=1
        print(n,wi,vi,w['duma'],x,'ok' if ok else 'ОТКАЗ',flush=True)
json.dump(out,open(f'{D}/rez.json','w'),ensure_ascii=False,indent=1)
print('край')
