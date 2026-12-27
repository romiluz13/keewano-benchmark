#!/usr/bin/env python3
"""Check a CSVWithNames ordered engine readback against the canonical byte hash."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--manifest',type=Path,required=True)
a=p.parse_args()
m=json.loads(a.manifest.read_text())
rows=csv.reader(sys.stdin)
header=next(rows)
assert header==['session','ts','pos','type'],header
d=hashlib.sha256(b'session,ts,pos,type\n')
n=0
old_sid=None
old_pos=None
sessions=0
for s,t,p,k in rows:
    sid,pos=int(s),int(p)
    assert s==str(sid) and p==str(pos) and t==str(int(t))
    assert k in {'clicks','carts','orders'}
    if old_sid==sid:
        assert pos==old_pos+1
    else:
        assert pos==0 and (old_sid is None or sid==old_sid+1)
        sessions+=1
    old_sid,old_pos=sid,pos
    d.update(f'{s},{t},{p},{k}\n'.encode('ascii'))
    n+=1
result={'rows':n,'sessions':sessions,'sha256':d.hexdigest()}
assert n==m['rows'] and sessions==m['sessions'] and result['sha256']==m['sha256'],result
print(json.dumps(result,sort_keys=True))
