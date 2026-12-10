# KeewanoDB in 15 minutes: a tested quickstart with the pitfalls I hit

Everything below was run on a Keewano free plan on 2026-12-06 with a seeded dataset (8,003 users, 865,045 stored events). Scripts: `load_keewano.py`, `kw_mcp.py`, `run_keewano.py` in this repo. Where I could not verify a cause, I say so.

## 1. Send events (REST ingest)

One HTTPS call per batch, for one user. The shape I used (from `load_keewano.py`):

```
POST https://api.keewano.com/event/ingress/v1/json/in
header  k-token: <SDK API key of the project>
body    {"dataSessionId": "<uuid>", "batch": 1, "customEventsHash": 0, "userId": "42",
         "sdkVersion": "server/1.0",
         "events": [{"eventTypeId": 16, "timestamp": 1767225600, "data": "item_1757"}]}
```

A 202 means accepted. Event type ids come from the `keewano-sdk` Python package (version 2.0.0, `internal/events.py`): for example 3 Session Start, 16 Scene Loaded, 20 Button Click, 12 System Language.
Docs: https://docs.keewano.com/getting-started/connecting-to-keewano

## 2. Ask questions (three ways)

1. **SQL console** in the app. PostgreSQL syntax over one `events` table. Reference: https://docs.keewano.com/sql-query-studio/reference
2. **Lua** for ordered questions (funnels, sequences, sessions). Guide: https://docs.keewano.com/lua-scripting/guide
3. **MCP** from code or an agent. URL `https://api.keewano.com/mcp`, header `k-token: <personal access token>`, streamable HTTP. Docs: https://docs.keewano.com/analytics/mcp-for-agents.md

A call (`kw_mcp.py`) returns rows and engine stats, for example `kdbStats: {usersScanned: 8003, eventsProcessed: 865045, wallMs: 45, cpuMs: 4}`.

```
python3 -c "import kw_mcp as k; print(k.sql('SELECT count(\"Scene Loaded\") FROM events')[0])"
```

## 3. Eight pitfalls, each observed

| # | What happened | What to do | Evidence |
|---|---|---|---|
| 1 | Sending the built-in Country event (id 26) over REST was accepted 0 times, silently. | Send country as System Language (id 12). | My load log, `load_keewano.py` header comment. |
| 2 | Data is indexed after the 202. The SQL console showed 2,414 users while the load had finished. | Wait and re-count before benchmarking. | Console screenshot during the load. |
| 3 | Session Start counts are inflated: 158,086 stored vs 150,000 sent. | Do not compare session counts to your source. Cause not verified. | SQL count vs generator count. |
| 4 | The prebuilt KPI report (`get_kpi_report`) showed IAP revenue of $7.16, while my purchase price events sum to $1,156,717.98. New users matched (8,003). | Revenue appears in prebuilt reports only if sent through the revenue event the report reads. Cause not verified; check the docs for the revenue event before relying on KPI reports. | MCP call vs ClickHouse sum. |
| 5 | A column keeps its value from the event that set it until it changes, so `WHERE` selects stretches of a timeline, not users. Revenue by country differed 1.4% from my ClickHouse result. | Read the SQL guide section on timeline semantics. Measured: the language event is not first for 8,000 of 8,003 users (27,970 events precede it), and 7,576 view events plus 317 purchases carry no country. Every user has one language event and per-country user counts match ClickHouse. This is consistent with the forward-fill rule; I did not prove why the language event sorts late (same-second ties are my guess). | MCP tool description for `run_sql_query`; F6 and F11 results. |
| 6 | SQL limits: no joins ("unexpected trailing input but found 'JOIN'"), `LIKE` on a high-cardinality column fails ("LIKE matches too many values; narrow the pattern"), no `if()` ("unknown function 'if'"), percentiles only in the outer query, date literals must be strings. | Use Lua or reshape the query. | Exact error texts from the console and MCP. |
| 7 | The free plan cap reads "up to one million monthly events" in the app, while the pricing page says 3M events or 10,000 MAU. | Check your own plan page; I stayed under 1M. | https://www.keewano.com/pricing and the app. |
| 8 | One personal access token covers MCP. Docs say the same token is the Postgres password. The UI offered no read-only scope. | Treat it like a password and revoke it when done. | https://docs.keewano.com/analytics/mcp-for-agents.md |

## 4. What I measured (not a claim about production)

At 0.8M events on a free plan, engine-reported wall time was 36 to 77 ms for all 20 test queries. ClickHouse on a 2 vCPU sandbox was faster on all 16 scored queries. Full report: `report/report.html`. Keewano's own scale claims were not tested.
