# How to read this benchmark

**200M input parity** means every row in each of the 21 fixed ordered ranges matched the frozen canonical digest. It does not imply a completed stress run at that scale. **Authoring accuracy** means whether a locked first submission answered a specified question on the small exact pilot. It is neither a performance metric nor an engine capacity claim. **Stress** is a separate correctness-gated execution of fixed query workloads.

## Common correctness rung

[The 13,201-event exact preflight](metrics/13K-CORRECTNESS.md) uses 32 contiguous sessions for A and all 200 for C. B and D use the whole rung. The workload definitions below describe the large stress cells, whose input and timing evidence is separate. [Prospective common ladder](STRESS-LADDER.md).

## Stress workloads

| Code | Query | Scope |
|---|---|---|
| A | Exact counts for clicks, carts and orders | 96 contiguous sessions |
| B | Exact counts for clicks, carts and orders | Whole table |
| C | Count a click immediately followed by a cart within a session, ordered by logical event position | 1,000 contiguous sessions |
| D | Count every session and sessions where any cart comes before a later order | Whole table |

The four-family mix uses the same requests and order at each concurrency rung for both local engines. Event position, not timestamp, is the sequence key. Each local implementation is checked against an independent fixture-stream oracle, and answers returned in measured cells are checked again. `comparison.csv` reports per-family and mixed rows. Concurrency is closed-loop: a client dispatches a new request only once its previous result is checked. Mixed throughput measures the entire wall-clock cell, including client validation; per-family rows do not claim isolated throughput. Latency measures start through complete response body and excludes oracle check. Percentiles are nearest rank over exact responses, not errors or timed-out attempts. `p99_low_sample` is true below 200 exact responses; all 200M samples fall below that threshold.

`COMPLETE`: all planned requests were dispatched. `DEADLINE_CAPPED`: the preset dispatch window ended; sampled prefixes can differ in workload mix. `STOPPED`: the safety guard ended dispatch, and already in-flight results remain in the recorded counts. `NOT_DISPATCHED`: this family had no requests within an attempted cell. `NOT_RUN`: no timed cell exists; numeric result cells are blank, not zero. `attempted`, `exact`, `errors`, `timeouts` and failure types have their own denominators. Raw per-request status and timings (with provider IDs removed) are in [metrics](metrics/).

## Resource scope

RSS, CPU and disk process counters describe the attributed server process over the whole stage, not native query memory, engine scan bytes or cloud billing. ClickHouse's 10M process attribution was not established, so its process resource cells are blank. In the 200M ClickHouse rung the actual server process was identified, and the 1.2 GiB sampled guard stopped the 4-client stage. The 200M Firebolt query cells are blank as it failed one required preflight, not because timings were zero. The 10M serial post-pressure check was ordinary read recovery, not an outage or failover test. No cross-deployment dollar cost is available.

See the [10M run record](metrics/10M.md), [200M run record](metrics/200M.md), both frozen protocols under [10M](stress-v1/PROTOCOL.md) and [200M](stress-200m/PROTOCOL.md), and the [official documentation index](OFFICIAL-DOCS.md). The downloadable public-intent evidence preserves each supported observation without provider request IDs, credentials, internal paths from runtime metadata or private operator artifacts.

## Disclaimer

These figures describe the shown versions, synthetic fixture, resource limits, warm cache conditions and client configurations. ClickHouse loopback HTTP and Firebolt Unix-domain HTTP are different transports; they also have different storage part histories and memory-setting semantics. Results are not production capacity, a cross-cloud leaderboard, equivalent dollar cost, or proof that any engine is generally faster.
