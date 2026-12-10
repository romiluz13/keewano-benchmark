"""umami-on-keewano: Umami-shaped stats functions backed by Keewano (SQL and Lua over MCP).
Each function mirrors the intent of a query file in https://github.com/umami-software/umami (src/queries/sql). Not a drop-in swap."""
import sys, json
sys.path.insert(0, '..')
import kw_mcp as k
VISITS_LUA = open('visits.lua').read()
def _sql(q, n=1000):
    d, w = k.sql(q, n); r = d['result']
    if r.get('isError'): raise RuntimeError(r['content'][0]['text'][:200])
    sc = r['structuredContent']; return sc['rows'], sc['kdbStats']['wallMs'], sc['kdbStats']['cpuMs']
def _lua(s):
    d, w = k.lua(s); r = d['result']
    if r.get('isError'): raise RuntimeError(r['content'][0]['text'][:200])
    sc = r['structuredContent']; return sc['result']['result'] if 'result' in sc['result'] else sc['result'], sc['kdbStats']['wallMs'], sc['kdbStats']['cpuMs']
PANELS = {
 'active_visitors': ('getActiveVisitors.ts', 'sql', "SELECT count(DISTINCT user_id) AS visitors FROM events WHERE event_datetime >= '2026-03-31 21:00:00'"),
 'date_range': ('getWebsiteDateRange.ts', 'sql', 'SELECT min(event_datetime) AS s, max(event_datetime) AS e FROM events'),
 'pageviews_visitors': ('getWebsiteStats.ts (pageviews, visitors)', 'sql', 'SELECT count("Scene Loaded") AS pageviews, count(DISTINCT user_id) AS visitors FROM events'),
 'visits_bounces_time': ('getWebsiteStats.ts (visits, bounces, totaltime)', 'lua', VISITS_LUA),
 'top_pages': ('getPageviewMetrics (top pages)', 'sql', 'SELECT "Scene Loaded" AS x, count("Scene Loaded") AS y FROM events GROUP BY x ORDER BY y DESC LIMIT 8'),
 'top_events': ('events/getEventMetrics.ts', 'sql', 'SELECT "Button Click" AS x, count("Button Click") AS y FROM events GROUP BY x ORDER BY y DESC LIMIT 5'),
 'by_platform': ('getSessionMetrics (device/os breakdown)', 'sql', 'SELECT "Platform" AS x, count(DISTINCT user_id) AS y FROM events GROUP BY x ORDER BY y DESC'),
 'series_day': ('getWebsiteEventStats (day series)', 'sql', "SELECT date_trunc('day', event_datetime) AS t, count(\"Scene Loaded\") AS y FROM events GROUP BY t ORDER BY t LIMIT 200"),
}
def run_all():
    out = {}
    for key, (src, kind, q) in PANELS.items():
        try:
            if kind == 'sql': rows, wall, cpu = _sql(q, 500)
            else: rows, wall, cpu = _lua(q)
            out[key] = {'umami': src, 'kind': kind, 'query': q, 'ok': True, 'rows': rows, 'wall_ms': wall, 'cpu_ms': cpu}
        except Exception as e:
            out[key] = {'umami': src, 'kind': kind, 'query': q, 'ok': False, 'error': str(e)}
    return out
if __name__ == '__main__':
    r = run_all(); json.dump(r, open('panels.json', 'w'), indent=1)
    for k_, v in r.items(): print(k_, v['ok'], v.get('wall_ms'), str(v.get('rows') or v.get('error'))[:90])
