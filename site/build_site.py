#!/usr/bin/env python3
"""Build the static showcase site from the raw results. Run from the repo root:
   python3 report/build_report.py results/ch_mini_utc.json results/kw_mcp.json /tmp/report.html   (also prints the scoring)
   python3 site/build_site.py <repo-url>
The site is one static folder (site/dist). No server, no secrets, no external requests."""
import json, re, subprocess, sys, shutil, os
repo = sys.argv[1] if len(sys.argv) > 1 else ''  # public/private repo URL; omit until the repo exists
subprocess.run([sys.executable, 'report/build_report.py', 'results/ch_mini_utc.json', 'results/kw_mcp.json', '/tmp/_report.html'], check=True, stdout=subprocess.DEVNULL)
h = open('/tmp/_report.html').read()
data = json.loads(h[h.index('const D=') + 8:h.index(';const M=')])
os.makedirs('site/dist', exist_ok=True)
json.dump(data, open('site/dist/data.json', 'w'), indent=1)
m = data['meta']
t = open('site/template_site.html').read()
for k, v in {'__DATA__': json.dumps(data), '__REPO_LINK__': ('<a href="%s">Repository README</a>' % repo) if repo else '', '__CHV__': m['ch_version'], '__CHM__': m['ch_machine'],
             '__KWE__': format(m['kw_events'], ','), '__CHE__': format(m['ch_events'], ','), '__DATE__': m['date']}.items():
    t = t.replace(k, v)
open('site/dist/index.html', 'w').write(t)
shutil.copy('umami_fit/dashboard.html', 'site/dist/umami.html')
shutil.copy('quickstart/quickstart.html', 'site/dist/quickstart.html')
print('built site/dist')

# ---- README.md (generated so its table always matches data.json)
rows = data['rows']
def f(ms): return '%.1f' % ms if ms < 10 else '%d' % round(ms)
scored = [r for r in rows if r['status'] in ('match', 'approx')]
ch_w = sum(1 for r in scored if r['ch_ms'] < r['kw_ms']); kw_w = len(scored) - ch_w
lines = []
for r in rows:
    if r['status'] in ('match', 'approx'):
        x, c = r['kw_ms'], r['ch_ms']
        verdict = ('ClickHouse %.1fx' % (x / c)) if c < x else ('Keewano %.1fx' % (c / x))
        res = 'identical' if r['status'] == 'match' else 'approximate (documented estimate)'
    elif r['status'] == 'near': verdict, res = 'not scored', '1 to 2 rows off'
    elif r['status'] == 'mismatch': verdict, res = 'not scored', 'results differ'
    else: verdict, res = 'not scored', 'unsupported'
    lines.append('| %s | %s | %s | %s | %s | %s | %s |' % (r['id'], r['suite'], r['q'], f(r['ch_ms']), f(r['kw_ms']) if r.get('kw_ms') else 'n/a', res, verdict))
table = '\n'.join(lines)
readme = open('site/README.template.md').read()
for k, v in {'__TABLE__': table, '__CHW__': str(ch_w), '__KWW__': str(kw_w), '__NS__': str(len(rows) - len(scored)), '__NSC__': str(len(scored)),
             '__CHV__': m['ch_version'], '__KWE__': format(m['kw_events'], ','), '__CHE__': format(m['ch_events'], ','), '__DATE__': m['date']}.items():
    readme = readme.replace(k, v)
open('README.md', 'w').write(readme)
print('wrote README.md')
