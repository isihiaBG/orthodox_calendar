# Победителите от кръговете 9–17 (автора, 01–02.01.2027) → МЕСТАТА в главата: всяко изписване
# се слага само там, където авторът го е отбелязал при слушането (belejki_udar_k1), не по цялата
# глава. Изход: tools/tts/mesta_zhitia06_index_split_536.json (чете го azure_life.py).
# Пускане: python3 sabiri.py   (таблицата за преглед — на екрана)
import sys,re,json,os,unicodedata
T='/home/mypc/orthodox_calendar/tools/tts'
sys.path.insert(0,T)
import azure_life as A
L=f'{T}/review/teofil/lab'
DUMA=re.compile(r'[А-Яа-яЁёЍѝ\u0300\u0301]+(?:-[А-Яа-яЁёЍѝ\u0300\u0301]+)*')
def gol(w):
    # без знаците за ударение (и тежкото „ѐ“ в текста), но „ѝ“ остава буква
    t=re.sub(r'(?<![иИ])\u0300','',unicodedata.normalize('NFD',w).replace('\u0301',''))
    return unicodedata.normalize('NFC',t).lower()

# Избор при няколко „Става“ в един кръг — по бележката на автора; иначе първият.
IZBOR={('врага',30):'§vrɐˈgaː',            # k11: „последното е най-сполучливо“
       ('посрамен',203):'§posˈramɛn',      # k10: „последното е най-добре“
       ('телом',209):'§ˈtɛlom',            # k10: „последното е най-сполучливо“
       ('повторим',232):'§povˈtɔrim',      # k10: „последното е най-сполучливо“
       ('четиридесетте',153):'четиридесет-тее',   # k9: „третото звучи най-естествено“
       ('окаяният',47):'§uˈkaaaaaajɐnijɐt',       # k14: „последното е най-добро“
       ('нозете',176):'нузеете',
       ('записалият',245):'§zɐˈpiiisɐlijɐt'}   # k17: „последното сякаш е най-добре“           # скъсеното (k12) е монтаж — засега текстът от k11
# Авторът: „остави го“; и гласови поправки без дума в кръговете.
OSTAVI={('най-малкия',7)}
GLAS=[(17,'та','тъ','k9: „смени та с тъ (само за изговарянето)“'),
      (190,'та','тъ','k9: „та и аз → тъ и аз (само за изговора)“'),
      # кръг 18 (автора, 02.01.2027, по слушане от сайта) — надделява над по-старите кръгове
      (39,'ужаси','ужа-си','k18'),
      (67,'бесовски','бесооооовски','k18'),
      (86,'изгорили','изго-рили','k18'),
      (140,'умилостивя','умилостивьъ','k18'),
      (157,'та','тъ','k18'),
      (182,'подкрепих','подкрепи́х','k18'),
      (245,'покаяние','покаяание','k18'),
      (147,'посрамиш','посраамиш','k19')]

# Изреченията — като в azure_life.main (преди препратките и речника).
sents=[]
for kind,txt in A.blocks(A.BOOKS['zhitia06'],'OEBPS/Text/index_split_536.xhtml'):
    for piece in A.split_sentences(txt):
        sp=re.sub(r'^Превод:\s*','',A.NOTE.sub('',piece).strip())
        if re.search(r'[А-Яа-я]',A.P.apply_lexicon(A.P.expand_abbr(sp),{})): sents.append(sp)
assert len(sents)==247,len(sents)

# Местата от слушането: (изречение, № на думата тогава, думата).
U=[json.loads(l[l.index('{'):])['data'] for l in open(f'{T}/review/teofil/slushane/belejki_udar_k1.jsonl') if l.strip()]
V9=json.load(open(f'{L}/k9/varianti.json'))
koren={(gol(w['duma']),w['izr']):[tuple(m) for m in w['mesta']] for w in V9}

# Победителят по (дума, изречение): последният кръг със „Става“.
pob={}
for k in range(9,18):
    V=json.load(open(f'{L}/k{k}/varianti.json')); O={}
    fn=[f for f in os.listdir(f'{L}/k{k}/otzivi') if 'final' in f][0]
    for l in open(f'{L}/k{k}/otzivi/{fn}'):
        d=json.loads(l[l.index('{'):]); m=re.match(rf'k{k}_w(\d+)_(\d+)$',d['id'])
        if m: O[(int(m[1]),int(m[2]))]=(d.get('data') or {}).get('o')
    for wi,w in enumerate(V):
        izr=36 if k==16 else w['izr']                 # k16: „погибелта“ е в изр. 36 (там — 4 по грешка)
        da=[x for vi,(_,x) in enumerate(w['v']) if O.get((wi,vi))=='da']
        if da: pob[(gol(w['duma']),izr)]=(k,da)

def nameri(s,w,j=None):
    ms=[m for m in DUMA.finditer(sents[s]) if gol(m.group())==w]
    if not ms: raise SystemExit(f'няма „{w}“ в изр. {s}: {sents[s][:120]}')
    if j is None:
        if len(ms)>1: print(f'  ⚠ „{w}“ в изр. {s} — {len(ms)} пъти, взето първото')
        return ms[0]
    vse=[m.start() for m in DUMA.finditer(sents[s])]
    return min(ms,key=lambda m:abs(vse.index(m.start())-j))

out=[]
for (w,izr),(k,da) in sorted(pob.items(),key=lambda t:t[0][1]):
    if (w,izr) in OSTAVI: continue
    x=IZBOR.get((w,izr),da[0])
    assert x in da or (w,izr) in IZBOR,(w,izr,x)
    if x.startswith('⧉'): raise SystemExit(f'монтаж без замяна: {w} {x}')
    mesta=koren.get((w,izr)) or [(izr,None)]
    for s,j in mesta:
        m=nameri(s,w,j)
        out.append({'s':s,'a':m.start(),'b':m.end(),'w':m.group(),'x':x,'ot':f'k{k}'})
for s,w,x,bel in GLAS:
    m=nameri(s,w); out.append({'s':s,'a':m.start(),'b':m.end(),'w':m.group(),'x':x,'ot':bel})
# Едно място от две думи на кръговете (напр. „роден“ от изр. 138 и 185) — печели по-късният кръг.
po={}
for o in out:
    kl=(o['s'],o['a']); st=po.get(kl)
    if st: print(f"  двойно: изр. {o['s']} „{o['w']}“: {st['x']} ({st['ot']}) / {o['x']} ({o['ot']})")
    if not st or (o['ot'][1:].isdigit() and st['ot'][1:].isdigit() and int(o['ot'][1:])>int(st['ot'][1:])): po[kl]=o
out=list(po.values())
ss=sorted((o['s'],o['a'],o['b']) for o in out)
for p,q in zip(ss,ss[1:]): assert not (p[0]==q[0] and q[1]<p[2]),(p,q)
out.sort(key=lambda o:(o['s'],o['a']))
json.dump(out,open(f'{T}/mesta_zhitia06_index_split_536.json','w'),ensure_ascii=False,indent=0)
for o in out: print(f"{o['s']:>3} {o['w']:<22} → {o['x']:<26} {o['ot']}")
print('места',len(out),'думи',len(pob)-len(OSTAVI))
