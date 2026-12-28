# Втори кръг на кръпките на 092 — по коментарите на автора на страницата с кръпките (28.12.2026).
# ПЛАЩА СЕ само частта „проби“ (изрична молба: „Пробвай с…“, „Генерирай го с…“). Лепенето е безплатно (krapka_duma.py).
import json,os,sys,subprocess
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
import eleven as E
D=Path(__file__).resolve().parent; O=D/'krag2'; O.mkdir(exist_ok=True)
B,CH='zhitia01','index_split_092'; C=E.CACHE; G='\u0300'
E.GLAVA['tek']=(B,CH); E.GLAVA['zapis']=None; E.PINS[:]=[]
z=json.loads((E.ZAPIS_D/f'{B}__{CH}.json').read_text())
sent=json.load(open('/tmp/claude-1000/razlika092_sent.json'))
kr=json.load(open(D/'krapki_rez.json'))
k=E.key(); bud={'reserve':2000,'spent':0}
def txt(f): return ''.join(json.loads((C/f'{f}.json').read_text())['chars'])
def gen(ci,sp,text,speed=None,kind='text'):
    old=E.VOICES[sp].get('speed')
    if speed: E.VOICES[sp]['speed']=speed
    s=sent[ci]; i=s.find(text[:20]); i=max(i,0)
    prev=(''.join(sent[max(0,ci-2):ci])+s[:i])[-600:]; nxt=(s[i+len(text):]+''.join(sent[ci+1:ci+3]))[:600]
    os.environ['ELEVEN_POPRAVKA']=f'{B}/{CH}:'+text
    E._synth(k,sp,text,bud,prev,nxt,kind); E.VOICES[sp]['speed']=old
    f=E.GLAVA['fajl']; assert txt(f)==text,(ci,txt(f)[:60]); return f
def lepi(src,tgt,ws,wt,out):
    assert txt(src).count(ws)==1 and txt(tgt).count(wt)==1,(out,txt(src).count(ws),txt(tgt).count(wt))
    subprocess.run([sys.executable,'/home/mypc/orthodox_calendar/tools/tts/krapka_duma.py',src,tgt,ws,wt,out],check=True)
    return out
def old(ci): return z[ci]['f']
R={}   # ci → {вариант: ключ}
# ── безплатно: части от стария запис ──
R[111]={'':lepi(old(111),kr['111'],'и вси́чки се уда́вили.','и вси́чки се уда́вили.','kr2_111')}
w='ни́е, като́ сграбчи́хме все́ки по една́ дъска́, кой каква́то можа́, плу́вахме поотде́лно, но́сени от бу́рята. По̀вече ни́що не зна́я.'
R[144]={'':lepi(old(144),kr['144'],w,w,'kr2_144')}
R[145]={'':lepi(kr['145'],old(145),'по Бо́жий про́мисъл','по Бо́жий проми́шъл','kr2_145')}
R[77]={'':lepi(old(77),kr['77'],'заради́ мона́шески живо́т.','заради́ мо-на́шески живо́т.','kr2_77')}
R[201]={'':lepi(old(201),kr['201'],'и да се наслажда́ва на виде́нието на Лице́то Бо́жие.','и да се наслажда́ва на виде́нието на Лице́то Бо́жие.','kr2_201')}
if 'BEZPLATNO' in os.environ:
    json.dump(R,open(D/'krag2_rez.json','w'),ensure_ascii=False,indent=1); sys.exit('само безплатното')
# ── проби (плаща се) ──
s=sent[101][60:]; p=gen(101,'narrator_slovo',s.replace('в дома́ на','в домъ́ на'))
R[101]={'':lepi(p,old(101),txt(p),'Като́ вля́зъл в дома́ на господа́ря си, той се́днал с наве́дена глава́, с и́зпито лице́ и в смуще́ние мълча́л.','kr2_101')}
s=sent[154][205:].strip(); p=gen(154,'narrator_slovo',s.replace('ако́ не сто́ри','ако́ не благоволи'+G+' да сто́ри'))
R[154]={'':lepi(p,old(154),txt(p),'Но гуспо́т не благоволи́ да ми откри́е досега́, – осве́н ако́ не сто́ри това́ днес чрез те́бе, свети́ о́тче!','kr2_154')}
s=sent[184]
R[184]={'A':gen(184,'narrator_slovo',s,0.85),'B':gen(184,'narrator_slovo',s.replace('свети́, как','свети́, – как'),0.85)}
R[186]={'':gen(186,'kalinik',sent[186].replace('до́блестно','до'+G+'блестно'),0.85)}
R[202]={'':gen(202,'narrator_slovo',sent[202].replace('послужи́ха','послу́жиха'),kind='finale')}
R[24]={}
for v,g in (('A','го́рко'),('B','го'+G+'рко')):
    p=gen(24,'narrator_slovo',f'и под влия́ние на бе́дствието и страхъ́ от смъртта́, {g} пла́чеха.')
    R[24][v]=lepi(p,kr['24'],f'смъртта́, {g} пла́чеха.','смъртта́ го́рко пла́чеха.',f'kr2_24{v}')
R[28]={}
for v,g in (('A','утго́ре'),('B','ут-го́ре'),('C','отго'+G+'ре')):
    p=gen(28,'narrator_slovo',f'сля́зоха в една́ ма́лка ло́дка, осо́бено устро́ена, покри́та {g} и безопа́сна от пота́пяне,')
    R[28][v]=lepi(p,kr['28'],f'покри́та {g} и','покри́та отго́ре и',f'kr2_28{v}')
R[31]={}
for v,g in (('A','о'+G+'тче'),('B','о́тче')):
    p=gen(31,'narrator_slovo',f'– Жела́ем ти – ка́зваха те – да бъ́деш здрав, любе́знейши, {g}!')
    R[31][v]=lepi(p,old(31),txt(p),'– Жела́ем ти – ка́зваха те – да бъ́деш здрав, любе́знейши о́тче!',f'kr2_31{v}')
R[61]={'A':gen(61,'narrator_slovo',sent[61],0.85),'B':gen(61,'narrator_slovo',sent[61],0.8)}
s=sent[63][119:].strip(); p=gen(63,'narrator_slovo',s.replace('сто́риш','сто'+G+'риш'))
R[63]={'':lepi(p,old(63),txt(p),'По́сле, какво́то той ти заповя́да, ще сто́риш и ще се спаси́ш.','kr2_63')}
p=gen(97,'narrator_slovo','ще донесе́те ща́стие на нас, ръби'+G+'те, ще обси́пете с благодея́нията си нужда́ещите се,')
q=lepi(p,kr['97'],'ръби'+G+'те,','ра-би́те,','kr2_97a')
R[97]={'':lepi(old(97),q,'вси́чки на́ши наде́жди са излъ́гани.','вси́чки на̀ши наде́жди са излъ́гани.','kr2_97')}
json.dump(R,open(D/'krag2_rez.json','w'),ensure_ascii=False,indent=1)
print('кредити сега:',E.remaining(k))
