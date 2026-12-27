-- https://docs.keewano.com/lua-scripting/guide#the-mental-model : four globals define map and reduce.
partial = {}
output = {}
partial.a_click = 0
partial.a_cart = 0
partial.a_order = 0
partial.b_click = 0
partial.b_cart = 0
partial.b_order = 0
partial.c = 0
partial.d_sessions = 0
partial.d_hits = 0
partial.outside = 0

-- https://docs.keewano.com/lua-scripting/reference#resolvers-and-output-markers : resolve exact custom names from read-only params.
local click = kdb.resolve_event_id(params.click)
local cart = kdb.resolve_event_id(params.cart)
local order = kdb.resolve_event_id(params.order)

-- https://docs.keewano.com/lua-scripting/reference#the-event-array-and-finders : read the ordered 0-based event stream.
-- https://docs.keewano.com/lua-scripting/reference#user-fields : user.id is stringified; project fixture supplies canonical UUIDs.
function process_user(user, events)
  local in_a = user.id >= params.first and user.id <= params.a_last
  local in_rung = user.id >= params.first and user.id <= params.last
  local nc, na, no, adjacent, prev = 0, 0, 0, 0, 0
  local saw_cart, hit = false, false
  for i = 0, events.count - 1 do
    local id = events[i].id
    if id == click then
      nc = nc + 1
      prev = 1
    elseif id == cart then
      na = na + 1
      if prev == 1 then adjacent = adjacent + 1 end
      saw_cart = true
      prev = 2
    elseif id == order then
      no = no + 1
      if saw_cart then hit = true end
      prev = 3
    end
  end
  if nc + na + no == 0 then return end
  if not in_rung then partial.outside = partial.outside + nc + na + no end
  if in_a then
    partial.a_click = partial.a_click + nc
    partial.a_cart = partial.a_cart + na
    partial.a_order = partial.a_order + no
  end
  partial.b_click = partial.b_click + nc
  partial.b_cart = partial.b_cart + na
  partial.b_order = partial.b_order + no
  partial.c = partial.c + adjacent
  partial.d_sessions = partial.d_sessions + 1
  if hit then partial.d_hits = partial.d_hits + 1 end
end

-- https://docs.keewano.com/lua-scripting/guide#the-mental-model : shard counters are inputs to reduce and output is JSON.
function reduce(partials)
  for _, group in ipairs(partials) do
    for key, n in pairs(group) do output[key] = (output[key] or 0) + n end
  end
end
