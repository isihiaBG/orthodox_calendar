#!/usr/bin/env python3
"""Ударенията от речника на телефона → accents.txt (ElevenLabs).

Взима САМО полето „| ударение: X“ от assets/speech/phone_accents.txt
(„тире“ и свой изговор не са ударения — те са за гласа на телефона).

Не се добавя дума, която:
  - вече е в accents.txt (той е с предимство; различните се показват);
  - е ДВУЗНАЧНА в общия речник (work/stress_dict.tsv) — „свЕта“/„светА“,
    „дАде“/„дадЕ“: решава се по смисъла (модела) или като израз (автора, 12.11);
  - е с две ударения или с условие („| главна“, „преди:“…);
  - съвпада с единственото ударение в общия речник (не трябва).

    python3 phone_to_accents.py            # само отчет
    python3 phone_to_accents.py --write    # и добавя в accents.txt

⚠⚠ НЕ ПУСКАЙ --write БЕЗ ИЗРИЧНА МОЛБА (автора, 30.11.2026): речникът е
верен; поправката на автора по слушане е за КОНКРЕТНИЯ абзац — различното
ударение е друга форма на думата (глагол/съществително). Такава поправка
отива в eleven.INSERT_FIX с контекст, само в беседите, които той е слушал.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHONE = HERE.parents[1] / 'assets/speech/phone_accents.txt'
ACCENTS = HERE / 'accents.txt'
DICT = HERE / 'work/stress_dict.tsv'
VOWELS = 'аеиоуъюяѝ'


def idx(w):
    caps = [i for i, c in enumerate(w) if c.isupper() and c.lower() in VOWELS]
    if len(caps) == 2 and caps[0] == 0:
        caps = caps[1:]
    return caps[0] if len(caps) == 1 else None


def main():
    write = '--write' in sys.argv
    acc = {}
    for line in ACCENTS.read_text().splitlines():
        line = line.split('#', 1)[0].strip()
        if line and len(line.split()) == 1:
            acc[line.lower()] = idx(line)
    dic = {}
    for line in DICT.read_text().splitlines():
        w, vs = line.split('\t')
        dic[w] = {v.index('`') - 1 for v in vs.split('|')}

    add, same_acc, diff_acc, amb, two, cond, redundant = {}, [], [], [], [], [], 0
    for line in PHONE.read_text().splitlines():
        if line.startswith('#') or 'ударение:' not in line:
            continue
        m = re.search(r'ударение:\s*(\S+)', line)
        x = m.group(1)
        rest = line.split('ударение:', 1)[1]
        if re.search(r'\|\s*(главна|малка|преди:|след:)', rest):
            cond.append(line)
            continue
        head = line.split(' | ')[0]
        key = head.split(' = ')[0] if ' = ' in head else re.sub(r' (тире|двойна|латинска)$', '', head)
        if ' ' in key.strip():
            continue                              # израз, не дума
        # ⚠ Начинът („бЕсовски тире“) не е част от ключа — до 30.11.2026 тези
        # редове се пропускаха като изрази и ударенията им не стигаха до тук.
        w, i = x.lower(), idx(x)
        if i is None:
            two.append(x)
            continue
        if w in acc:
            (same_acc if acc[w] == i else diff_acc).append((x, acc[w]))
            continue
        if w in add:
            if add[w] != i:
                amb.append(f'{x} (в речника на телефона с две ударения)')
            continue
        d = dic.get(w)
        if d and len(d) > 1:
            amb.append(f'{x}  (общият речник: ' + ', '.join(
                w[:j] + w[j].upper() + w[j + 1:] for j in sorted(d)) + ')')
            continue
        if d and d == {i}:
            redundant += 1
            continue
        add[w] = i

    print(f'нови за accents.txt: {len(add)}')
    print(f'вече в accents.txt, същото: {len(same_acc)}; излишни (общият речник казва същото): {redundant}')
    print(f'\n≠ различно от accents.txt ({len(diff_acc)}) — не се пипа, решава авторът:')
    for x, j in diff_acc:
        w = x.lower()
        print(f'   телефон {x}  /  accents.txt {w[:j] + w[j].upper() + w[j+1:]}')
    print(f'\nдвузначни — НЕ се добавят ({len(amb)}):')
    for a in amb:
        print('   ', a)
    print(f'\nс две ударения — пропуснати ({len(two)}): ' + ', '.join(two))
    print(f'с условие — пропуснати ({len(cond)})')
    if write and add:
        lines = [f'\n# {len(add)} ударения от речника на телефона (тестовия режим, автора), ' + __import__('datetime').date.today().strftime('%d.%m.%Y')]
        lines += [w[:i] + w[i].upper() + w[i + 1:] for w, i in add.items()]
        with ACCENTS.open('a') as f:
            f.write('\n'.join(lines) + '\n')
        print(f'\nдобавени в accents.txt: {len(add)}')


main()
