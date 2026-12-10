partial = { visits = 0, bounces = 0, totaltime = 0 }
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
