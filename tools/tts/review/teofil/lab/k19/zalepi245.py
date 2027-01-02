# Каченият запис (с поправките) + новият край от muzika245.py. Двата се сливат там, където mp3 кадрите им са
# БАЙТ ПО БАЙТ еднакви (стотици подред) — шев в звука няма: music и глас продължават непрекъснато до края.
import sys,json,struct,hashlib
W,OUT=sys.argv[1:3]; sys.path.insert(0,sys.argv[3]); from sgl import frames
T='/home/mypc/orthodox_calendar/tools/tts/'; C=T+'out/zhitia06/index_split_536'
c=open(C+'.mp3','rb').read(); n=open(W+'/final/index_split_536.mp3','rb').read(); st,F=frames(c); _,N=frames(n)
cj=json.load(open(C+'.json')); nj=json.load(open(W+'/final/index_split_536.json')); A,B=cj['sents'],nj['sents']
fr=44100/1152; k=int(A[240]['t']*fr); u=F[k:k+20]; cand=[i for i in range(len(N)-20) if N[i:i+20]==u]; assert len(cand)==1,cand; o=k-cand[0]
a=b=k
while F[a-1]==N[a-1-o]: a-=1
while F[b]==N[b-o]: b+=1
print('еднакви кадри',b-a,'=',round((b-a)/fr,1),'s: от',round(a/fr,2),'до',round(b/fr,2),'| изр. 245 почва в',A[245]['t'])
cut=k+40; assert a+100<cut<b-100
out=F[:cut]+N[cut-o:]; h=bytearray(out[0]); q=h.index(b'Info'); fl=struct.unpack('>I',h[q+4:q+8])[0]; tot=sum(map(len,out)); struct.pack_into('>II',h,q+8,len(out)-1,tot)
if fl&4:
    cum=[0]
    for f in out: cum.append(cum[-1]+len(f))
    for x in range(100): h[q+16+x]=min(255,int(256*cum[int(x/100*len(out))]/tot))
out[0]=bytes(h); m=c[:st]+b''.join(out); open(OUT+'/index_split_536.mp3','wb').write(m)
s=round(o/fr,4); print('отместване',s,'| по json',round(A[244]['t']-B[244]['t'],4))
for i in (245,246):
    for x in 'te': A[i][x]=round(B[i][x]+A[244]['t']-B[244]['t'],3)
cj['duration']=round((len(out)-1)/fr,3); js=json.dumps(cj,ensure_ascii=False).encode(); open(OUT+'/index_split_536.json','wb').write(js)
print('дължина',cj['duration'],'v',hashlib.sha1(m+js).hexdigest()[:12],[ (A[i]['t'],A[i]['e']) for i in(244,245,246)])
