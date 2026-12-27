#!/usr/bin/env python3
"""Construct stress-v1 request lists and independent answers from the frozen logical CSV."""
import argparse
import bisect
from collections import Counter
import csv
import json
from pathlib import Path
import random
from hashlib import sha256
from itertools import groupby

PACES=(1,2,4,8)
SEED=20261223
KINDS=('clicks','carts','orders')
ORIGINAL='29f9e6ec16451ea5b43f881108fc935a6f6d59f68ab4bb416e01b17d1fe471e4'


def build(fixt,manifest):
    rng=random.Random(SEED)
    low,high=manifest['first_session_id'],manifest['last_session_id']
    defs={}
    for family,width in (('A',96),('C',1000)):
        for j,start in enumerate(rng.sample(range(low,high-width+2),20)):
            defs[f'{family}{j:02}']={'family':family,'low':start,'high':start+width-1}
    defs['B00']={'family':'B'}; defs['D00']={'family':'D'}
    rows=0; all_counts=Counter(); all_sessions=any_pair=0
    sums=[[0,0,0]]; adjacent=[0]
    with fixt.open(newline='') as raw:
        reader=csv.DictReader(raw); assert reader.fieldnames==['session','ts','pos','type']
        for key, items in groupby(reader,key=lambda row:row['session']):
            assert int(key)==low+all_sessions
            counts=Counter(); pos=0; prev=None; match=0; seen_cart=False; matched=False
            for row in items:
                k=row['type']; assert k in KINDS and int(row['pos'])==pos
                counts[k]+=1
                if k=='carts':
                    seen_cart=True
                    if prev=='clicks': match+=1
                if k=='orders' and seen_cart: matched=True
                prev=k; pos+=1
            rows+=pos; all_sessions+=1; any_pair+=matched
            sums.append([base+counts[k] for base,k in zip(sums[-1],KINDS)])
            adjacent.append(adjacent[-1]+match)
            all_counts.update(counts)
    assert rows==manifest['rows'] and all_sessions==manifest['sessions'] and dict(all_counts)==manifest['counts']
    for ident,info in defs.items():
        f=info['family']
        if f in ('A','C'):
            a,b=info['low']-low,info['high']-low+1
            expected=([y-x for x,y in zip(sums[a],sums[b])] if f=='A' else [adjacent[b]-adjacent[a]])
        elif f=='B': expected=[all_counts[k] for k in KINDS]
        else: expected=[all_sessions,any_pair]
        info['expected']=expected
    warmup=['A00','B00','C00','D00']*2
    checks=list(sorted(defs))
    plan={}
    for c in PACES:
        parts={f:[k for k,v in sorted(defs.items()) if v['family']==f] for f in ('A','B','C','D')}
        requests=[parts[f][i%len(parts[f])] for i in range(60) for f in ('A','B','C','D')]
        rng.shuffle(requests)
        plan[str(c)]=requests
    return {'seed':SEED,'fixture':manifest,'checks':checks,'warmup':warmup,'recovery':['A01','B00','C01','D00']*4,
            'concurrency':plan,'definitions':defs}


def sha_file(path):
    d=sha256()
    with path.open('rb') as b:
        while chunk:=b.read(1024*1024): d.update(chunk)
    return d.hexdigest()


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('fixture',type=Path); p.add_argument('manifest',type=Path); p.add_argument('out',type=Path)
    a=p.parse_args(); m=json.loads(a.manifest.read_text()); assert m['sha256']==ORIGINAL==sha_file(a.fixture)
    a.out.write_text(json.dumps(build(a.fixture,m),indent=2,sort_keys=True)+'\n')
    print(sha_file(a.out))
