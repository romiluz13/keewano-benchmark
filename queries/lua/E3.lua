-- E3 sequence: a Scene Loaded followed by a Purchase Timestamp within 1800 s
partial = { n = 0 }
output = {}
local VIEW = kdb.resolve_event_id("Scene Loaded")
local PUR = kdb.resolve_event_id("Purchase Timestamp")
function process_user(user, events)
  local s = events:find_next(0, VIEW, events.count)
  while s < events.count do
    local j = events:find_next(s + 1, PUR, events.count)
    if j < events.count and events[j].timestamp - events[s].timestamp <= 1800 then
      partial.n = partial.n + 1
      return
    end
    s = events:find_next(s + 1, VIEW, events.count)
  end
end
function reduce(partials)
  local n = 0
  for _, p in ipairs(partials) do n = n + p.n end
  output.users = n
end
