# Четвърти кръг на 092: 154 със „напра́ви“ вместо „сто́ри“ (автора: „постоянно бърка ударението“, 28.12.2026; ПЛАЩА СЕ)
# 97 Б: остатъкът от „р“ (старото „ра-би́те“) е изрязан на ръка 7.34–7.46 с → kr4_97B (безплатно)
import json,os,sys
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
exec(open(Path(__file__).resolve().parent/'krag2_gen.py').read().split('R={}')[0])
R={}
s=sent[154][205:].strip().replace('ако́ не сто́ри','ако́ не благоволи'+G+', да напра́ви')
p=gen(154,'narrator_slovo',s)
R[154]={'':lepi(p,old(154),txt(p),'Но гуспо́т не благоволи́ да ми откри́е досега́, – осве́н ако́ не сто́ри това́ днес чрез те́бе, свети́ о́тче!','kr4_154')}
R[97]={'':'kr4_97B'}
json.dump(R,open(D/'krag4_rez.json','w'),ensure_ascii=False,indent=1)
print('кредити сега:',E.remaining(k))
