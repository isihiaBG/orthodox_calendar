from sgl import *
import hashlib,sys
R=P+'old/index_split_536.json'   # json-ът на каченото, не вече обновеният в хранилището
orig=open(P+'t/orig.mp3','rb').read(); st,F=frames(orig); js=open(R,'rb').read()
print('отпечатък на каченото:',hashlib.sha1(orig+js).hexdigest()[:12])
J=json.loads(js); S=J['sents']; B=1152; SR=44100
IZ={39:('t/0_sega','t/1_ужа-си'),67:('b/0_sega','b2/9'),86:('v/0_sega','v/1'),140:('g/0_sega','g/1'),157:('d/0_sega','d/1'),182:('e/0_sega','e2/10'),245:('z/0','z/2')}
def dec(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-af','pan=mono|c0=c0','-f','s16le','-'],capture_output=True,check=True).stdout,np.int16)
def up(f): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-f','s16le','-ar','24000','-ac','1','-i',P+f+'.pcm','-ar','44100','-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).astype(float)*32768
O=dec(P+'t/orig.mp3'); G=None; plan=[]
for i,(old,new) in IZ.items():
    g=up(old); a=int(S[i]['t']*SR)-2000; y=O[a:a+len(g)+6000].astype(float); L=len(g)+len(y)
    c=np.fft.irfft(np.fft.rfft(y,2*L)*np.conj(np.fft.rfft(g,2*L))); k=int(np.argmax(c)); s=y[k:k+len(g)]; G=float(s@g/(g@g)); on=a+k; en=on+len(g)
    mid0=(S[i-1]['e']+S[i]['t'])/2; mid1=(S[i]['e']+S[i+1]['t'])/2
    f0=int(mid0*SR/B)+1; f1=int(mid1*SR/B)+1        # кадър k → проби (k-1)*1152
    h=up(new)*G; rel=on-(f0-1)*B; r=(f1-1)*B-en; n=round((rel+len(h)+r)/B)
    pcm=np.zeros((n+6)*B); pcm[rel:rel+len(h)]=h; p16=np.clip(np.round(pcm),-32768,32767).astype('<i2')
    subprocess.run(['ffmpeg','-y','-v','error','-f','s16le','-ar','44100','-ac','1','-i','-','-ac','2','-af','pan=stereo|c0=c0|c1=c0','-c:a','libmp3lame','-b:a','160k','-reservoir','0','-f','mp3','-id3v2_version','0',P+'sgl/p.mp3'],input=p16.tobytes(),capture_output=True,check=True); m=open(P+'sgl/p.mp3','rb').read()
    _,N=frames(m); assert b'Info' in N[0]; N=N[1:1+n]; assert len(N)==n
    plan.append((i,f0,f1,N,len(h)/SR,(n-(f1-f0))*B/SR)); print(i,'усилване',round(G,4),'кадри',f1-f0,'→',n,'пауза преди/след',round(rel/SR,3),round((n*B-rel-len(h))/SR,3))
out=[];p=0
for i,f0,f1,N,_,_ in plan: out+=F[p:f0]+N; p=f1
out+=F[p:]
h=bytearray(out[0]); q=h.index(b'Info'); fl=struct.unpack('>I',h[q+4:q+8])[0]; tot=sum(map(len,out))
assert fl&3==3; struct.pack_into('>II',h,q+8,len(out)-1,tot)
if fl&4:
    cum=np.cumsum([0]+[len(f) for f in out]); 
    for x in range(100): h[q+16+x]=min(255,int(256*cum[int(x/100*len(out))]/tot))
out[0]=bytes(h); (new:=open(P+'sgl/index_split_536.mp3','wb')).write(orig[:st]+b''.join(out)); new.close()
T=json.loads(js); d=0; pl={x[0]:x for x in plan}
for k,s in enumerate(T['sents']):
    s['t']=round(s['t']+d,3)
    if k in pl: s['e']=round(s['t']+pl[k][4],3); d+=pl[k][5]
    else: s['e']=round(s['e']+d,3)
T['duration']=round(T['duration']+d,3); open(P+'sgl/index_split_536.json','w').write(json.dumps(T,ensure_ascii=False))
print('разлика в дължината',round(d,4),'s; нова',T['duration'])
# проверка: извън шестте изречения — същият звук до проба; вътре — новото парче
W=dec(P+'sgl/index_split_536.mp3'); po=pn=0
for i,f0,f1,N,l,dd in plan+[(None,len(F)+5,0,[],0,0)]:
    e=(f0-1)*B-1105 if i is not None else len(O); m=min(e-po,len(W)-pn); x=np.abs(O[po:po+m].astype(int)-W[pn:pn+m]); print('до',i,'макс. разлика',x.max(),'проби',m)
    if i is not None:
        ns=pn+(e-po)+1105; g=up(IZ[i][1]); z=W[ns:ns+len(N)*B].astype(float); L=len(g)+len(z); c=np.fft.irfft(np.fft.rfft(z,2*L)*np.conj(np.fft.rfft(g,2*L))); k=int(np.argmax(c)); s=z[k:k+len(g)]
        print('   ново',i,'корелация',round(float(s@g/np.sqrt((s@s)*(g@g))),4),'начало по json',T['sents'][i]['t'],'по звука',round((ns+k)/SR,3),'тишина преди',np.abs(z[:k-200]).max())
        po=(f1-1)*B+1105; pn=ns+len(N)*B+1105
print('прозвучава до края:',len(W)/SR)
