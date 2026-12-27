# Local diagnostics after the 200M run

These are separate correctness and resource checks. The attempted 200M stress cells and their stop reasons remain unchanged in `comparison.csv`.

| Diagnostic | Scope | Observed result |
|---|---|---|
| Firebolt Core with `io_uring` enabled | Fresh 200M reconstruction, all 21 ordered shards exact | Native spilling was observed, but the same whole-table D case still stopped with an engine-reported memory error during aggregation at 1.07 GiB. 41/42 preflight results were exact. No timed stage. |
| ClickHouse external aggregation | Separate 9,999,833-event shard; one D case | Exact answer: 184,728 sessions; 48,808 with cart before order. Native profile counters recorded two external aggregation parts and one merge, with 1,378,972 compressed bytes written. External threshold 1 MiB; measured query was serial. |

This distinguishes an available spill path from evidence it completes the original workload. The ClickHouse check does not establish a 200M fix or sustained concurrency, and the Firebolt check does not say the same query fails with more memory or another deployment. See [Firebolt engine configuration](https://docs.firebolt.io/self-managed/engine-configuration), [ClickHouse external aggregation](https://clickhouse.com/docs/sql-reference/statements/select/group-by) and [ClickHouse ProfileEvents](https://clickhouse.com/docs/reference/system-tables/events).
