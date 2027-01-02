import json,subprocess,numpy as np
S='/tmp/claude-1000/s/438895706709/scratchpad/'; T='/home/mypc/orthodox_calendar/tools/tts/'
def L(d,a,l): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',d+'.mp3','-af',f'atrim={a}:{a+l},pan=mono|c0=c0','-f','s16le','-'],capture_output=True).stdout,'<i2').astype(float)
from concurrent.futures import ThreadPoolExecutor as E
P=dict(starA=T+'review/teofil/final/index_split_536',seg=T+'out/zhitia06/index_split_536',nov=S+'gotov/index_split_536')
J={k:json.load(open((T+'out/zhitia06_bak_20270102_141204/index_split_536' if k=='starA' else v)+'.json'))['sents'] for k,v in P.items()}
with E(3) as ex: X=dict(zip(P,ex.map(lambda k:L(P[k],J[k][243]['t'],90),P)))
R=44100
q=lambda x,a,b:float(np.percentile(np.sqrt((x[int(a*R):int(b*R)][:int((b-a)*R)//882*882].reshape(-1,882)**2).mean(1)),5)) 
for k in P:
    z=J[k][243]['t']; j=J[k]; x=X[k]; w=x[:len(x)//441*441].reshape(-1,441); e=np.abs(w).max(1)
    print(k,'фон под 244:',round(q(x,j[244]['t']-z,j[244]['e']-z)),'| под 245 по 5 s:',[round(q(x,j[245]['t']-z+5*i,j[245]['t']-z+5*i+5)) for i in range(6)],'| под „Амин“:',round(q(x,j[246]['t']-z,j[246]['e']-z)),'| нулеви 10 ms от 245 до 8 s след Амин:',int((e[int((j[245]['t']-z)*100):int((j[246]['e']-z+8)*100)]<4).sum()))
a=J['seg'][244]['e']-J['seg'][243]['t']-.1; d=np.abs(X['seg'][:int(a*R)]-X['nov'][:int(a*R)]); print('243–244 спрямо качения: макс. разлика',d.max())
# след 245 — музиката спрямо стария запис (същото място в музиката)
zs,zn=J['starA'][243]['t'],J['nov'][243]['t']; p=J['starA'][246]['e']-zs+3; y=X['starA'][int(p*R):int((p+6)*R)]; c=X['nov'][int((p-.3)*R):int((p+6.3)*R)]; n=len(c)*2; f=np.fft.irfft(np.fft.rfft(c,n)*np.conj(np.fft.rfft(y,n))); k=int(np.argmax(f[:len(c)-len(y)+1])); s=c[k:k+len(y)]; print('музиката след „Амин“: корелация',round(float(s@y/np.sqrt((s@s)*(y@y))),5),'отместване',round(k/R-.3,4))
