#!/usr/bin/env bash
# Start one isolated local engine, load exactly once, and prove input parity before load tests.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
umask 077
engine=$1; step=$2; root=$3; shift 3
[[ "$step" == 'ingest' || "$step" == 'stress' || "$step" == 'parity' || "$step" == 'preload' || "$step" == 'rangeproof' ]]
[[ "$root" = '/tmp/stress-v1/ch-run' || "$root" = '/tmp/stress-v1/fb-run' || "$root" = '/tmp/stress-v1/fb-query' ]]
[[ "$engine" == 'clickhouse' && "$root" == */ch-run || "$engine" == 'firebolt' && ( "$root" == */fb-run || "$root" == */fb-query ) ]]
out="$PWD/results/$engine"
if [[ "$root" == */fb-query ]]; then out="$PWD/results/firebolt-query"; fi
[[ "$step" != preload && "$step" != rangeproof || "$root" == */fb-query ]]
fixture=/tmp/fb-scale/fixture-10m.csv
[[ "$step" != ingest || ! -e "$out/insert.curl.json" ]]
mkdir -p "$root" "$out"
export TZ=UTC NO_PROXY='*'
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
ch=$(find /tmp/clickhouse-26 -type f -name clickhouse -print -quit)
fb=/tmp/firebolt-runtime/packdb-package/usr/bin/firebolt
cleanup() {
  if [[ -n ${pid:-} ]]; then
    kill "$pid" || true
    for _ in {1..120}; do ! kill -0 "$pid" 2>/tmp/stress-v1/last-cleanup-check.err && break; [[ -n ${sock:-} && ! -S $sock ]] && break; sleep .05; done
    if [[ "$engine" == clickhouse ]]; then wait "$pid" || true; fi
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
if [[ "$engine" == clickhouse ]]; then
  [[ -z $(ss -ltnH 'sport = :18123') ]]
  sed 's@/tmp/stress-v1/ch/@/tmp/stress-v1/ch-run/@g' clickhouse.xml > "$out/server.xml"
  "$ch" server --config-file="$out/server.xml" >> "$root/server.log" 2>&1 & pid=$!
  ep='http://127.0.0.1:18123/?default_format=CSVWithNames&wait_end_of_query=1&max_threads=2&use_query_cache=0'
  cq=(curl --fail-with-body -sS)
  ready=0
  for _ in {1..40}; do
    if "${cq[@]}" --max-time 1 "$ep" --data-binary 'SELECT version() AS engine_version' > "$out/version.csv" 2> "$out/startup.last.err"; then ready=1; break; fi
    kill -0 "$pid"; sleep .2
  done
  [[ $ready == 1 ]]
  ddl='CREATE TABLE stress_events (session UInt64 NOT NULL, ts Int64 NOT NULL, pos UInt32 NOT NULL, type LowCardinality(String) NOT NULL) ENGINE=MergeTree ORDER BY (session,pos)'
else
  mkdir -p "$root/home"
  export HOME="$root/home" XDG_CONFIG_HOME="$root/home"
  [[ ! -S "$root/data/query_endpoint" ]]
  "$fb" server start --server-config firebolt.yaml --data-dir "$root/data" --detach --wait-timeout 15 --log "$root/server.log" > "$out/server-state.json"
  pid=$(jq -er '.pid' "$out/server-state.json"); sock=$(jq -er '.unix_socket' "$out/server-state.json"); [[ -S "$sock" ]]
  cq=(curl --fail-with-body -sS --unix-socket "$sock")
  ep='http://localhost/?output_format=CSVWithNames&max_threads=2&enable_result_cache=false&enable_subresult_cache=false&enable_scan_cache=false'
  "$fb" --version > "$out/version.txt"
  ddl='CREATE TABLE stress_events (session BIGINT NOT NULL, ts BIGINT NOT NULL, pos INTEGER NOT NULL, type TEXT NOT NULL) PRIMARY INDEX session,pos'
fi
q() { "${cq[@]}" --max-time "$1" "$ep" --data-binary "$2"; }
if [[ "$step" == ingest ]]; then
  q 15 "$ddl" > "$out/ddl.response"
  python3 -c 'import time; print(time.monotonic_ns())' > "$out/insert.start.monotonic"
  if [[ "$engine" == clickhouse ]]; then
    "${cq[@]}" --max-time 55 --write-out '%{json}\n' --output "$out/insert.response" "$ep&query=INSERT%20INTO%20stress_events%20FORMAT%20CSVWithNames&async_insert=0" --data-binary "@$fixture" > "$out/insert.curl.json"
  else
    "${cq[@]}" --max-time 55 --write-out '%{json}\n' --output "$out/insert.response" "$ep" --form "sql=INSERT INTO stress_events (session,ts,pos,type) SELECT CAST(session AS BIGINT),CAST(ts AS BIGINT),CAST(pos AS INTEGER),type FROM READ_CSV('upload://events.csv',HEADER=>TRUE,INFER_SCHEMA=>FALSE)" --form "events.csv=@$fixture" > "$out/insert.curl.json"
  fi
  python3 -c 'import time; print(time.monotonic_ns())' > "$out/insert.finish.monotonic"
  "${cq[@]}" --max-time 12 --write-out '%{json}\n' --output "$out/first-count.csv" "$ep" --data-binary 'SELECT count(*) AS n FROM stress_events' > "$out/first-count.curl.json"
  python3 -c 'import time; print(time.monotonic_ns())' > "$out/visible.finish.monotonic"
fi
if [[ "$step" == preload ]]; then
  [[ ! -e "$out/shards.csv" ]]
  q 15 "$ddl" > "$out/ddl.response"
  printf 'shard,rows,bytes,sha256\n' > "$out/shards.csv"
  chunks=/tmp/stress-v1/fb-preload-chunks
  mkdir "$chunks"
  python3 - "$fixture" "$chunks" <<'J2SE'
import sys
from itertools import islice
from pathlib import Path
with Path(sys.argv[1]).open('rb') as source:
    header=source.readline(); assert header==b'session,ts,pos,type\n'
    for i in range(12):
        with (Path(sys.argv[2])/f'shard-{i:02}.csv').open('wb') as dest:
            dest.write(header); dest.writelines(islice(source,900_000))
    assert not source.read(1)
J2SE
  for part in "$chunks"/shard-*.csv; do
    stem=$(basename "$part" .csv)
    rows=$(( $(wc -l < "$part") - 1 )); [[ $rows -gt 0 && $rows -le 900000 ]]
    printf '%s,%s,%s,%s\n' "$stem" "$rows" "$(stat -c %s "$part")" "$(sha256sum "$part" | cut -d' ' -f1)" >> "$out/shards.csv"
    "${cq[@]}" --max-time 12 --write-out '%{json}\n' --output "$out/$stem.response" "$ep" --form "sql=INSERT INTO stress_events (session,ts,pos,type) SELECT CAST(session AS BIGINT),CAST(ts AS BIGINT),CAST(pos AS INTEGER),type FROM READ_CSV('upload://events.csv',HEADER=>TRUE,INFER_SCHEMA=>FALSE)" --form "events.csv=@$part" > "$out/$stem.curl.json"
  done
  q 12 'SELECT count(*) AS n FROM stress_events' > "$out/first-count.csv"
fi
if [[ "$step" == 'ingest' || "$step" == 'parity' || "$step" == 'preload' ]]; then
  [[ $(tail -n 1 "$out/first-count.csv" | tr -d '\r') == 10000000 && ! -e "$out/readback.json" ]]
  TIMEFORMAT='%R'; { time "${cq[@]}" --max-time 50 "$ep" --data-binary 'SELECT session,ts,pos,type FROM stress_events ORDER BY session,pos' | python3 ../verify_readback.py --manifest ../manifest-10m.json > "$out/readback.json.tmp"; } 2> "$out/readback.timing.log"
  mv "$out/readback.json.tmp" "$out/readback.json"
  du --block-size=1 --max-depth=1 "$root" | sort -nk1 > "$out/storage-root.bytes"
  cat "$out/readback.json"
elif [[ "$step" == rangeproof ]]; then
  [[ ! -e "$out/range-proof.curl.jsonl" && ! -e "$out/readback.json" ]]
  printf '%s\n' 'session,ts,pos,type' > "$out/range-proof.header"
  q 12 'SELECT count(*) AS n FROM stress_events' > "$out/range-proof.all-count.csv"
  [[ $(tail -n 1 "$out/range-proof.all-count.csv" | tr -d '\r') == 10000000 ]]
  read -r first last < <(jq -er '[.first_session_id,.last_session_id] | @tsv' ../manifest-10m.json)
  {
    cat "$out/range-proof.header"
    for (( lo=first; lo<=last; lo+=10000 )); do
      hi=$(( lo+9999 )); if (( hi>last )); then hi=$last; fi
      "${cq[@]}" --max-time 12 --write-out '%{json}\n' --output "$root/proof-$lo.csv" "$ep" --data-binary "SELECT session,ts,pos,type FROM stress_events WHERE session BETWEEN $lo AND $hi ORDER BY session,pos" >> "$out/range-proof.curl.jsonl" || exit 21
      IFS= read -r h < "$root/proof-$lo.csv"
      [[ "$h" == '"session","ts","pos","type"' || "$h" == 'session,ts,pos,type' ]] || exit 22
      tail -n +2 "$root/proof-$lo.csv"
    done
  } | python3 ../verify_readback.py --manifest ../manifest-10m.json > "$out/readback.json.tmp"
  mv "$out/readback.json.tmp" "$out/readback.json"
  rm "$root"/proof-*.csv
  cat "$out/readback.json"
else
  [[ -s "$out/readback.json" ]]
  python3 load_runner.py --engine "$engine" --pid "$pid" --sock "${sock:-}" --plan plan-10m.json --out "$out" --phase "$@"
fi
