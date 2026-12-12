#!/usr/bin/env python3
"""FROZEN scorer oracle for N1-N4. DO NOT RUN before both sides submit.
Restricted stream = types clicks/carts/orders only (system-event pinning)."""
import json, collections
sess = collections.defaultdict(list)
for line in open(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', 'data', 'pilot_slice.tsv')):
    sid, ts, ty = line.split('\t')
    sess[int(sid)].append((int(ts), ty.strip()))
G = {}
# N1
n_gap = 0; bf = af = nc = 0
for ev in sess.values():
    gaps = [(ev[i+1][0]-ev[i][0], i) for i in range(len(ev)-1)]
    big = [g for g in gaps if g[0] >= 1200]
    if not big: continue
    n_gap += 1
    lg_i = max(gaps, key=lambda g: g[0])[1]
    carts = [i for i, (_, t) in enumerate(ev) if t == 'carts']
    if not carts: nc += 1
    elif lg_i < carts[0]: bf += 1
    elif lg_i >= carts[-1]: af += 1
    else: af += 1  # largest gap between carts counts as after_last_cart? pinned: classify middle as after_last_cart
G['N1'] = {'users_with_gap': n_gap, 'largest_gap': {'before_first_cart': bf, 'after_last_cart': af, 'no_cart': nc}}
# N2
sc = ex = ob = 0
for ev in sess.values():
    carts = [(i, ts) for i, (ts, t) in enumerate(ev) if t == 'carts']
    if len(carts) < 2: continue
    (i1, t1), (i2, t2) = carts[0], carts[1]
    if t1 == t2: ex += 1; continue
    sc += 1
    if any(t == 'orders' and t1 < ts < t2 for ts, t in ev): ob += 1
G['N2'] = {'scored': sc, 'excluded': ex, 'order_between': ob}
# N3
hist = collections.Counter(); ex = 0
for ev in sess.values():
    if not any(t == 'clicks' for _, t in ev): continue
    tss = [ts for ts, _ in ev]
    if len(tss) != len(set(tss)): ex += 1; continue
    best = cur = 0
    for _, t in ev:
        cur = cur + 1 if t == 'clicks' else 0
        best = max(best, cur)
    hist['1-2' if best <= 2 else '3-5' if best <= 5 else '6-10' if best <= 10 else '11+'] += 1
G['N3'] = dict(hist); G['N3']['excluded'] = ex
# N4
hist = collections.Counter(); ex = 0
for ev in sess.values():
    carts = [i for i, (_, t) in enumerate(ev) if t == 'carts']
    if not carts: continue
    fc_ts = ev[carts[0]][0]; f0 = ev[0][0]
    if sum(1 for ts, _ in ev if ts == fc_ts) > 1 or sum(1 for ts, _ in ev if ts == f0) > 1:
        ex += 1; continue
    d = fc_ts - f0
    hist['lt300' if d < 300 else '300-899' if d < 900 else '900-3599' if d < 3600 else 'ge3600'] += 1
G['N4'] = dict(hist); G['N4']['excluded'] = ex
json.dump(G, open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'oracle_trial_gold.json'), 'w'), indent=1)
print(json.dumps(G))
