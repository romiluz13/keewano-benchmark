# Keewano and ClickHouse, measured query by query

An open, reproducible benchmark of [KeewanoDB](https://www.keewano.com/) and [ClickHouse](https://clickhouse.com/) on the same synthetic event dataset: 8,003 users, 20 queries declared before the final run, every win, loss and mismatch published.

Live interactive results site: **https://keewano-benchmark.rom-88f.workers.dev/**

![Hero of the results site](docs/hero.png)

![Scoreboard](docs/scoreboard.png)

## The result in four lines

- **ClickHouse was faster on 16 of 16 scored queries** (15 identical results plus 1 approximate, E5) at this scale (synthetic data, 8,003 users, about 0.8M events; a managed Keewano free plan against ClickHouse on a 2 vCPU / 1 GB sandbox, so different machines and each engine's own timer). Keewano won 0.
- **Keewano matched ClickHouse exactly** on the per-user funnel (E1), day-7 retention (E2) and event sequence (E3), which it runs in Lua.
- **4 queries are shown but not scored** because the two engines returned different results (revenue by country, and two near matches). The probable cause is measured but not proven; see below.
- **Not tested:** Keewano's 250M-events-in-0.5-s and "84% fewer LLM tokens" claims. This repo makes no claim about either.

## Scoreboard

Times are medians of 5 runs, in milliseconds. ClickHouse time is server-side elapsed. Keewano time is the engine-reported `wallMs` from its own stats. They are not one shared clock; Keewano CPU time and client round trip are in `site/dist/data.json`.

| ID | Suite | Query | ClickHouse ms | Keewano ms | Result | Faster |
|---|---|---|---:|---:|---|---|
| F1 | flat | Total view events | 4.8 | 36 | identical | ClickHouse 7.5x |
| F2 | flat | Total purchase events | 2.8 | 36 | identical | ClickHouse 13.0x |
| F3 | flat | Revenue sum and average per purchase | 4.0 | 36 | identical | ClickHouse 8.9x |
| F4 | flat | Distinct users | 3.4 | 36 | identical | ClickHouse 10.4x |
| F5 | flat | Click events per button (add_to_cart, checkout_start) | 3.4 | 41 | identical | ClickHouse 12.1x |
| F6 | flat | Revenue by country | 4.5 | 37 | results differ | not scored |
| F7 | flat | Distinct users per platform | 8.7 | 37 | identical | ClickHouse 4.2x |
| F8 | flat | Top 10 items by views | 12 | 55 | identical | ClickHouse 4.8x |
| F9 | flat | Daily view events in February | 11 | 37 | identical | ClickHouse 3.3x |
| F10 | flat | Top 10 users by view count | 7.5 | 38 | identical | ClickHouse 5.1x |
| F11 | flat | Revenue by platform and country (top 10) | 6.6 | 40 | results differ | not scored |
| F12 | flat | Average revenue_cents per purchase, by platform | 4.7 | 36 | identical | ClickHouse 7.6x |
| E1 | event | Funnel: view > add_to_cart > checkout_start > purchase within 1 hour per user | 31 | 51 | identical | ClickHouse 1.6x |
| E2 | event | Day-N retention: users first seen in Jan 2026 who return 7 days later | 18 | 41 | identical | ClickHouse 2.2x |
| E3 | event | Users who viewed then purchased within 30 minutes (sequence match) | 40 | 46 | identical | ClickHouse 1.2x |
| E4 | event | Views per user distribution (buckets of 100) | 13 | 41 | identical | ClickHouse 3.2x |
| E5 | event | Time from first session to first purchase (median seconds) for purchasers | 13 | 37 | approximate (documented estimate) | ClickHouse 2.8x |
| E6 | event | What did users do right before first purchase: event type before purchase, counts | 60 | 41 | 1 to 2 rows off | not scored |
| E7 | event | Churn proxy: users with no event in the last 30 days of data who had a purchase | 16 | 36 | identical | ClickHouse 2.3x |
| E8 | event | Cohort compare: purchase rate for web users vs app users | 15 | 77 | 1 to 2 rows off | not scored |

A query is scored only if both engines return the same answer (or the vendor documents the function as an estimate, marked approximate). That rule was written before the final run.

## What the data says

**Where ClickHouse wins.** Every scored query. Flat scans take 3 to 12 ms in ClickHouse and 36 to 55 ms in Keewano. The gap narrows on event-ordered queries (E1 to E3), where ClickHouse's `windowFunnel` and `sequenceMatch` are still faster but only 1.2x to 2.2x.

**Where Keewano holds up.** The per-user questions SQL engines find awkward (funnel, retention, sequence) ran in 21 to 38 lines of Lua and returned identical results. Keewano SQL itself has no joins, no `if()`, `LIKE` capped at 64 values, and percentiles only in an outer query. Details are in [`quickstart/QUICKSTART.md`](quickstart/QUICKSTART.md).

**Where the results differ.** Revenue by country (F6, F11) differs by about 1.4% in total. E6 is 1 event off and E8 is 2 users off.
- *Measured:* in Keewano, the System Language event is not the first event for 8,000 of 8,003 users (27,970 events come before it). Keewano's docs say a column value holds forward from the event that set it, so 7,576 view events and 317 purchases carry no country.
- *Not proven:* why the language event sorts after those events. My guess is timestamp ties. Treat it as a guess.

**The agent interface (measured on the live MCP endpoint).** 17 tools; 98,559 characters of tool definitions (about 24.6k tokens by a chars/4 estimate) against a roughly 0.5 KB ClickHouse schema; median answer 51 characters (max 560 over 21 queries); median round trip 296 ms (277 to 360). No model was run, so no token-savings or accuracy claim is made.

**Prebuilt KPI report.** New users matched (8,003). Revenue showed $7.16 against $1,156,717.98 in my purchase events. Cause unverified.

## What else is in the repo

| Path | What it is |
|---|---|
| `site/dist/` | The static results site (one HTML file plus `data.json`), no external requests |
| `umami_fit/` | A static snapshot (2026-12-06) of an Umami-style analytics dashboard; each panel came from a live Keewano query that day, the page does not query Keewano now. 11 of 13 query shapes ran; the two failures (a contains-filter, a join) are listed |
| `quickstart/` | Eight pitfalls from loading events and querying Keewano, with fixes |
| `gtm/WHAT_TO_BUILD.md` | Use cases ranked by what I could measure, and which fits developer relations versus go-to-market |

## Reproduce it

You need Python 3, the ClickHouse binary, and a free Keewano project. Nothing in this repo contains a token; you supply your own.

1. **Generate the data in ClickHouse** (server timezone must be UTC, Keewano stores UTC):
   ```bash
   TZ=UTC clickhouse-server &
   clickhouse-client --param_users=8000 --param_sessions=150000 --multiquery < sql/01_generate.sql
   ```
2. **Run the ClickHouse side:** `python3 run_clickhouse.py results/ch.json 5`
3. **Load the same events into a free Keewano project** with your project's SDK key in `sdk_key.txt`:
   `python3 load_keewano.py /path/to/clickhouse /path/to/clickhouse-data sdk_key.txt`
   This sends about 865k events. The free plan caps at about 1M events a month, so do not run it twice.
4. **Run the Keewano side.** Create a personal access token in Settings, save it as `kw_token.txt`, then:
   ```bash
   export KW_PROJECT_ID=<your project id>
   python3 run_keewano.py results/kw.json 5
   ```
5. **Score and build:** `python3 report/build_report.py results/ch.json results/kw.json /tmp/report.html && python3 site/build_site.py`

The frozen queries are in `queries/queries.json` (ClickHouse), `queries/keewano_sql.json` and `queries/lua/` (Keewano). Keewano SQL has no joins or window functions, so the query text cannot be identical; each Keewano query is written to return the same answer.

Notes for an exact repeat: the published results include four extra probe users from the earlier API tests (`sql/02_mirror_test_rows.sql` mirrors them in ClickHouse) and Keewano stores extra Session Start events, which is why its event count is higher (865,045 against 780,606). The reason for the full difference was not verified.

## Limits and what is unverified

- Small scale: about 0.8M events. Nothing here says how either product behaves at production scale.
- Different hardware: a managed Keewano free plan (Google Cloud, hardware not published) against ClickHouse 26.12.1.1881 on a documented small sandbox.
- Vendor claims (250M events in under 0.5 s, 84% fewer LLM tokens) are untested. Source: [SiliconANGLE, 2026-09-15](https://siliconangle.com/2026/09/15/startup-keewano-launches-agent-focused-database-and-pulls-in-12m-in-funding/).
- The F6/F11 cause and the KPI revenue gap are not proven.
- Free plan cap: about 1M events a month. 865,045 events were loaded into Keewano and nothing more.

## Disclaimer

This is an independent test, not an official Keewano or ClickHouse publication. It compares a managed Keewano free plan (KeewanoDB runs on Google Cloud; self-managed is planned for early 2027 per [VentureBeat, 2026-09-15](https://venturebeat.com/data/every-user-device-and-agent-gets-its-own-table-in-keewanodb-and-queries-never-join-across-them)) with ClickHouse 26.12.1.1881 on a documented small sandbox. The hardware is not the same, so these numbers do not show how either product performs at production scale. Timings use each engine's own reported time. Keewano's internal figures are vendor claims; only measurements in this repository are the author's. All data is synthetic. Measured 2026-12-06.
