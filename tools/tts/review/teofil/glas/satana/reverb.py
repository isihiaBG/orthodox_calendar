# Реверберацията за репликите на сатаната: темпо (rubberband, височината не се пипа) + конволюция
# с отека на храма (../ir_hram.wav) в numpy. ⚠ afir на ffmpeg тук връща ТИШИНА (02.01.2027) — не го ползвай.
# Силата на отека: RMS на „мокрото“ = k × RMS на сухото.
import subprocess,wave,json,numpy as np
SR=44100
w=wave.open('../ir_hram.wav'); ir=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2)/32768
def dekod(f,t):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-af',f'aresample={SR},rubberband=tempo={t}:formant=preserved','-ac','1','-f','s16le','-'],capture_output=True,check=True)
    return np.frombuffer(r.stdout,'<i2').astype(float)/32768
def conv(x,h):
    n=1<<int(np.ceil(np.log2(len(x)+len(h)))); return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)+len(h)]
rms=lambda a:np.sqrt((a**2).mean())
VID={'_t09':(0.9,0.35),'_t08':(0.8,0.35),'_t09_r08':(0.9,0.7),'_t09_r13':(0.9,1.1),'_t09_r20':(0.9,1.7)}
for n in json.load(open('tekst.json')):
    for suf,(t,k) in VID.items():
        x=dekod(f'{n}.mp3',t)
        wet=np.stack([conv(x,ir[:,c]) for c in range(2)],1)
        wet*=k*rms(x)/rms(wet[:len(x)])
        y=wet.copy(); y[:len(x)]+=x[:,None]*0.9
        # краят — до −60 dB от върха, после кратко заглъхване
        e=np.abs(y).max(1); lim=e.max()*1e-3; end=int(np.nonzero(e>lim)[0][-1])+1
        y=y[:end]; fo=min(int(0.5*SR),len(y)); y[-fo:]*=np.linspace(1,0,fo)[:,None]
        y/=max(1,np.abs(y).max()/0.95)
        subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-b:a','160k',f'{n}{suf}.mp3'],
                       input=(y*32767).astype('<i2').tobytes(),check=True)
        print(n,suf,round(len(x)/SR,1),'→',round(len(y)/SR,1),'s')
