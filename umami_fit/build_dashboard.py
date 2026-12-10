import json, html, datetime
P = json.load(open('panels.json')); F = json.load(open('fit_results.json'))
e = lambda s: html.escape(str(s))
def kp(key): return P[key]
pv, vis = kp('pageviews_visitors')['rows'][0]; vb = kp('visits_bounces_time')['rows']
dr = kp('date_range')['rows'][0]; d = lambda t: datetime.datetime.utcfromtimestamp(t).strftime('%Y-%m-%d')
series = kp('series_day')['rows']; mx = max(y for _, y in series)
W, H = 1000, 220; step = W / max(1, len(series) - 1)
pts = ' '.join(f'{i*step:.1f},{H-18-(y/mx)*(H-40):.1f}' for i, (_, y) in enumerate(series))
def bars(key, label):
    rows = kp(key)['rows']; m = max(y for _, y in rows)
    return ''.join(f'<div class="b"><span>{e(x)}</span><i style="width:{y/m*100:.0f}%"></i><b>{y:,}</b></div>' for x, y in rows)
def badge(p): return f'<span class="bd {"ok" if p["ok"] else "no"}">{"works" if p["ok"] else "does not work"}</span>'
panel_rows = ''.join(f'<tr><td>{e(v["umami"])}</td><td>{v["kind"].upper()}</td><td>{badge(v)}</td><td>{v.get("wall_ms","")} ms</td><td><code>{e(v["query"][:140].replace(chr(10)," "))}</code></td></tr>' for v in P.values())
fit_rows = ''.join(f'<tr><td>{e(f["probe"])}</td><td>{e(f["shape"])}</td><td>{badge(f)}</td><td>{e(f.get("error","")) or "returned a result"}</td></tr>' for f in F)
okc = sum(1 for f in F if f['ok'])
page = f'''<!doctype html><html><head><meta charset="utf-8"><title>Umami-shaped dashboard on KeewanoDB</title><style>
body{{margin:0;background:#0a0f1f;color:#e9edfa;font:15px/1.5 system-ui,sans-serif;padding:36px 6vw}}h1{{margin:0 0 6px}}h2{{margin-top:34px}}.sub{{color:#8f9bc2;max-width:900px}}
.k{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px;margin:20px 0}}.c{{background:#111933;border:1px solid #1d2850;border-radius:14px;padding:14px 16px}}.c b{{font-size:30px;display:block}}.c span{{color:#8f9bc2;font-size:12px}}
.g{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}@media(max-width:800px){{.g{{grid-template-columns:1fr}}}}
.b{{display:grid;grid-template-columns:110px 1fr 70px;gap:8px;align-items:center;margin:5px 0;font-size:13px}}.b i{{display:block;height:11px;background:#4cc9f0;border-radius:6px}}.b b{{text-align:right}}
table{{border-collapse:collapse;width:100%;font-size:12.5px}}td,th{{border-bottom:1px solid #243060;padding:6px 8px;text-align:left;vertical-align:top}}code{{color:#b9c4ee}}
.bd{{padding:2px 9px;border-radius:10px;font-size:12px}}.ok{{background:#12372a;color:#3ddc97}}.no{{background:#3a1b25;color:#ff6b81}}
svg{{width:100%;background:#0c1330;border-radius:12px}}.note{{border:1px solid #ff9f1c;background:#2a1f0a;color:#ffe0b3;border-radius:12px;padding:12px 16px;margin-top:30px}}
</style></head><body><h1>Umami-style dashboard on KeewanoDB</h1>
<div class="sub">STATIC SNAPSHOT taken 2026-12-06, not a live dashboard: every panel below came from a live Keewano query (SQL or Lua) over the benchmark dataset on that date, and this page does not query Keewano now. Shaped like a query file from the open-source Umami project (MIT). It is a feasibility demo, not a drop-in database swap. {okc} of {len(F)} probes ran; the failures are listed.</div>
<div class="k"><div class="c"><b>{pv:,}</b><span>pageviews (Scene Loaded events)</span></div><div class="c"><b>{vis:,}</b><span>unique visitors</span></div>
<div class="c"><b>{vb["visits"]:,}</b><span>visits (30-minute gap sessions, Lua)</span></div><div class="c"><b>{vb["bounces"]/vb["visits"]*100:.1f}%</b><span>bounce rate ({vb["bounces"]:,} one-view visits)</span></div>
<div class="c"><b>{vb["totaltime"]/vb["visits"]:.0f}s</b><span>average visit time between first and last view</span></div><div class="c"><b>{kp("active_visitors")["rows"][0][0]}</b><span>visitors in the last hour of the data (since 2026-03-31 21:00 UTC)</span></div></div>
<div class="sub">Data range {d(dr[0])} to {d(dr[1])} (UTC).</div>
<h2>Pageviews per day</h2><svg viewBox="0 0 {W} {H}"><polyline fill="none" stroke="#4cc9f0" stroke-width="2.5" points="{pts}"/><text x="6" y="16" fill="#8f9bc2" font-size="12">max {mx:,} per day</text></svg>
<div class="g"><div><h2>Top pages</h2>{bars("top_pages","")}</div><div><h2>Visitors by platform</h2>{bars("by_platform","")}</div></div>
<h2>Which Umami queries map to Keewano</h2><table><tr><th>Umami query</th><th>Language</th><th>Status</th><th>Engine time</th><th>Keewano query</th></tr>{panel_rows}</table>
<h2>Probes, including failures</h2><table><tr><th>Probe</th><th>Shape</th><th>Status</th><th>Result</th></tr>{fit_rows}</table>
<div class="note"><b>Caveats.</b> Data is the synthetic benchmark set, not real web traffic. "Pageview" means a Scene Loaded event. Visit and bounce definitions are mine (30-minute gap, one view) and were not checked against Umami's own numbers. A probe marked "works" means Keewano returned a result, not that it matches what Umami would show. Joins and contains-filters on high-cardinality columns failed. Keewano free plan, managed service; timings are engine-reported wallMs.</div></body></html>'''
open('dashboard.html', 'w').write(page); print('ok')
