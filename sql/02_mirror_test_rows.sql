-- Mirror of the ~20 test events sent to Keewano while probing its API (4 test users), so both engines hold identical data.
-- 990000: platform web + 5 scene views; 990001: platform web only; 990002: language JP only; 9999999 = the uuid test user (one 'view' button click, one purchase product without price).
INSERT INTO events (user_id, ts, event_type, session_id, country, platform, item_id, revenue_cents) VALUES
 (990000, toDateTime(1768307975), 'view', 99000001, '', 'web', 1555, 0),
 (990000, toDateTime(1768307995), 'view', 99000001, '', 'web', 3209, 0),
 (990000, toDateTime(1768308015), 'view', 99000001, '', 'web', 3223, 0),
 (990000, toDateTime(1768308035), 'view', 99000001, '', 'web', 4243, 0),
 (990000, toDateTime(1768308055), 'view', 99000001, '', 'web', 4431, 0),
 (990001, toDateTime(1768307955), 'test_dim', 99000002, '', 'web', 0, 0),
 (990002, toDateTime(1768307955), 'test_dim', 99000003, 'JP', '', 0, 0),
 (9999999, toDateTime(1767225620), 'test_dim', 99000004, '', '', 0, 0);
