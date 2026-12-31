# 092, парче 171 (старецът: „Зная и аз, но мълчах…“) — наново с нормално темпо
# (автора, 31.12.2026: при 0.85 „почти заспало“). ПЛАЩА СЕ (~70 кредита на вариант).
import json,os,sys
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import eleven as E
B,CH='zhitia01','index_split_092'; C=E.CACHE
E.GLAVA['tek']=(B,CH); E.GLAVA['zapis']=None; E.PINS[:]=[]
z=json.loads((E.ZAPIS_D/f'{B}__{CH}.json').read_text())
ci=171; nt=z[ci]['t']
prev=''.join(x['t'] for x in z[ci-2:ci])[-600:]; nxt=''.join(x['t'] for x in z[ci+1:ci+3])[:600]
k=E.key(); bud={'reserve':2000,'spent':0}
rez={}
for sp in [float(x) for x in sys.argv[1:]]:
    old=E.VOICES['kalinik'].get('speed'); E.VOICES['kalinik']['speed']=sp
    os.environ['ELEVEN_POPRAVKA']=f'{B}/{CH}:'+nt
    pcm,al=E._synth(k,'kalinik',nt,bud,prev,nxt,'text'); E.VOICES['kalinik']['speed']=old
    f=E.GLAVA['fajl']; assert ''.join(al['chars'])==nt
    rez[str(sp)]=f; print(sp,f,f'{len(pcm)/2/E.RATE:.2f} s',flush=True)
json.dump(rez,open(os.path.join(os.path.dirname(__file__),'temp171_rez.json'),'w'),indent=1)
print('кредити:',E.remaining(k))
