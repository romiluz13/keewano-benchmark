#!/usr/bin/env python3
"""Run the frozen query set against a ClickHouse HTTP server; time = server-side elapsed (X-ClickHouse-Summary), not process start.
Usage: run_clickhouse.py OUT.json [RUNS] [URL]"""
import json, sys, time, hashlib, urllib.request
out = sys.argv[1]; runs = int(sys.argv[2]) if len(sys.argv) > 2 else 5; url = sys.argv[3] if len(sys.argv) > 3 else 'http://127.0.0.1:8123/'
qs = json.load(open('queries/queries.json')); res = []
def run(sql):
    r = urllib.request.Request(url + '?default_format=TSV&use_query_cache=0', sql.encode())
    resp = urllib.request.urlopen(r); body = resp.read().decode()
    el = int(json.loads(resp.headers['X-ClickHouse-Summary'])['elapsed_ns']) / 1e6
    return body, el
for q in qs:
    times = []; body = ''
    try:
        for i in range(runs): body, el = run(q['ch']); times.append(el)
    except Exception as e: body = 'ERROR ' + str(e); times = times or [float('nan')]
    res.append({'id': q['id'], 'suite': q['suite'], 'q': q['q'], 'times_ms': times, 'first_ms': times[0], 'median_ms': sorted(times)[len(times)//2],
                'result_hash': hashlib.sha256(body.encode()).hexdigest()[:12], 'result': body[:2000]})
    print(q['id'], round(res[-1]['median_ms'], 1), 'ms', body[:60].replace('\n', ' | '))
json.dump(res, open(out, 'w'), indent=1)
