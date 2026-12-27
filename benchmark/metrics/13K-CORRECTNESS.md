# Common correctness rung | 13,201 events, 200 sessions

This is an untimed preflight on the same canonical ordered fixture. It is not a stress cell or an engine ranking. The six-event Keewano transport probe is separate. Both initial ingest requests acknowledged all six; the first read after a 30-second wait returned no observed events. A later read returned all six in exact native order. The read times do not establish a visibility latency.

| Technology | Deployment | Canonical readback | Task result | Performance |
|---|---|---|---|---|
| ClickHouse | Isolated local | Match: 13,201 / 13,201 rows | 4 / 4 exact | Not timed |
| Firebolt Core | Isolated local | Match: 13,201 / 13,201 rows | 4 / 4 exact | Not timed |
| Keewano | Hosted service | Match: 13,201 / 13,201 rows | 4 / 4 exact | Not timed |

## Native hosted verification

The 13 ingest requests acknowledged all 13,201 fixture events, with no rejects or duplicates. Four fixed 50-session native readback jobs returned HTTP 200; the separate four-task composite also returned HTTP 200. These jobs began after a five-minute readiness wait. There was no retry. That wait is part of verification, not measured visibility latency.

## Independent outputs

| Case | Fixed scope | Exact expected result |
|---|---|---|
| A | First 32 logical sessions; counts of click, cart and order | 1,834 / 146 / 56 |
| B | All 200 sessions; counts of click, cart and order | 12,042 / 906 / 253 |
| C | All 200 sessions; immediate click-to-cart pairs | 809 |
| D | All 200 sessions; total sessions, and sessions with cart before order | 200 / 63 |

Verification orders within each logical session by canonical position. Keewano's documented JSON v2 ingestion uses separate typed transport events; the dedicated unsigned value retains canonical logical time and position. The native ordered array is checked before normalization or coalescing, and extra logical events are not allowed. The same composite task outputs are not separate latency measurements. See [ingest specification](https://api.keewano.com/event/ingress/v1/json/swagger/swagger-ui-init.js), [query API](https://docs.keewano.com/keewano-api/reference/queries) and [Lua reference](https://docs.keewano.com/lua-scripting/reference).

Source and exact ordered tuple SHA-256: `6dc88918ae11af73fe1eb47afaee7dd8a5804306d56fd38a5ed2781346138fb3`. This digest describes the common fixture; only a result explicitly marked Match verified it. The [canonical CSV, SQL, Lua, derived results and independent oracle](../common-qualification/) are included. Run `python3 benchmark/common-qualification/verify_common.py` from the repo root to verify the exact fixture, calculate the four outputs independently and reconcile the included summaries without credentials or network. That offline check does not replay hosted traffic. Public-intent files include no API keys, request/job IDs, account identifiers or project identifiers.
