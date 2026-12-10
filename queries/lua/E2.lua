-- E2 day-7 retention: users whose first event (UTC date) is before 2026-02-01 and who have an event exactly 7 UTC days after that first date
partial = { n = 0 }
output = {}
local CUTOFF = 1769904000
function process_user(user, events)
  if events.count == 0 then return end
  local first = events[0].timestamp
  if first >= CUTOFF then return end
  local day = math.floor(first / 86400)
  local target = day + 7
  for i = 0, events.count - 1 do
    if math.floor(events[i].timestamp / 86400) == target then
      partial.n = partial.n + 1
      return
    end
  end
end
function reduce(partials)
  local n = 0
  for _, p in ipairs(partials) do n = n + p.n end
  output.retained = n
end
