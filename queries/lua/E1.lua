-- E1 funnel: Scene Loaded > Button Click(add_to_cart) > Button Click(checkout_start) > Purchase Timestamp, each step within 3600 s of the first
partial = { l0 = 0, l1 = 0, l2 = 0, l3 = 0, l4 = 0 }
output = {}
local VIEW = kdb.resolve_event_id("Scene Loaded")
local BTN = kdb.resolve_event_id("Button Click")
local PUR = kdb.resolve_event_id("Purchase Timestamp")
local ATC = kdb.resolve_event_data("add_to_cart")
local CHK = kdb.resolve_event_data("checkout_start")
function process_user(user, events)
  local best = 0
  local s = events:find_next(0, VIEW, events.count)
  while s < events.count and best < 4 do
    local t0 = events[s].timestamp
    local lvl = 1
    local j = events:find_next_data(s + 1, BTN, ATC, events.count)
    if j < events.count and events[j].timestamp - t0 <= 3600 then
      lvl = 2
      j = events:find_next_data(j + 1, BTN, CHK, events.count)
      if j < events.count and events[j].timestamp - t0 <= 3600 then
        lvl = 3
        j = events:find_next(j + 1, PUR, events.count)
        if j < events.count and events[j].timestamp - t0 <= 3600 then lvl = 4 end
      end
    end
    if lvl > best then best = lvl end
    s = events:find_next(s + 1, VIEW, events.count)
  end
  if best == 0 then partial.l0 = partial.l0 + 1
  elseif best == 1 then partial.l1 = partial.l1 + 1
  elseif best == 2 then partial.l2 = partial.l2 + 1
  elseif best == 3 then partial.l3 = partial.l3 + 1
  else partial.l4 = partial.l4 + 1 end
end
function reduce(partials)
  local a, b, c, d, e = 0, 0, 0, 0, 0
  for _, p in ipairs(partials) do a = a + p.l0 b = b + p.l1 c = c + p.l2 d = d + p.l3 e = e + p.l4 end
  output.level0 = a output.level1 = b output.level2 = c output.level3 = d output.level4 = e
end
