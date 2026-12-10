-- Deterministic synthetic event dataset. Same seed => same data. Parameters: {users}, {sessions}
-- One row per event. Funnel per session: session_start -> view* -> add_to_cart -> checkout_start -> purchase
DROP TABLE IF EXISTS events;
CREATE TABLE events
(
  user_id UInt64, ts DateTime, event_type LowCardinality(String), session_id UInt64,
  country LowCardinality(String), platform LowCardinality(String), item_id UInt32, revenue_cents UInt32
) ENGINE = MergeTree ORDER BY (user_id, ts);

INSERT INTO events
WITH
  {users:UInt64} AS U,
  s AS (
    SELECT number AS session_id,
      1 + toUInt64(floor(U * pow(rand_u, 2.2))) AS user_id,                       -- skewed activity per user
      toDateTime('2026-01-01 00:00:00') + toUInt32(cityHash64(number, 2) % (90*86400)) AS start_ts,
      cityHash64(number, 3) % 1000 / 1000 AS r_view, cityHash64(number, 4) % 1000 / 1000 AS r_cart,
      cityHash64(number, 5) % 1000 / 1000 AS r_chk,  cityHash64(number, 6) % 1000 / 1000 AS r_buy,
      1 + toUInt8(cityHash64(number, 7) % 6) AS n_views
    FROM (SELECT number, cityHash64(number, 1) % 1000000 / 1000000 AS rand_u FROM numbers({sessions:UInt64}))
  )
SELECT user_id, start_ts + (idx - 1) * 20 AS ts, et AS event_type, session_id,
  ['US','IL','DE','BR','IN','GB','FR','JP','CA','MX'][1 + cityHash64(user_id, 11) % 10] AS country,
  ['ios','android','web'][1 + cityHash64(user_id, 12) % 3] AS platform,
  toUInt32(cityHash64(session_id, idx) % 5000) AS item_id,
  if(et = 'purchase', toUInt32(500 + cityHash64(session_id, 9) % 9500), 0) AS revenue_cents
FROM
(
  SELECT *, arrayConcat(['session_start'], arrayMap(x -> 'view', range(n_views)),
     if(r_cart < 0.35, ['add_to_cart'], []),
     if(r_cart < 0.35 AND r_chk < 0.6, ['checkout_start'], []),
     if(r_cart < 0.35 AND r_chk < 0.6 AND r_buy < 0.7, ['purchase'], [])) AS evs
  FROM s
)
ARRAY JOIN evs AS et, arrayEnumerate(evs) AS idx
WHERE 1
SETTINGS max_threads = 2;
