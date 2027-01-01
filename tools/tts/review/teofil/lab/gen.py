# Калина: проби на триковете за ударение (безплатно, Azure). Изход: review/teofil/lab/
import sys,time,html,json,subprocess,requests
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
import azure_life as A
P=A.P; key,region=P.creds(); D='/home/mypc/orthodox_calendar/tools/tts/review/teofil/lab'
def ssml(inner):
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="bg-BG">'
            f'<voice name="{P.VOICES["Kalina"]}"><prosody rate="-12%">{inner}</prosody></voice></speak>')
def synth(doc):
    for t in range(5):
        r=requests.post(f'https://{region}.tts.speech.microsoft.com/cognitiveservices/v1',headers={'Ocp-Apim-Subscription-Key':key,'Content-Type':'application/ssml+xml','X-Microsoft-OutputFormat':'raw-24khz-16bit-mono-pcm','User-Agent':'orthodox-calendar-tts'},data=doc.encode(),timeout=60)
        if r.status_code==200: return r.content
        if r.status_code==429: time.sleep(15*(t+1)); continue
        return None
W=json.load(open(f'{D}/varianti.json'))
out=[]
for wi,w in enumerate(W):
    for vi,(label,x) in enumerate(w['v']):
        inner=w['ramka'].replace('{X}', x if x.startswith('<') else html.escape(x,quote=False))
        pcm=synth(ssml(inner)); fn=f'w{wi}_{vi}.mp3'
        if pcm:
            subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar','24000','-ac','1','-i','-','-b:a','96k',f'{D}/{fn}'],input=A.trim(pcm),check=True)
        out.append({'w':wi,'v':vi,'label':label,'x':x,'f':fn if pcm else None}); print(wi,vi,label,'ok' if pcm else 'ОТКАЗ',flush=True)
        time.sleep(4)
json.dump(out,open(f'{D}/rez.json','w'),ensure_ascii=False,indent=1)
