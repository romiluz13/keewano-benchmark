# Sequence-task benchmark: Keewano Lua vs ClickHouse SQL (first-pass, oracle-verified)

A reproducible, procedure-blind comparison of **first-pass native query authoring** on an
identical synthetic dataset: two independent agents (same model) each saw only a task
prompt and wrote their own implementation - one in Keewano Lua (via the vendor's
documented MCP interface), one in ClickHouse SQL. Their first submissions were executed
verbatim, once each, and an **independent frozen oracle** - written before the trial and
run only after both submissions locked - scored the answers.

## Result

All three - the Keewano implementation, the ClickHouse implementation, and the
independent oracle - produced **identical answers on both tasks, on every key**:

| Task | Keewano (first pass) | ClickHouse (first pass) | Frozen oracle |
|---|---|---|---|
| A: second-cart order-between | scored 95, excluded 0, order_between 6 | scored 95, excluded 0, order_between 6 | identical |
| B: longest click run | 1-2:20, 3-5:38, 6-10:21, 11+:94, excluded 27 | identical | identical |

## Method

1. **Data**: a 200-session, 10,760-event synthetic cohort (data/pilot_slice.tsv),
   generated only from coarse aggregate distributions measured from the OTTO RecSys
   dataset (CC BY 4.0, attribution in reproduce/setup_notes.md). No real user data.
   Regenerable byte-identically (pinned sha256).
2. **Tasks**: two order-dependent sequence tasks (second-cart order-between; longest
   click run), chosen because ordinary aggregation cannot express them - Keewano's own
   documentation routes such questions to Lua, and ClickHouse needs window logic.
   Tie-handling and exclusions were predeclared in the prompts.
3. **Blinding by procedure**: each solver received only its prompt (no gold, no data
   access, no prior results); transcripts were audited afterwards and showed each read
   only its prompt. The operator held credentials but no gold. Gold was computed after
   both submissions locked.
4. **Execution**: first submissions verbatim, no edits or retries. Keewano: one script
   via the documented MCP run_script_query with a server-side event-type filter
   (3 protocol requests: 1 initialize, 1 notification, 1 tool call). ClickHouse: two
   statements against a local 26.8.61.11 binary (official release, sha512-verified).
   The full request log is in results/exec_log.jsonl.
5. **Scoring**: exact JSON/count equality against the frozen oracle
   (results/oracle_vs_firstpass.json).

## Material caveats (read before citing)

- **Synthetic data only.** This says nothing about real user data, scale, or production
  behavior.
- **Procedure-blind, not technically isolated.** Solvers ran in a shared environment;
  isolation relied on prompt-only handoffs plus post-hoc transcript audit. The gold was
  genuinely uncomputed until after both submissions locked.
- **Two tasks, one dataset.** A narrow probe of first-pass authoring correctness on
  order-dependent questions. It is not a task-effort, time-to-solution, or
  token-efficiency study: no such measurements were made.
- **No performance claim.** No comparable timings exist; the two engines ran in
  incomparable environments (hosted Free-plan service vs local binary) and timings are
  deliberately not reported as performance.
- **No engine-wide quality claim.** Two correct first-pass implementations on two tasks
  do not generalize to either engine's overall capability.
- **Not included** (not claimed anywhere): real-data results, latency/throughput
  numbers, a broader task suite (two further designed tasks exist in the frozen oracle
  but were not run as blind tasks), and the Keewano-side loader/credentials.

## Reproduce

Offline side (fixture, ClickHouse, oracle, scoring): see reproduce/reproduce.sh and
reproduce/setup_notes.md. The Keewano side ran on the vendor's hosted Free plan and
requires your own account to re-run; the exact submitted script and filter are included.

## Sources

- Keewano docs: https://docs.keewano.com/lua-scripting/guide ,
  https://docs.keewano.com/analytics/mcp-for-agents
- ClickHouse official release: https://packages.clickhouse.com/tgz/lts/ (26.8.61.11,
  sha512-verified)
- Fixture distributions derived from the OTTO RecSys dataset (Kaggle, DOI
  10.34740/KAGGLE/DSV/4991874, CC BY 4.0) - aggregate statistics only.


## Repository layout and evidence status

- `sequence-benchmark/` - the full package: data generator + aggregates, frozen oracle
  and gold, both first-pass submissions verbatim, normalized results, execution log,
  and the offline reproduction script.
- **Verified offline reproduction**: the fixture regenerates byte-identically, the
  ClickHouse table rebuilds, the oracle and the verbatim ClickHouse submissions rerun
  and match (reproduce/reproduce.sh; dry-run executed in a clean directory).
- **Keewano replay**: the Keewano side ran on the vendor's hosted service. Re-running
  it requires your own appropriately configured Keewano account and a project loaded
  with the same fixture; the exact submitted script and server-side filter are
  included, the loader and credentials are not.
- **Evidence status**: normalized results and the full request/execution log are
  archived in `sequence-benchmark/results/`. The raw stdout of the trial-time
  ClickHouse statements was not preserved as a file at execution time; the recorded
  normalized numbers are reproduced exactly by the offline reproduction path.
