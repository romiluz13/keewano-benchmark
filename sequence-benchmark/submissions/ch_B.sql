WITH
    restricted AS (
        SELECT session, ts, pos, type
        FROM otto_slice_pos
        WHERE type IN ('clicks','carts','orders')
    ),
    session_stats AS (
        SELECT session, uniqExact(ts) < count() AS has_tie
        FROM restricted
        GROUP BY session
        HAVING countIf(type = 'clicks') > 0
    ),
    click_islands AS (
        SELECT session,
               toInt64(pos) - toInt64(row_number() OVER (PARTITION BY session ORDER BY pos)) AS island
        FROM restricted
        WHERE type = 'clicks'
    ),
    runs AS (
        SELECT session, island, count() AS run_length
        FROM click_islands
        GROUP BY session, island
    ),
    longest_runs AS (
        SELECT session, max(run_length) AS longest
        FROM runs
        GROUP BY session
    ),
    histogram AS (
        SELECT [
            tuple('1-2',  countIf(s.has_tie = 0 AND r.longest BETWEEN 1 AND 2)),
            tuple('3-5',  countIf(s.has_tie = 0 AND r.longest BETWEEN 3 AND 5)),
            tuple('6-10', countIf(s.has_tie = 0 AND r.longest BETWEEN 6 AND 10)),
            tuple('11+',  countIf(s.has_tie = 0 AND r.longest >= 11)),
            tuple('excluded', countIf(s.has_tie = 1))
        ] AS counts
        FROM session_stats AS s
        INNER JOIN longest_runs AS r ON s.session = r.session
    )
SELECT tupleElement(entry, 1) AS bucket, tupleElement(entry, 2) AS n
FROM histogram
ARRAY JOIN counts AS entry;