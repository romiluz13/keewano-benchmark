partial = {}
output = {}

local function new_a()
    return { scored = 0, excluded = 0, order_between = 0 }
end

local function new_b()
    return { ["1-2"] = 0, ["3-5"] = 0, ["6-10"] = 0,
             ["11+"] = 0, excluded = 0 }
end

partial.A = new_a()
partial.B = new_b()

function process_user(user, events)
    local uid = "" .. user.id
    if #uid ~= 7 or uid < "1000001" or uid > "1000200" then
        return
    end

    local a, b = partial.A, partial.B
    local first_cart, first_eligible_order, prev_ts
    local second_cart_seen, has_tie = false, false
    local run, longest = 0, 0

    for i = 0, events.count - 1 do
        local ev = events[i]
        local id, ts = ev.id, ev.timestamp

        if prev_ts == ts then has_tie = true end
        prev_ts = ts
        if id == 16 then
            run = run + 1
            if run > longest then longest = run end
        else
            run = 0
        end

        if not second_cart_seen then
            if id == 20 then
                if first_cart == nil then
                    first_cart = ts
                else
                    second_cart_seen = true
                    if ts == first_cart then
                        a.excluded = a.excluded + 1
                    elseif ts > first_cart then
                        a.scored = a.scored + 1
                        if first_eligible_order ~= nil and first_eligible_order < ts then
                            a.order_between = a.order_between + 1
                        end
                    end
                end
            elseif id == 35 and first_cart ~= nil and ts > first_cart
                   and first_eligible_order == nil then
                first_eligible_order = ts
            end
        end
    end

    if longest == 0 then return end
    local bucket
    if has_tie then
        bucket = "excluded"
    elseif longest <= 2 then
        bucket = "1-2"
    elseif longest <= 5 then
        bucket = "3-5"
    elseif longest <= 10 then
        bucket = "6-10"
    else
        bucket = "11+"
    end
    b[bucket] = b[bucket] + 1
end

function reduce(partials)
    local a, b = new_a(), new_b()
    for _, p in pairs(partials) do
        for k, v in pairs(p.A) do a[k] = a[k] + v end
        for k, v in pairs(p.B) do b[k] = b[k] + v end
    end
    output.A = a
    output.B = b
end
