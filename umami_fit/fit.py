"""Probe: can Keewano SQL/Lua express the shapes of Umami's analytics queries? Each probe is derived from a named Umami query file
(src/queries/sql/*.ts, MIT license, https://github.com/umami-software/umami). Results are recorded as returned, errors verbatim."""
import json, sys
sys.path.insert(0, '.')
import kw_mcp as k
P = [
 ('getActiveVisitors', 'count(distinct session_id) where created_at >= now-5min', 'sql',
  "SELECT count(DISTINCT user_id) AS visitors FROM events WHERE event_datetime >= '2026-03-31 21:00:00'"),
 ('getWebsiteDateRange', 'min/max created_at', 'sql', "SELECT min(event_datetime) AS s, max(event_datetime) AS e FROM events"),
 ('getWebsiteStats.pageviews+visitors', 'sum of page events, count distinct session', 'sql',
  'SELECT count("Scene Loaded") AS pageviews, count(DISTINCT user_id) AS visitors FROM events'),
 ('getEventMetrics', 'group by x order by y desc limit', 'sql',
  'SELECT "Button Click" AS x, count("Button Click") AS y FROM events GROUP BY x ORDER BY y DESC LIMIT 5'),
 ('getEventMetrics.offset', 'same with OFFSET', 'sql',
  'SELECT "Button Click" AS x, count("Button Click") AS y FROM events GROUP BY x ORDER BY y DESC LIMIT 2 OFFSET 1'),
 ('getWebsiteEventStats.series_day', 'time series by day', 'sql',
  "SELECT date_trunc('day', event_datetime) AS t, count(\"Scene Loaded\") AS y FROM events GROUP BY t ORDER BY t LIMIT 3"),
 ('getWebsiteEventStats.series_hour', 'time series by hour', 'sql',
  "SELECT date_trunc('hour', event_datetime) AS t, count(\"Scene Loaded\") AS y FROM events GROUP BY t ORDER BY t LIMIT 3"),
 ('filter: not equals', 'filter != value', 'sql',
  "SELECT count(\"Scene Loaded\") AS y FROM events WHERE \"Platform\" <> 'web'"),
 ('filter: contains', 'filter LIKE %v%', 'sql',
  "SELECT count(\"Scene Loaded\") AS y FROM events WHERE \"Scene Loaded\" LIKE 'item_1%'"),
 ('filter: OR across columns', 'where a = x or b = y', 'sql',
  "SELECT count(\"Scene Loaded\") AS y FROM events WHERE \"Platform\" = 'web' OR \"System Language\" = 'US'"),
 ('getWebsiteStats.bounces', 'per-visit grouping with having count=1', 'sql',
  'SELECT count(*) AS visits_with_one_view FROM (SELECT user_id, "Scene Loaded" AS v FROM events GROUP BY user_id, v HAVING count("Scene Loaded") = 1)'),
 ('join session table', 'getValues/sessions join', 'sql',
  'SELECT count(*) FROM events a JOIN events b ON a.user_id = b.user_id'),
]
LUA_VISITS = '''partial = { visits = 0, bounces = 0, totaltime = 0 }
output = {}
local VIEW = kdb.resolve_event_id("Scene Loaded")
function process_user(user, events)
  local s = 0
  while s < events.count do
    local e = events:find_next_gap_in_time(s + 1, 1800, events.count)
    local v = events:find_next(s, VIEW, e)
    local n = 0
    local first = 0
    local last = 0
    while v < e do
      n = n + 1
      if n == 1 then first = events[v].timestamp end
      last = events[v].timestamp
      v = events:find_next(v + 1, VIEW, e)
    end
    if n > 0 then
      partial.visits = partial.visits + 1
      if n == 1 then partial.bounces = partial.bounces + 1 end
      partial.totaltime = partial.totaltime + (last - first)
    end
    s = e
  end
end
function reduce(partials)
  local a, b, c = 0, 0, 0
  for _, p in ipairs(partials) do a = a + p.visits b = b + p.bounces c = c + p.totaltime end
  output.visits = a output.bounces = b output.totaltime = c
end
'''
P.append(('getWebsiteStats.visits+bounces+totaltime', 'visit = 30 min gap session; bounce = 1 pageview; totaltime', 'lua', LUA_VISITS))
res = []
for name, shape, kind, q in P:
    d, w = (k.sql(q) if kind == 'sql' else k.lua(q))
    r = d['result']
    if r.get('isError'):
        item = {'probe': name, 'shape': shape, 'kind': kind, 'ok': False, 'error': r['content'][0]['text'][:300]}
    else:
        sc = r['structuredContent']
        item = {'probe': name, 'shape': shape, 'kind': kind, 'ok': True, 'result': (sc.get('rows') or sc.get('result')), 'engine_wall_ms': sc['kdbStats']['wallMs']}
    res.append(item); print(name, '->', 'OK' if item['ok'] else 'ERR', json.dumps(item.get('result') or item.get('error'))[:170])
json.dump(res, open('umami_fit/fit_results.json', 'w'), indent=1)
