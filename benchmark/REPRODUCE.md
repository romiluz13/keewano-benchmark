# Reproduce the local result

Run only on a disposable Linux machine you control. The fixtures contain no private sessions or credentials. Use a host with at least 20 GiB available before the 200M rebuild and enforce idle local ports, two available CPU slots and the recorded memory limits if comparing to these runs. Do not use shared, public or hosted endpoints with the load harness. The local paths below must start empty; keep previous results offline before reproducing.

## Software and inputs

Use Python 3.10+, Bash, curl, jq and coreutils, plus a C++17 compiler for the independent 200M oracle. The native executable versions and archives are pinned in [official docs](OFFICIAL-DOCS.md). Verify downloads before extracting:

| Artifact | Expected publisher digest |
|---|---|
| ClickHouse `clickhouse-common-static-26.8.61.11-amd64.tgz` SHA-512 | `dfb61be0016eaab58b62052b345e518828e558a885cb4165affb19077912600a32be324d249c8802078de2e8e2562f43a8bbe19f6e2e57acf817e56563fcbd76` |
| Firebolt `packdb-linux-amd64.tar.gz` SHA-256 | `f525463108f20e9423c3439a3fed18f45b8fe9e13d5e934f071a3ea2c3144411` |

The captured scripts intentionally keep their original local roots and listen addresses. Use `/tmp/clickhouse-26/` for the 10M ClickHouse extraction and `/tmp/firebolt-runtime/` for the 10M Firebolt extraction. The 200M harness expects both extracted trees under `/tmp/stress-200m/runtime/`; the `reconstruct.sh` file lists the exact executable paths. The first source input is `otto_aggregates.json`, coarse public statistics from the [OTTO RecSys dataset](https://www.kaggle.com/datasets/otto/recsys-dataset), CC BY 4.0. None of the fixture rows are copied from a person or customer. This attribution is for the dataset, and does not imply a vendor license for other material.

## 10M from a clean start

Run from `benchmark/`:

```sh
mkdir -p /tmp/fb-scale /tmp/stress-v1
python3 generate.py --aggregates otto_aggregates.json --rows 10000000 --out /tmp/fb-scale/fixture-10m.csv
cd stress-v1
python3 plan.py /tmp/fb-scale/fixture-10m.csv ../manifest-10m.json reproduced-plan.json
cmp plan-10m.json reproduced-plan.json
bash bench.sh clickhouse ingest /tmp/stress-v1/ch-run
bash bench.sh firebolt ingest /tmp/stress-v1/fb-run
```

The original Firebolt single-request intake hit the memory limit. Keep the outcome you actually observe. To reproduce the *separate* query-only qualification used in the original run, run the documented split preload below. The original full ordered proof in `preload` stopped on a 500; only run `rangeproof` if the split inserts and exact whole-table count are present and the separate one-shot ordered proof failed at readback. Do not retry a failed insert or time a partial table.

```sh
bash bench.sh firebolt preload /tmp/stress-v1/fb-query
# If the one-shot readback failed after all split inserts and exact count:
bash bench.sh firebolt rangeproof /tmp/stress-v1/fb-query
# Each query run requires exact full-hash readback. Run one engine at a time:
bash bench.sh clickhouse stress /tmp/stress-v1/ch-run checks warmup 1 2 4 8 recovery
bash bench.sh firebolt stress /tmp/stress-v1/fb-query checks warmup 1 2 4 8 recovery
```

Any preflight or warmup result that is not exact stops qualification and must be investigated separately. The 10M harness is the captured implementation; confirm its `checks` and `warmup` receipts after each phase before running new measured phases, even if a process exits cleanly. Do not reuse sampled metrics from an unattributed watchdog process.

## 200M query-only reconstruction

From `benchmark/`, after staging the pinned archives and clean local roots:

```sh
mkdir -p /tmp/stress-200m/csv
for i in $(seq 0 20); do
  python3 generate_shard.py --aggregates otto_aggregates.json --rows 200000000 --root /tmp/stress-200m/csv --index "$i" || exit 1
done
cd stress-200m
python3 plan.py ranges > ranges.txt
g++ -O3 -std=c++17 oracle.cpp -o /tmp/stress-200m/oracle
/tmp/stress-200m/oracle ranges.txt /tmp/stress-200m/csv/shard-*.csv > reproduced-oracle.txt
python3 plan.py finalize --oracle reproduced-oracle.txt > reproduced-plan.json
cmp oracle-200m.txt reproduced-oracle.txt && cmp plan-200m.json reproduced-plan.json
for engine in clickhouse firebolt; do
  bash reconstruct.sh "$engine" setup $(seq 0 20) || exit 1
done
```

For each engine separately, run `bash reconstruct.sh ENGINE queries checks warmup 1 2`. It validates the locked parity receipts, checks the 200M count, and blocks timed execution if any correctness case fails. Only if those stages clear safety guard conditions, run `bash reconstruct.sh ENGINE queries rewarm 4 8 recovery`. Stop after a resource/correctness failure with no rerun; a timed dispatch cutoff is a reported deadline, not an invitation to raise it. Separate intake or data scale reconstruction does not count as measured query throughput. See [the 200M run record](metrics/200M.md) for actual failures and exact unavailable cells.

Latency will vary by host and run. Fixed answers, case IDs, workloads, fixture fingerprints and stop rules are the reproduction targets; the published timing measurements are observations, not deterministic test assertions.
