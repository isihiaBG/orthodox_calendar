#!/usr/bin/env python3
"""Кръпка: думата от одобрен запис в целеви, изравнена по сила (26.12.2026).
    python3 krapka_duma.py <кеш-източник> <кеш-цел> <дума в източника> <дума в целта> <нов ключ>
Нищо не се плаща; целта не се пипа — резултатът е под новия ключ."""
# Кръпка: дума(и) от одобрен запис в целеви запис; изравнена по сила (RMS); шевове в паузите
import sys,json,array,math
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import eleven as E
R=E.RATE
def load(h): return json.loads((E.CACHE/f'{h}.json').read_text()), (E.CACHE/f'{h}.pcm').read_bytes()
def smp(t): return int(round(t*R))*2
def span(al,i,n):
    a=(al['end'][i-1]+al['start'][i])/2 if i else 0.0
    j=i+n; b=(al['end'][j-1]+al['start'][j])/2 if j<len(al['chars']) else al['end'][-1]
    return a,b
def rms(b):
    x=array.array('h',b); return math.sqrt(sum(v*v for v in x)/max(1,len(x)))
F=int(0.004*R)
def fade(b,inn):
    x=array.array('h',b)
    for q in range(min(F,len(x))):
        g=q/F
        if inn: x[q]=int(x[q]*g)
        else: x[-1-q]=int(x[-1-q]*g)
    return x.tobytes()
src,tgt,ws,wt,out=sys.argv[1:6]
sal,sp=load(src); tal,tp=load(tgt)
st,tt=''.join(sal['chars']),''.join(tal['chars'])
assert st.count(ws)==1 and tt.count(wt)==1,(st.count(ws),tt.count(wt))
si,ti=st.index(ws),tt.index(wt)
sa,sb=span(sal,si,len(ws)); ta,tb=span(tal,ti,len(wt))
seg=sp[smp(sa):smp(sb)]
# силата — само по звучащото (от първия до последния знак), не с паузите около думата:
# иначе пауза в целта (шев на стара кръпка) заглушава думата (092 77: ×0.55, 28.12.2026)
def zv(al,i,n):   # от първата до последната буква (точката носи паузата след себе си)
    q=[j for j in range(i,i+n) if al['chars'][j].isalpha()]
    return smp(al['start'][q[0]]),smp(al['end'][q[-1]])
g=rms(tp[slice(*zv(tal,ti,len(wt)))])/max(1,rms(sp[slice(*zv(sal,si,len(ws)))]))
x=array.array('h',seg); x=array.array('h',[max(-32768,min(32767,int(v*g))) for v in x]); seg=x.tobytes()
pcm=fade(tp[:smp(ta)],False)+fade(fade(seg,True),False)+fade(tp[smp(tb):],True)
d=(sb-sa)-(tb-ta); j=ti+len(wt)
# знаците: думата на целта се сменя с тази на източника, с нейните времена (може и различен запис — „гво́з-деите“ вместо „гво́здеите“)
al={'chars':tal['chars'][:ti]+sal['chars'][si:si+len(ws)]+tal['chars'][j:],
    'start':tal['start'][:ti]+[t-sa+ta for t in sal['start'][si:si+len(ws)]]+[t+d for t in tal['start'][j:]],
    'end':tal['end'][:ti]+[t-sa+ta for t in sal['end'][si:si+len(ws)]]+[t+d for t in tal['end'][j:]]}
(E.CACHE/f'{out}.pcm').write_bytes(pcm); (E.CACHE/f'{out}.json').write_text(json.dumps(al,ensure_ascii=False))
print(out,'сила ×',round(g,2),'дължина',round(sb-sa,3),'вместо',round(tb-ta,3))
