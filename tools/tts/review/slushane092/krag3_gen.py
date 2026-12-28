# Трети кръг на кръпките на 092: 154 и 97 по коментарите от втория кръг (ПЛАЩА СЕ — изрична молба „Пробвай…“, 28.12.2026)
import json,os,sys
sys.path.insert(0,'/home/mypc/orthodox_calendar/tools/tts')
from pathlib import Path
exec(open(Path(__file__).resolve().parent/'krag2_gen.py').read().split('R={}')[0])   # gen, lepi, txt, old, kr
R={}
s=sent[154][205:].strip().replace('ако́ не сто́ри','ако́ не благоволи'+G+', да сто́ри')
p=gen(154,'narrator_slovo',s)
R[154]={'':lepi(p,old(154),txt(p),'Но гуспо́т не благоволи́ да ми откри́е досега́, – осве́н ако́ не сто́ри това́ днес чрез те́бе, свети́ о́тче!','kr3_154')}
R[97]={}
for v,w in (('A','ръ-би'+G+'те,'),('B','ва́шите раби́,')):
    p=gen(97,'narrator_slovo',f'ще донесе́те ща́стие на нас, {w} ще обси́пете с благодея́нията си нужда́ещите се,')
    q=lepi(p,kr['97'],w,'ра-би́те,',f'kr3_97{v}a')
    R[97][v]=lepi(old(97),q,'вси́чки на́ши наде́жди са излъ́гани.','вси́чки на̀ши наде́жди са излъ́гани.',f'kr3_97{v}')
json.dump(R,open(D/'krag3_rez.json','w'),ensure_ascii=False,indent=1)
print('кредити сега:',E.remaining(k))
