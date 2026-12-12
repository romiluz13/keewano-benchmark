#!/usr/bin/env python3
"""Deterministic small pilot-slice generator. Consumes ONLY otto_aggregates.json
(coarse aggregate distributions; no record-level OTTO data). Independent seed and
config from the full replay. IDs are UINT64 strings 1000001-1000200: disjoint from
the five smoke users (1-5) and from the full-replay range (1-9500).
Sanitized: contains no tokens, no real identifiers, no personal data.
Reproduces pilot_slice.tsv sha256 62629d72f439a1c93dd2b36192605f1e64940a5be1027ad47fe67cd9f5279107
byte-identically (python3, random.Random(5151))."""
import json, random, collections, datetime as dt, hashlib
AGG = json.load(open('otto_aggregates.json'))
SEED = 5151; N = 200; ID_BASE = 1000000
EPOCH = int(dt.datetime(2027,1,1).timestamp())
def weighted(d):
    ks = sorted(int(k) for k in d); return ks, [d[str(k)] for k in ks]
len_k, len_w = weighted(AGG['len_buckets']); gap_k, gap_w = weighted(AGG['gap_buckets_sec'])
first_k = list(AGG['first_type']); first_w = [AGG['first_type'][k] for k in first_k]
TRANS = {k: (list(v), list(v.values())) for k, v in AGG['transitions'].items()}
P_GAP0 = 0.23; RATE = AGG['cart_then_order'] / AGG['cart_sessions']
LB_LO = {2:2,3:3,5:4,8:6,13:9,21:14,34:22,55:35,89:56,144:90,233:145,377:234,500:378}
GB_LO = {2:2,5:3,10:6,30:11,60:31,300:61,900:301,3600:901,10800:3601,10801:10801}
rng = random.Random(SEED)
rows = []
for sid in range(1, N+1):
    b = rng.choices(len_k, weights=len_w)[0]; n = rng.randint(LB_LO[b], b)
    t = 0; et = rng.choices(first_k, weights=first_w)[0]; prev = None; ev = []
    for i in range(n):
        if i > 0:
            ks, ws = TRANS.get(prev, TRANS['clicks']); et = rng.choices(ks, weights=ws)[0]
            g = rng.choices(gap_k, weights=gap_w)[0]
            if g == 1: t += 0 if rng.random() < P_GAP0 else 1
            else: t += rng.randint(GB_LO[g], g if g != 10801 else 10800+3600)
        ev.append([EPOCH + t, et]); prev = et
    carts = [i for i, e in enumerate(ev) if e[1] == 'carts']
    if carts:
        conv = any(e[1] == 'orders' for e in ev[carts[0]:])
        if rng.random() < RATE and not conv:
            ev.insert(carts[-1]+1, [ev[carts[-1]][0] + rng.randint(30, 900), 'orders'])
        elif not (rng.random() < RATE) and conv:
            pass  # superseded by the deterministic second pass below
    for ts, ty in ev: rows.append((ID_BASE + sid, ts, ty))
# deterministic conversion enforcement (second pass)
by = collections.defaultdict(list)
for r in rows: by[r[0]].append(r)
out = []
for sid in sorted(by):
    evs = by[sid]
    carts = [i for i, e in enumerate(evs) if e[2] == 'carts']
    if carts:
        converting = any(e[2] == 'orders' for e in evs[carts[0]:])
        want = rng.random() < RATE
        if want and not converting:
            s, t, _ = evs[carts[-1]]; evs.insert(carts[-1]+1, (s, t + rng.randint(30, 900), 'orders'))
        elif not want and converting:
            cut = evs[carts[0]][1]; evs = [e for e in evs if not (e[2] == 'orders' and e[1] >= cut)]
    out.extend(evs)
with open('pilot_slice.tsv', 'w') as f:
    for s, t, ty in out: f.write(f'{s}\t{t}\t{ty}\n')
h = hashlib.sha256(open('pilot_slice.tsv','rb').read()).hexdigest()
print('pilot_slice.tsv sha256', h)

