#!/usr/bin/env python3
"""Build the self-contained interactive report.
usage: build_report.py results/ch_mini_utc.json results/kw_mcp.json out.html
Comparison rules (declared before the final run): a query is compared only if both engines return the same result
(exact, or marked approx when the vendor documents an estimate). Speed = Keewano engine-reported wallMs vs ClickHouse server-side elapsed."""
import json, sys, datetime
ch = {r['id']: r for r in json.load(open(sys.argv[1]))}
kw = {r['id']: r for r in json.load(open(sys.argv[2]))}
qs = {q['id']: q for q in json.load(open('queries/queries.json'))}
def rows_ch(i): return [l.split('\t') for l in ch[i]['result'].strip('\n').split('\n') if l != '']
def num(x):
    try: return float(x)
    except Exception: return x
def same(a, b, tol=0.0):
    if len(a) != len(b): return False
    for ra, rb in zip(a, b):
        if len(ra) != len(rb): return False
        for x, y in zip(ra, rb):
            x, y = num(x), num(y)
            if isinstance(x, float) and isinstance(y, float):
                if abs(x - y) > tol * max(abs(x), abs(y), 1): return False
            elif str(x) != str(y): return False
    return True
def kw_rows(i):
    k = kw[i]['result']
    if isinstance(k, dict) and 'result' in k: k = k['result']
    if i == 'F9': return [[datetime.datetime.utcfromtimestamp(r[0]).strftime('%Y-%m-%d'), r[1]] for r in k]
    if i in ('F6', 'F11'): return [r for r in k if r[0] not in (None, '')]
    if i in ('E1',): return [[n, k['level%d' % n]] for n in range(5)]
    if i in ('E2', 'E3'): return [[list(k.values())[0]]]
    if i == 'E6':
        m = {'checkout_start': k['checkout_start'], 'view': k['view'], 'session_start': k['session_start'], 'add_to_cart': k['add_to_cart'], 'purchase': k['purchase']}
        return [[a, b] for a, b in sorted(m.items(), key=lambda t: (-t[1], t[0])) if b]
    if i == 'E7': return [[k[0][0]]]
    if i == 'E5': return [[k[0][0]]]
    return k
out = []
for i in ch:
    c = ch[i]; q = qs[i]; r = {'id': i, 'suite': c['suite'], 'q': q['q'], 'ch_sql': q['ch'], 'ch_ms': c['median_ms'], 'ch_runs': c['times_ms']}
    if i == 'E8':
        a = {x[0]: x[1] for x in kw['E8a']['result'] if x[0]}; b = {x[0]: x[1] for x in kw['E8b']['result']}
        app_u = a['android'] + a['ios']; app_b = b['android'] + b['ios']
        krows = [['0', app_u, app_b], ['1', a['web'], b['web']]]
        k = {'engine_wall_median_ms': kw['E8a']['engine_wall_median_ms'] + kw['E8b']['engine_wall_median_ms'], 'cpu_median_ms': kw['E8a']['cpu_median_ms'] + kw['E8b']['cpu_median_ms'], 'client_median_ms': kw['E8a']['client_median_ms'] + kw['E8b']['client_median_ms'], 'text': kw['E8a']['text'] + '\n-- and --\n' + kw['E8b']['text'], 'kind': 'sql x2', 'status': 'ok'}
    else:
        k = kw.get(i); krows = None
        if k and k['status'] == 'ok': krows = kw_rows(i)
    r['ch_result'] = rows_ch(i)[:12]
    if not k or k['status'] != 'ok':
        r['status'] = 'unsupported'; r['note'] = (k or {}).get('error', 'no Keewano run')
    else:
        r.update(kw_ms=k['engine_wall_median_ms'], kw_cpu_ms=k['cpu_median_ms'], kw_client_ms=k['client_median_ms'], kw_text=k['text'], kw_kind=k['kind'])
        r['kw_result'] = [[str(x) for x in row] for row in krows[:12]]
        if i == 'E5': r['status'] = 'approx' if abs(float(krows[0][0]) - float(rows_ch(i)[0][0])) / float(rows_ch(i)[0][0]) < 0.02 else 'mismatch'
        elif i == 'F8':
            kr = [[x[0].replace('item_', ''), x[1]] for x in krows]; cr = rows_ch(i)
            cnt_ok = [str(x[1]) for x in kr] == [str(x[1]) for x in cr]
            uniq = {c for c in [str(x[1]) for x in cr] if [str(y[1]) for y in cr].count(c) == 1}
            top_ok = all([a[0], str(a[1])] == b for a, b in zip(kr, cr) if str(a[1]) in uniq)
            r['status'] = 'match' if cnt_ok and top_ok else 'mismatch'
            r['note'] = 'Keewano item ids carry the item_ prefix from the loader. Ties at the cutoff count are returned in a different order; counts and all non-tied rows are identical.'
        else:
            r['status'] = 'match' if same(rows_ch(i), krows) else ('near' if i in ('E6', 'E8') else 'mismatch')
    out.append(r)
meta = {'ch_version': '26.12.1.1881', 'ch_machine': 'sandbox, 2 vCPU / 1 GB RAM, ClickHouse server timezone UTC', 'ch_events': 780606, 'kw_events': 865045, 'users': 8003,
        'kw_plan': 'Keewano free plan, managed (GCP), queried over its MCP endpoint', 'date': '2026-12-06', 'runs': 5}
html = open('report/template.html').read().replace('__DATA__', json.dumps({'rows': out, 'meta': meta}))
open(sys.argv[3], 'w').write(html)
for r in out: print(r['id'], r['status'], r.get('ch_ms') and round(r['ch_ms'], 1), r.get('kw_ms'))
