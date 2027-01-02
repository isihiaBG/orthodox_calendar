# Изр. 245 върви върху финалната музика — кръг 18 го смени само с глас и музиката под него изчезна
# (автора, 02.01.2027). Тук: новият глас влиза в glas.wav и се пуска СЪЩОТО смесване (sglobi_final.py).
# Пускане: muzika245.py <работна папка> [baza]   baza — без промяна, за сверка със стария запис.
import sys,os,json,subprocess,wave,numpy as np
W=sys.argv[1]; B=len(sys.argv)>2; H=os.path.dirname(os.path.abspath(__file__)); D=os.path.dirname(os.path.dirname(H)); T=os.path.dirname(os.path.dirname(D))
R=44100; os.makedirs(W,exist_ok=True)
w=wave.open(D+'/final/glas.wav'); assert (w.getframerate(),w.getnchannels())==(R,1); g=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float)
gj=json.load(open(D+'/final/glas.json')); GS=gj['sents']
def kus(f,a,b): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-i',f,'-t',str(b-a),'-af','pan=mono|c0=c0','-f','s16le','-'],capture_output=True,check=True).stdout,'<i2').astype(float)
if not B:
    N=os.environ.get('NOV',T+'/out/zhitia06/index_split_536'); NS=json.load(open(N+'.json'))['sents']   # записът с новия глас без музика
    def fit(i):                       # сила на качения запис спрямо glas.wav — по непроменено изречение без музика
        y=kus(N+'.mp3',NS[i]['t']-.05,NS[i]['e']+.05); x=g[int(GS[i]['t']*R):int(GS[i]['e']*R)]; L=len(x)+len(y)
        c=np.fft.irfft(np.fft.rfft(y,2*L)*np.conj(np.fft.rfft(x,2*L))); k=int(np.argmax(c[:len(y)])); s=y[k:k+len(x)]; x=x[:len(s)]
        return float(s@x/(x@x)),float(s@x/np.sqrt((s@s)*(x@x)))
    f=[fit(i) for i in (196,199,201)]; print('сила, корелация',f); G=float(np.median([a for a,_ in f]))
    n=kus(N+'.mp3',NS[245]['t']-.05,NS[245]['e']+.05)/G; q=np.nonzero(np.abs(n)>3)[0]; n=n[q[0]:q[-1]+1]
    a,b=int(GS[245]['t']*R),int(GS[245]['e']*R); d=len(n)-(b-a); print('новото е по-дълго с',round(d/R,3),'s; връх',np.abs(n).max(),'стар',np.abs(g[a:b]).max())
    g=np.concatenate([g[:a],n,g[b+1:]]); d=(len(n)-(b+1-a))/R
    GS[245]['e']=round(GS[245]['e']+d,3); GS[246]['t']=round(GS[246]['t']+d,3); GS[246]['e']=round(GS[246]['e']+d,3); gj['duration']=round(gj['duration']+d,3)
os.makedirs(W+'/final',exist_ok=True)
o=wave.open(W+'/final/glas.wav','wb'); o.setparams((1,2,R,0,'NONE','')); o.writeframes(np.clip(np.round(g),-32768,32767).astype('<i2').tobytes()); o.close()
json.dump(gj,open(W+'/final/glas.json','w'),ensure_ascii=False)
for p in ('suno','glas'):
    if not os.path.lexists(f'{W}/{p}'): os.symlink(f'{D}/{p}',f'{W}/{p}')
t=open(D+'/sglobi_final.py').read(); x="D=os.path.dirname(os.path.abspath(__file__))"; assert x in t
exec(compile(t.replace(x,f"D={W!r}"),'sglobi_final','exec'),{'__name__':'__main__'})
