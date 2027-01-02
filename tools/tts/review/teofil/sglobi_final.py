# Финалното сглобяване на „Повест за покаянието на Теофил“ (автора, 02.01.2027): записът на Калина
# (out/zhitia06/index_split_536.{mp3,json}) + началото, изгарянето и краят, както ги одобри на
# 01.01.2027 (ramka/, prehod/ — същите времена и сили), и НОВО: музиката леко се отдръпва под
# гласа (автора: „съвсем леко да затихва, когато върху нея се включва гласа, за да не се
# конкурират“) — sidechaincompress с гласа. Вопълът не се пипа.
# Вход: final/glas.{wav,json} (satana_vgradi.py). Изход: final/index_split_536.{mp3,json} (времената на изреченията — преизчислени).
# Пускане: python3 sglobi_final.py
import json,subprocess,os
D=os.path.dirname(os.path.abspath(__file__))
# Входът — записът на Калина със сатаната (satana_vgradi.py → final/glas.{wav,json}).
GW=os.path.join(D,'final','glas.wav'); j=json.load(open(os.path.join(D,'final','glas.json'))); S=j['sents']
def nam(t):
    r=[i for i,s in enumerate(S) if t in s['s']]; assert len(r)==1,(t,r); return r[0]
i0=nam('което Теофил и изпълнил пред всички'); i1=nam('Гледайки изгарянето'); iv=nam('И веднага лицето на Теофила')
assert i1==i0+1 and S[1]['s'].startswith('Памет') and S[-1]['s']=='Амин.'
# Началото: заглавието на 14 с, разказът на 28 с (от 6,2 с на записа — малко преди изр. 2).
ZAG=14.0; R0=6.2; RAZ=28.0; d1=RAZ-R0
# Изгарянето: както в sglobka_B — музиката 2 с преди края на изр. i0, вопълът +2,2 с,
# „Spring-Dawn“ +7 с, изр. i1 — 11,5 с след началото на музиката.
k0e=S[i0]['e']+d1; M=k0e-2.0; C=M+2.2; L=M+7.0; K1=M+11.5
R1=S[i1]['t']-0.2; d2=K1-S[i1]['t']
# Краят: Spring outro long — 1 с преди изр. iv; след „Амин“ се надига за 2,5 с; свършва на 118 с.
O=S[iv]['t']+d2-1.0; A=S[-1]['e']+d2-O; KRAJ=O+118.0
def ms(x): return int(round(x*1000))
su=lambda f:os.path.join(D,'suno',f)
fg=f'''
[0]aresample=44100,aformat=channel_layouts=stereo,asplit=3[r0][r1][r2];
[r0]atrim=0:5.6,asetpts=PTS-STARTPTS,adelay={ms(ZAG)}|{ms(ZAG)}[v0];
[r1]atrim={R0}:{S[i0]['e']+0.06:.3f},asetpts=PTS-STARTPTS,adelay={ms(RAZ)}|{ms(RAZ)}[v1];
[r2]atrim=start={R1:.3f},asetpts=PTS-STARTPTS,adelay={ms(R1+d2)}|{ms(R1+d2)}[v2];
[v0][v1][v2]amix=inputs=3:normalize=0:duration=longest,asplit=2[glas][sc0];
[sc0]apad=whole_dur={KRAJ:.2f}[sc];
[1]aresample=44100,aformat=channel_layouts=stereo,volume='if(lt(t,13.5),1,if(lt(t,14.2),1-0.45*(t-13.5)/0.7,if(lt(t,19.8),0.55,if(lt(t,20.8),0.55+0.35*(t-19.8),if(lt(t,27.4),0.9,if(lt(t,28.9),0.9-0.62*(t-27.4)/1.5,0.28))))))':eval=frame,afade=t=out:st=50:d=8.4[mi];
[2]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=1.8,volume=0.7,adelay={ms(M)}|{ms(M)}[m1];
[4]aresample=44100,aformat=channel_layouts=stereo,volume='if(lt(t,4.2),1,0.28)':eval=frame,adelay={ms(L)}|{ms(L)}[m2];
[5]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=4,volume='if(lt(t,{A:.2f}),0.28,if(lt(t,{A+2.5:.2f}),0.28+0.72*(t-{A:.2f})/2.5,1))':eval=frame,afade=t=out:st=112:d=6,adelay={ms(O)}|{ms(O)}[mo];
[mi][m1][m2][mo]amix=inputs=4:normalize=0:duration=longest[muz];
[muz][sc]sidechaincompress=threshold=0.02:ratio=2.5:attack=60:release=900:knee=4[muzd];
[3]aresample=44100,aformat=channel_layouts=stereo,volume=1.2,adelay={ms(C)}|{ms(C)}[c];
[glas][muzd][c]amix=inputs=3:normalize=0:duration=longest,atrim=0:{KRAJ:.2f},alimiter=limit=0.95[out]'''
cmd=['ffmpeg','-v','error','-y','-i',GW,'-i',su('Spring intro.mp3'),'-i',su('The Final Descent.mp3'),
     '-i',os.path.join(D,'glas','vopal_B_obr.wav'),'-i',su('Spring-Dawn Release.mp3'),'-i',su('Spring outro long.mp3'),
     '-filter_complex',fg,'-map','[out]','-b:a','160k',os.path.join(D,'final','index_split_536.mp3')]
subprocess.run(cmd,check=True)
# Времената на изреченията в сглобката.
def pom(i):
    return ZAG if i<2 else (d1 if i<=i0 else d2)
nj=dict(j); nj['sents']=[{**s,'t':round(s['t']+pom(i),3),'e':round(s['e']+pom(i),3)} for i,s in enumerate(S)]
dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',
      os.path.join(D,'final','index_split_536.mp3')],capture_output=True,text=True).stdout)
nj['duration']=round(dur,3)
json.dump(nj,open(os.path.join(D,'final','index_split_536.json'),'w'),ensure_ascii=False)
mm=lambda x:f'{int(x//60)}:{x%60:04.1f}'
print(f'готово: {mm(dur)}; изгарянето (музиката) от {mm(M)}; краят (музиката) от {mm(O)}; „Амин“ свършва в {mm(S[-1]["e"]+d2)}')
