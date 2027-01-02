# Реверберацията за репликите на сатаната: темпо (rubberband, височината не се пипа) + конволюция
# с отека на храма (../ir_hram.wav) в numpy. ⚠ afir на ffmpeg тук връща ТИШИНА (02.01.2027) — не го ползвай.
# Силата на отека: RMS на „мокрото“ = k × RMS на сухото.
import subprocess,wave,json,numpy as np
SR=44100
w=wave.open('../ir_hram.wav'); ir=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2)/32768
def dekod(f,t):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-af',# фонът: afftdn (шумът ~−60 dB между думите), тишината в краищата — махната, 30 ms плавно влизане
        f'aresample={SR},afftdn=nr=24:nf=-50:tn=1,silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,afade=t=in:d=0.03,rubberband=tempo={t}:pitch={PITCH}:formant=preserved','-ac','1','-f','s16le','-'],capture_output=True,check=True)
    return np.frombuffer(r.stdout,'<i2').astype(float)/32768
def conv(x,h):
    n=1<<int(np.ceil(np.log2(len(x)+len(h)))); return np.fft.irfft(np.fft.rfft(x,n)*np.fft.rfft(h,n),n)[:len(x)+len(h)]
rms=lambda a:np.sqrt((a**2).mean())
# 02.01 09:35 — _t09 (0.35), _t08, _t09_r08 (0.7), _r13 (1.1), _r20 (1.7); автора: „много силна — намали я двойно, по 2 варианта“
# 09:37 — _t09_r035, _t09_r055; автора: „наполовина от първия вариант на реверберация“ (вид 2, 0.35)
# 09:38 — _t09_r018, _t09_r025; автора: „занижи леко pitch-а“ → −1 полутон (0.9439, тембърът — запазен)
# 09:40 — _t09_r018_p1, _t09_r025_p1; автора: „намали шума на фона … и още реверберацията (още наполовина)“
# 09:42 — _t09_r009_p1_d, _t09_r0125_p1_d; автора: вид 1 „супер“, но опашката — двойно по-бързо
VID={'_t09_r009_p1_d2':(0.9,0.0875)}
OPASHKA=0.5   # дял от естествената опашка след последната дума
PITCH=0.9439
KRAI={}
for n in json.load(open('tekst.json')):
    for suf,(t,k) in VID.items():
        x=dekod(f'{n}.mp3',t)
        wet=np.stack([conv(x,ir[:,c]) for c in range(2)],1)
        wet*=k*rms(x)/rms(wet[:len(x)])
        y=wet.copy(); y[:len(x)]+=x[:,None]*0.9
        # краят — до −60 dB от върха, после кратко заглъхване
        e=np.abs(y).max(1); lim=e.max()*1e-3; end=int(np.nonzero(e>lim)[0][-1])+1
        # опашката след последната дума — OPASHKA от естествената, със заглъхване (квадрат) до нула
        kx=int(np.nonzero(np.abs(x)>np.abs(x).max()*1e-2)[0][-1])+1
        end=kx+int((end-kx)*OPASHKA); y=y[:end]; fo=end-kx
        y[kx:]*=(np.linspace(1,0,fo)**2)[:,None]
        y/=max(1,np.abs(y).max()/0.95)
        KRAI[f'{n}{suf}']=round(kx/SR,3)          # краят на последната дума (s) — за вграждането
        np.save(f'{n}{suf}.npy',y.astype(np.float32))
        subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','2','-i','-','-b:a','160k',f'{n}{suf}.mp3'],
                       input=(y*32767).astype('<i2').tobytes(),check=True)
        print(n,suf,round(len(x)/SR,1),'→',round(len(y)/SR,1),'s')

json.dump(KRAI,open('krai.json','w'),indent=1)
