#!/usr/bin/env python3
import argparse, json, random
from pathlib import Path
p=argparse.ArgumentParser(); p.add_argument('step',choices=('ranges','finalize')); p.add_argument('--oracle',type=Path); a=p.parse_args()
root=Path(__file__).resolve().parent
manifest=json.loads((root.parent/'manifest-200m-verified.json').read_text()); shards=manifest['ordered_shards']; rng=random.Random(20261223)
low=shards[0]['first_session_id']; high=shards[-1]['last_session_id']; defs={}
for f,w in [('A',96),('C',1000)]:
    for i,s in enumerate(rng.sample(range(low,high-w+2),20)):
        defs[f'{f}{i:02}']={'family':f,'low':s,'high':s+w-1}
if a.step=='ranges':
    for k,v in defs.items(): print(k,v['low'],v['high'])
else:
    defs['B00']={'family':'B'}; defs['D00']={'family':'D'}
    cells={}
    for c in (1,2,4,8):
        parts={f:[k for k,v in sorted(defs.items()) if v['family']==f] for f in ('A','B','C','D')}
        r=[parts[f][i%len(parts[f])] for i in range(60) for f in ('A','B','C','D')]; rng.shuffle(r); cells[str(c)]=r
    answers={k:list(map(int,v)) for line in a.oracle.read_text().splitlines() for k,*v in [line.split()]}
    fixture=answers.pop('fixture'); assert fixture[:2]==[200_000_000,high-low+1]
    assert fixture[2:]==[manifest['counts'][k] for k in ('clicks','carts','orders')]
    answers['B00']=fixture[2:]; assert set(defs)==set(answers)
    for k,v in defs.items(): v['expected']=answers[k]
    print(json.dumps({'seed':20261223,'fixture':{'rows':fixture[0],'sessions':fixture[1],'ordered_sha256':manifest['ordered_shard_list_sha256']},
        'checks':sorted(defs),'warmup':['A00','B00','C00','D00']*2,'recovery':['A01','B00','C01','D00']*4,'concurrency':cells,'definitions':defs},indent=2,sort_keys=True))
