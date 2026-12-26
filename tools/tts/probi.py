#!/usr/bin/env python3
"""Проби за поправка на думи от проверката по звука (23.12.2026).
    python3 probi.py <книга> <глава> <папка-на-проверката> <изход.json> '{"<№>": [["А", "<нова дума>"], ...]}'
Вариант: ", дума" — запетая отпред; "старо=>ново" — замяна другаде в изречението.
Записва цялото изречение наново (ПЛАЩА СЕ), с контекста около него; текстовете — без YER."""
import json,sys,re,subprocess,hashlib
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
import eleven as E, udarenie_ot_zvuka as U
A='\u0301'; G='\u0300'
# пререндирането — със старите текстове (без YER), за да съвпадне с качения звук
import os
BOOK,CH,PAGE,OUTF=sys.argv[1:5]
# без „ъ“ — само за записаното преди правилата за „ъ“; новите глави (634, 021…) са С тях (26.12.2026)
if BOOK=='razgovori' or (BOOK,CH) in {('zhitia12','index_split_1136'),('zhitia12','index_split_1137'),('zhitia12','index_split_1138'),('zhitia01','index_split_004')}:
    yer=set(b for a,b in E.YER_LOCAL)|set(g for a,b in E.YER_WORDS for g in (b,b[0].upper()+b[1:]))
    E.SLOVO_FIX[:]=[(p,n) for p,n in E.SLOVO_FIX if n not in yer]
VAR={int(k):v for k,v in json.loads(sys.argv[5]).items()}
calls=U.collect(BOOK,CH)
# ⚠ пробата е нов запис: без това изречение със заковано парче връща СТАРИЯ запис (24.12.2026). След collect — той ги ползва.
E.PINS[:]=[]
items=json.load(open(f'/home/mypc/orthodox_calendar/tools/tts/review/{PAGE}/items.json'))
_rp=__import__('pathlib').Path(f'/home/mypc/orthodox_calendar/tools/tts/work/udarenie_w2v_{BOOK}_{CH}.json')
try: R=json.loads(_rp.read_text()) if _rp.exists() else []
except ValueError: R=[]  # проверката още пише файла
out=[]; b={'reserve':2000,'spent':0}
for n,vs in VAR.items():
    it=items[n-1]
    # думата не е в проверката по звука (авторът я чу сам, 26.12.2026) — самият запис стига: w, ctx, ci
    r=next((r for r in R if r['w']==it['w'] and r['ctx']==it['ctx'] and abs(r['alarm']-it['alarm'])<1e-6), it)
    text,pcm,al,kind,sp=calls[r['ci']]
    a=text.find(r['ctx']); assert a>=0
    pos=a+r['ctx'].find(r['w']); w=r['w']; assert text[pos:pos+len(w)]==w
    st=max([m.end() for m in re.finditer(r'[.!?;:]["“”«»]?\s+', text[:pos])]+[0])
    m=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[pos:]); en=pos+m.end() if m else len(text)
    sent=text[st:en].rstrip()
    for lab,nw in vs:
        if '=>' in nw:
            o_,n_=nw.split('=>'); core=n_
            # замяната е в следващото изречение („ре́чи? Кълна́ се…“) — пробата е от двете (26.12.2026)
            while o_ not in text[st:en] and en<len(text):
                m2=re.search(r'[.!?;]["“”«»]?(\s+|$)', text[en:]); en=en+m2.end() if m2 else len(text)
            sent0=text[st:en].rstrip(); assert o_ in sent0, o_; seg=sent0.replace(o_,n_,1)
        else:
            core=nw[2:] if nw.startswith(', ') else nw
            seg=(text[st:pos].rstrip()+', ' if nw.startswith(', ') else text[st:pos])+core+text[pos+len(w):en].rstrip()
        print('  ',seg[max(0,seg.find(core)-40):seg.find(core)+30])
        if text[st:pos].startswith(' '): pass
        p,al2=E.synth(E.key(),sp,seg,b,text[:st],text[en:],kind)
        out.append(dict(n=n,duma=w,lab=lab,nw=nw,seg=seg,kind=kind,sp=sp,ci=r['ci'],st=st,en=en,
                        h=hashlib.sha1(json.dumps([E.VOICES[sp]['voice_id'],E.MODEL,E.settings(sp,kind,seg),E.SEED,seg],ensure_ascii=False).encode()).hexdigest()[:20]))
        print(n,lab,nw,len(seg),'| знаци до тук',b['spent'],flush=True)
json.dump(out,open(OUTF,'w'),ensure_ascii=False,indent=1)
