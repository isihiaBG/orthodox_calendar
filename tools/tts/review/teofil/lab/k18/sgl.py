import json,subprocess,struct,numpy as np
P='/tmp/claude-0/s/710428518960/scratchpad/'
R='/home/user/orthodox_calendar/tools/tts/review/teofil/final/index_split_536.json'
BR=[0,32,40,48,56,64,80,96,112,128,160,192,224,256,320]
def frames(b):
    i=0
    if b[:3]==b'ID3': i=10+((b[6]&127)<<21|(b[7]&127)<<14|(b[8]&127)<<7|b[9]&127)
    st=i;F=[]
    while i+4<=len(b):
        h=b[i:i+4]
        assert h[0]==255 and h[1]&0xE0==0xE0,(i,h)
        assert (h[1]>>3)&3==3 and (h[2]>>2)&3==0
        n=144*BR[h[2]>>4]*1000//44100+((h[2]>>1)&1); F.append(b[i:i+n]); i+=n
    return st,F
def mdb(f):
    o=4+(0 if f[1]&1 else 2); return f[o]<<1|f[o+1]>>7
if __name__=='__main__':
    b=open(P+'t/orig.mp3','rb').read(); st,F=frames(b); print('кадри',len(F),'начало',st,b'Info' in F[0],b'Xing' in F[0],len(F[0]),'остатък',len(b)-st-sum(map(len,F)))
    S=json.load(open(R))['sents']
    for i in (39,67,86,140,157,182):
        a,z=S[i-1]['e'],S[i]['t']; c,d=S[i]['e'],S[i+1]['t']
        g=lambda u,v:[(k,mdb(F[k])) for k in range(int((u+.04)*44100/1152)+1,int((v)*44100/1152)+2)]
        print(i,round(z-a,3),g(a,z),'|',g(c,d))
