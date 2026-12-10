# What to build with KeewanoDB: ranked by what I could measure

Basis: a free-plan project with 8,003 users and 865,045 events, 20 benchmark queries, 13 web-analytics probes, and the public docs. Vendor claims are labeled as claims. Date: 2026-12-06.

## Ranking

| Rank | Use case | Fit | Evidence (mine unless a link is given) |
|---|---|---|---|
| 1 | Per-user journeys: funnels, sequences, sessions | Strong | Funnel (E1), sequence (E3) and day-7 retention (E2) written in Keewano Lua returned results identical to ClickHouse. Lua reads each user's events in order, which SQL cannot phrase (https://docs.keewano.com/lua-scripting/guide). |
| 2 | Product KPI dashboards: users, retention, engagement | Good, with a data-mapping catch | The prebuilt KPI report returned new users that matched (8,003). Its revenue showed $7.16 against $1,156,717.98 in my purchase events, so revenue must be sent the way the report expects (cause not verified). |
| 3 | Agent-facing analytics over MCP | Promising, untested on the headline claim | A live MCP endpoint with SQL, Lua and report tools answered in about 0.3 s round trip, with engine stats in every response. The vendor's 84% fewer LLM tokens is a claim (https://siliconangle.com/2026/09/15/startup-keewano-launches-agent-focused-database-and-pulls-in-12m-in-funding/) that I could not test without a model API key. |
| 4 | Web analytics in the style of Umami | Partial | 11 of 13 query shapes ran. Joins and contains-filters on high-cardinality columns failed. See the dashboard demo. |
| 5 | Ad-hoc multi-table analytics, text search | No fit measured | No JOIN ("unexpected trailing input but found 'JOIN'"), LIKE capped, no window functions per the SQL reference (https://docs.keewano.com/sql-query-studio/reference). |

## Where ClickHouse is the better answer today

At 0.8M events, ClickHouse on a 2 vCPU sandbox was faster on all 16 scored queries (2.8 to 40 ms against Keewano's 36 to 55 ms engine wall time). Keewano's pitch is therefore not raw scan speed at small scale. It is the per-user event model, ordered queries in Lua, and an agent-ready interface. Its large-scale claim (250M events in under 0.5 s) is the vendor's, not tested here.

## Message that the evidence supports

"Ask ordered, per-user questions in Lua or from an agent over MCP, and get the same answer a general-purpose column store gives you." That sentence is backed by E1, E2 and E3. I would not claim speed leadership, revenue-report plug-and-play, or token savings until each is measured.

## Content ideas that follow from the findings (DevRel and GTM)

1. "From SQL console to Lua funnel in 10 minutes", using E1.
2. "Eight pitfalls when loading events into Keewano" (quickstart).
3. "Keewano or ClickHouse? A decision table", using the ranking above.
4. An open benchmark kit others can re-run (queries, scripts, scoring rule declared first).
5. A webinar demo: an agent answering questions through MCP with latency and response size shown on screen.

Sources: https://www.keewano.com/overview, https://docs.keewano.com/, https://venturebeat.com/data/every-user-device-and-agent-gets-its-own-table-in-keewanodb-and-queries-never-join-across-them
