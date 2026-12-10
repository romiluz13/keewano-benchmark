-- E6 what came right before each purchase: nearest earlier event among Scene Loaded, Button Click (add_to_cart / checkout_start / other), Session Start, Purchase Timestamp
partial = { view = 0, atc = 0, chk = 0, other_click = 0, session_start = 0, purchase = 0, none = 0 }
output = {}
local VIEW = kdb.resolve_event_id("Scene Loaded")
local BTN = kdb.resolve_event_id("Button Click")
local PUR = kdb.resolve_event_id("Purchase Timestamp")
local SES = kdb.resolve_event_id("Session Start")
local ATC = kdb.resolve_event_data("add_to_cart")
local CHK = kdb.resolve_event_data("checkout_start")
function process_user(user, events)
  local p = events:find_next(0, PUR, events.count)
  while p < events.count do
    local found = false
    local j = p - 1
    while j >= 0 and not found do
      local ev = events[j]
      if ev.id == VIEW then partial.view = partial.view + 1 found = true
      elseif ev.id == BTN then
        if ev.data == ATC then partial.atc = partial.atc + 1
        elseif ev.data == CHK then partial.chk = partial.chk + 1
        else partial.other_click = partial.other_click + 1 end
        found = true
      elseif ev.id == SES then partial.session_start = partial.session_start + 1 found = true
      elseif ev.id == PUR then partial.purchase = partial.purchase + 1 found = true end
      j = j - 1
    end
    if not found then partial.none = partial.none + 1 end
    p = events:find_next(p + 1, PUR, events.count)
  end
end
function reduce(partials)
  local o = { view = 0, atc = 0, chk = 0, other_click = 0, session_start = 0, purchase = 0, none = 0 }
  for _, p in ipairs(partials) do
    o.view = o.view + p.view o.atc = o.atc + p.atc o.chk = o.chk + p.chk o.other_click = o.other_click + p.other_click
    o.session_start = o.session_start + p.session_start o.purchase = o.purchase + p.purchase o.none = o.none + p.none
  end
  output.view = o.view output.add_to_cart = o.atc output.checkout_start = o.chk output.other_click = o.other_click
  output.session_start = o.session_start output.purchase = o.purchase output.none = o.none
end
