#!/usr/bin/env python3
"""Recalculate the oracle independently from the included logical fixture. No network."""
import csv
import hashlib
import json
from pathlib import Path
from collections import Counter, defaultdict

root = Path(__file__).resolve().parent
fixture = root / 'events.csv'
s = json.loads((root / 'results.json').read_text())
got_hash = hashlib.sha256(fixture.read_bytes()).hexdigest()
assert got_hash == s['fixture']['canonical_sha256']
by_session = defaultdict(list)
with fixture.open(newline='') as f:
    for item in csv.DictReader(f):
        t = item['type']
        assert t in {'clicks', 'carts', 'orders'}
        int(item['ts'])
        events = by_session[int(item['session'])]
        assert int(item['pos']) == len(events)
        events.append(t)
keys = sorted(by_session)
assert list(by_session) == keys == list(range(2_000_001, 2_000_201))
assert sum(len(x) for x in by_session.values()) == s['fixture']['events'] == 13_201

def event_counts(ids):
    c = Counter(t for k in ids for t in by_session[k])
    return [c['clicks'], c['carts'], c['orders']]

adjacent = cart_before_order = 0
for events in by_session.values():
    cart_positions = [i for i,t in enumerate(events) if t == 'carts']
    order_positions = [i for i,t in enumerate(events) if t == 'orders']
    adjacent += sum(i > 0 and events[i-1] == 'clicks' for i in cart_positions)
    cart_before_order += bool(cart_positions and order_positions and min(cart_positions) < max(order_positions))
stat = {'A_first_32':event_counts(keys[:32]),'B':event_counts(keys),'C':[adjacent],'D':[len(keys),cart_before_order]}
assert stat == s['cases']
for d in ('clickhouse', 'firebolt'):
    local = json.loads((root / d / 'result.json').read_text())
    assert local['results'] == s[d]['results'] == stat and local['exact'] == 4
    assert local['ordered_sha256'] == got_hash
if s['keewano']['readback_exact']:
    assert s['keewano']['readback_rows'] == 13_201 and s['keewano']['ordered_sha256'] == got_hash
if s['keewano']['tasks_exact']:
    assert s['keewano']['tasks_observed'] == stat and s['keewano']['readback_exact']
assert s['timed'] is False
print(f'{len(keys)} sessions, {s["fixture"]["events"]} events, SHA-256 {got_hash}')
print(json.dumps(stat, sort_keys=True))
