# Event-sequence database benchmark

ClickHouse, Firebolt Core and Keewano on the same logical event-sequence tasks. The benchmark separates **whether a query returns the right answer**, **what happens under load**, and **whether the engines contain identical input**. Those are different questions. There is no overall score.

Live page: **https://keewano-benchmark.rom-88f.workers.dev/**

> **No performance winner across the three engines.** Keewano was not load-tested. Its allowed query rate and the hosted cost of stress traffic are unverified, so these numbers do not rank the three engines. The only three-engine result below is exact-answer correctness on one fixture, and it is untimed. The stress cells compare ClickHouse and Firebolt Core, both run locally.

## Common correctness: all three matched

The first 13,201 ordered events cover 200 whole synthetic sessions. This is an exact, untimed rung using the same rows and four tasks on both local engines and the hosted engine. [Correctness evidence and case definitions](benchmark/metrics/13K-CORRECTNESS.md) · [Download correctness CSV](benchmark/qualification.csv)

| Technology | Deployment | Canonical readback | Tasks |
|---|---|---|---|
| ClickHouse | Isolated local | Match: 13,201 / 13,201 rows | 4 / 4 exact |
| Firebolt Core | Isolated local | Match: 13,201 / 13,201 rows | 4 / 4 exact |
| Keewano | Hosted service | Match: 13,201 / 13,201 rows | 4 / 4 exact |

The six-event hosted transport probe passed exact ordered readback on the later attempt after the initial asynchronous read was empty. Acknowledgment is not a visibility-time measurement. No hosted stress rate has been measured. [Planned next stages and stop rules](benchmark/STRESS-LADDER.md)

## Stress cells measured to date

[Full comparison CSV](benchmark/comparison.csv) · [How to read the figures](benchmark/METHODOLOGY.md) · [Reproduce the local runs](benchmark/REPRODUCE.md) · [Vendor documentation](benchmark/OFFICIAL-DOCS.md)

Every query row specifies the data scale, workload family, concurrency, correct responses, total attempts, errors, latency percentiles and why the cell ended. The mixed throughput rows are correct responses per second for that mix. Blank values mean no measurement; an observed zero errors is different.

| Scale and setup | ClickHouse | Firebolt Core | Keewano |
|---|---|---|---|
| **10M events, isolated local stress** | All four concurrency cells completed | All four concurrency cells completed after a separately verified split preload | Hosted stress not run |
| **200M events, isolated local stress** | Exact timed results at 1 and 2 clients within dispatch caps; stopped at 4 after a memory guard and two timeouts; 8 not run | 41 of 42 preflight checks exact; one whole-table aggregate required disk spill on a host with `io_uring` off. No timed cells. | Hosted stress not run |
| **200M input verification** | All 21 ordered shard hashes matched | All 21 ordered shard hashes matched | 200M input parity not established |

### 10M: the throughput comparison changes with concurrency

| Concurrent clients | ClickHouse correct q/s | Firebolt correct q/s | ClickHouse p95 | Firebolt p95 |
|---:|---:|---:|---:|---:|
| 1 | 16.19 | 21.37 | 199 ms | 106 ms |
| 2 | 24.04 | 22.31 | 244 ms | 208 ms |
| 4 | 26.24 | 21.91 | 477 ms | 438 ms |
| 8 | 29.37 | 21.38 | 893 ms | 921 ms |

Each cell returned 240/240 exact answers across four equally represented workloads on this host. At one client, ClickHouse had a lower median on three of the four workloads. Firebolt was faster on the expensive full-session cart-before-order aggregate, and processed the mixed batch faster. Read the [per-workload medians, tails and denominators](benchmark/comparison.csv), not just the mixed rates.

### Intake and post-load checks

In the 10M single-request test, ClickHouse's transfer took 1.844 s and the first exact count was visible approximately 2.118 s after the intake timer started. They use different timers. Firebolt's single request hit the engine-reported 1.07 GiB memory limit. In a separate setup run at the same settings, 12 smaller uploads accepted all 10M; the subsequent single ordered export also hit the memory limit, and the exact proof succeeded over 19 independent ranges. We do not report that separate preload as a replacement intake time. After the 10M load ramps, each local engine returned 16/16 correct serial responses; this is not failover testing. The 200M reconstruction was not a timed intake benchmark.

### What the authoring exercise measured

In a separate small held-out exercise, 24 was the number of prompts, not the number of performance metrics or a product score. ClickHouse and Firebolt returned 24/24 exact first-pass answers. Keewano's 24 initial Lua submissions were rejected on the same helper-state pattern before returning numeric results. That is one repeated authoring and compiler failure mode, not 24 independent engine limits. The scored submissions were not repaired or rerun. This exercise does not rank engine throughput.

## Add an engine without changing the scoring rules

Use the [engine registry](benchmark/engines.json) and [adapter and result contract](benchmark/ADAPTERS.md). Match data hash and logical order first, produce independently checked answers, declare execution and safety limits, and keep local and hosted deployment rows distinct. A documented unsupported, failed, or not-run cell should be recorded, not backfilled with a zero, a different task or an unapproved environment.

## Limits of this comparison

The fixture is synthetic, calibrated only from public OTTO aggregate statistics. Local runs used two available CPU slots, a roughly 1.9 GiB RAM host, warm operating-system caches, documented engine cache settings and a single pass. Transport and physical load history differ. The 200M timed prefixes mix different numbers of workloads and their tails are sparse. No equivalent hosted costs, cold-cache rankings, native scan-byte rankings or production capacity claims are supported. Keewano is hosted; ClickHouse and Firebolt Core ran locally. Comparable hosted capacity, service-safe traffic and cost at the larger rungs were not verified. The observed local cells are not a three-engine throughput comparison.

[Separate local diagnostics](benchmark/metrics/LOCAL-DIAGNOSTICS.md) report attempts to qualify the 200M failure modes without changing the scored runs.
