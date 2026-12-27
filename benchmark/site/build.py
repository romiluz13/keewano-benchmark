#!/usr/bin/env python3
"""Build the deployable homepage from the committed measurement CSV. No network."""
from pathlib import Path
from collections import Counter
import csv,json
site=Path(__file__).resolve().parent
benchmark=site.parent
csv_text=(benchmark/'comparison.csv').read_text()
rows=list(csv.DictReader(csv_text.splitlines()))
registry=json.loads((benchmark/'engines.json').read_text()); engines=registry['engines']
keys=lambda r:(r['scale_rows'],r['technology'],r['clients'],r['family'])
assert len(set(map(keys,rows)))==len(rows)
assert set(r['technology'] for r in rows)=={e['display'] for e in engines}
assert all(r['status'] in registry['cell_states'] for r in rows)
assert all(None not in r and None not in r.values() for r in rows)
assert all(len(row)==len(rows[0]) for row in rows)
assert Counter((r['technology'] for r in rows)).most_common()[-1][1]==40
for r in rows:
    if r['status']=='NOT_RUN': assert all(r[k]=='' for k in ('attempted','exact','errors','p99_ms','correct_qps_mixed_only'))
    if r['status']=='COMPLETE': assert r['planned']==r['attempted']
    if r['p99_ms']: assert 0<=float(r['p50_ms'])<=float(r['p95_ms'])<=float(r['p99_ms'])<=float(r['max_ms'])
    for k in ('verified_server_process_rss_peak_bytes','verified_server_process_cpu_delta_seconds','verified_server_process_read_bytes','verified_server_process_write_bytes'):
        if r[k]: assert float(r[k])>=0
raw=json.dumps({'rows':rows,'engines':engines,'csv':csv_text},ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
template=(site/'index.template.html').read_text(); assert template.count('@BENCHMARK_DATA@')==1
(site/'index.html').write_text(template.replace('@BENCHMARK_DATA@',raw))
print(len(rows),'comparison rows rendered')
