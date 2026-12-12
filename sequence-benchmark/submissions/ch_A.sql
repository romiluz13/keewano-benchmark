WITH
    restricted AS (
        SELECT session, ts, pos, type
        FROM otto_slice_pos
        WHERE type IN ('clicks','carts','orders')
    ),
    cart_pairs AS (
        SELECT session, groupArraySorted(2)(tuple(pos, ts)) AS first_two
        FROM restricted
        WHERE type = 'carts'
        GROUP BY session
        HAVING count() >= 2
    ),
    cart_bounds AS (
        SELECT session,
               tupleElement(first_two[1], 2) AS first_ts,
               tupleElement(first_two[2], 2) AS second_ts
        FROM cart_pairs
    ),
    per_session AS (
        SELECT b.session, b.first_ts, b.second_ts,
               countIf(o.type = 'orders' AND o.ts > b.first_ts AND o.ts < b.second_ts) AS between_count
        FROM cart_bounds AS b
        LEFT ALL JOIN (SELECT session, ts, type FROM restricted WHERE type = 'orders') AS o
            ON b.session = o.session
        GROUP BY b.session, b.first_ts, b.second_ts
    )
SELECT countIf(second_ts > first_ts) AS scored,
       countIf(second_ts = first_ts) AS excluded,
       countIf(second_ts > first_ts AND between_count > 0) AS order_between
FROM per_session;