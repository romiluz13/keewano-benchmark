-- https://docs.keewano.com/lua-scripting/guide#the-mental-model : four globals define map and reduce.
partial = {}
output = {}

-- https://docs.keewano.com/lua-scripting/reference#resolvers-and-output-markers : resolve exact custom names from read-only params.
local click = kdb.resolve_event_id(params.click)
local cart = kdb.resolve_event_id(params.cart)
local order = kdb.resolve_event_id(params.order)

-- https://docs.keewano.com/lua-scripting/reference#the-event-array-and-finders : array has 0-based ordered entries with id/data/timestamp.
-- https://docs.keewano.com/lua-scripting/reference#user-fields : user.id is a stringified id.
function process_user(user, events)
  local seq = ""
  for i = 0, events.count - 1 do
    local ev = events[i]
    local label = 0
    if ev.id == click then label = 1 elseif ev.id == cart then label = 2 elseif ev.id == order then label = 3 end
    if label ~= 0 then seq = seq .. label .. ":" .. ev.data .. ":" .. ev.timestamp .. ";" end
  end
  if #seq > 0 then partial[user.id] = seq end
end

-- https://docs.keewano.com/lua-scripting/guide#the-mental-model : merge per-group partials into final JSON output.
function reduce(partials)
  for _, group in ipairs(partials) do
    for identity, seq in pairs(group) do output[identity] = seq end
  end
end
