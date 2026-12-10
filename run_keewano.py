"""Run the query set on KeewanoDB through its MCP endpoint. Records engine-side wallMs/cpuMs (kdbStats) and client round trip.
usage: run_keewano.py OUT.json [RUNS]"""
import json, sys, statistics as st
sys.path.insert(0, '.')
import kw_mcp as k
SQL = json.load(open('queries/keewano_sql.json'))
LUA = {i: open(f'queries/lua/{i}.lua').read() for i in ('E1', 'E2', 'E3', 'E6')}
out_path = sys.argv[1]; runs = int(sys.argv[2]) if len(sys.argv) > 2 else 5
res = []
def run(id_, kind, text):
    rs = []; payload = None
    for _ in range(runs):
        d, w = (k.sql(text, 10000) if kind == 'sql' else k.lua(text))
        r = d['result']
        if r.get('isError'):
            return {'id': id_, 'kind': kind, 'status': 'error', 'error': r['content'][0]['text'][:300]}
        sc = r['structuredContent']
        stats = sc.get('kdbStats', {})
        rs.append({'engine_wall_ms': stats.get('wallMs'), 'cpu_ms': stats.get('cpuMs'), 'client_ms': round(w, 1)})
        payload = sc.get('rows') if kind == 'sql' else sc.get('result')
    return {'id': id_, 'kind': kind, 'status': 'ok', 'runs': rs,
            'engine_wall_median_ms': st.median(x['engine_wall_ms'] for x in rs),
            'cpu_median_ms': st.median(x['cpu_ms'] for x in rs),
            'client_median_ms': st.median(x['client_ms'] for x in rs), 'result': payload, 'text': text}
for i in sorted(SQL, key=lambda s: (s[0], int(''.join(c for c in s if c.isdigit())), s)):
    r = run(i, 'sql', SQL[i]); res.append(r); print(i, r.get('engine_wall_median_ms'), r.get('cpu_median_ms'), r.get('client_median_ms'), r.get('error', ''), flush=True)
for i, t in LUA.items():
    r = run(i, 'lua', t); res.append(r); print(i, r.get('engine_wall_median_ms'), r.get('cpu_median_ms'), r.get('client_median_ms'), r.get('error', ''), flush=True)
json.dump(res, open(out_path, 'w'), indent=1)
