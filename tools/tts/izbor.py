"""Помощник (22.12.2026): python3 izbor.py <db-файл> <книга> <част> [дума:индекс:бележка ...] — сваля, пренася, добавя избори, пише set-файл."""
import json,sys,subprocess,accent as A
F,book,part=sys.argv[1:4]; add=[a.split(':',2) for a in sys.argv[4:]]
print(subprocess.run([sys.executable,'apply_izbori.py',book,F],capture_output=True,text=True).stdout.strip().splitlines()[-3:])
r=subprocess.run([sys.executable,'remap_izbori.py',book,F,'/tmp/claude-1000/s/636397629503/scratchpad/ops.json'],capture_output=True,text=True); print(r.stdout.strip()[-200:])
docs=[json.loads(l[l.find('{'):]) for l in open(F) if '{' in l]
d0=[x for x in docs if x.get('id')==part][0]
om={}
for o in json.load(open('/tmp/claude-1000/s/636397629503/scratchpad/ops.json')):
  if o.get('path','').endswith('/'+part) or o.get('id')==part: om=o['data']['m']
m=dict(d0['data']['m'])
for k,v in om.items():
  if isinstance(v,dict) and v.get('__delete__'): m.pop(k,None)
  else: m[k]=v
iz=json.load(open(f'work/{book}_izbori.json'))
blocks=[b['text'] for c in json.load(open(f'work/{book}_marked.json')) if c['file'].endswith('_'+part) for b in c['blocks']]
for w,i,src in add:
  i=int(i); assert w[i] in 'аъоуеиюяэы', (w,i)
  hits=[(t,s) for t in blocks for s in [m_.start() for m_ in A.WORD.finditer(t) if m_.group(0)==w]]
  assert len(hits)==1,(w,len(hits))
  t,s=hits[0]; k=f'{A.bid_of(t)}_{s}'
  e={"at":"2026-12-22T07:00:00.000Z","ds":-1,"k":1,"raw":-1,"to":i,"w":w,"src":src}
  iz[k]=e; m[k]=e; print('+',k,w)
json.dump(iz,open(f'work/{book}_izbori.json','w'),ensure_ascii=False,indent=1)
json.dump({**d0['data'],'m':m},open(f'work/db_{part}_set.json','w'),ensure_ascii=False)
print('v',d0['version'],'m',len(m))
