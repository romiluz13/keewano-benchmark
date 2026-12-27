#!/usr/bin/env bash
# Reconstruct and verify fresh local files, in time-bounded, non-overlapping batches.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
umask 077
root=/tmp/stress-200m
engine=$1; step=$2; shift 2
[[ "$engine" == clickhouse || "$engine" == firebolt ]]
[[ "$step" == setup || "$step" == queries ]]
out="$PWD/results/$engine"; mkdir -p "$out" "$root/$engine"
export TZ=UTC NO_PROXY='*'; unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
ch="$root/runtime/clickhouse-common-static-26.8.61.11/usr/bin/clickhouse"
fb="$root/runtime/packdb-package/usr/bin/firebolt"
cleanup() {
  if [[ -n ${pid:-} ]]; then
    kill "$pid" 2> "$root/cleanup.err" || true
    if [[ "$engine" == clickhouse ]]; then wait "$pid" || true;
    else for _ in {1..100}; do [[ ! -S "$sock" ]] && break; sleep .05; done; fi
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
[[ -z $(ss -ltnH 'sport = :18123') && ! -S "$root/firebolt/db/query_endpoint" ]]
if [[ "$engine" == clickhouse ]]; then
  sed "s@/tmp/stress-v1/ch/@$root/clickhouse/db/@g" ../stress-v1/clickhouse.xml > "$out/server.xml"
  export CLICKHOUSE_WATCHDOG_ENABLE=0
  "$ch" server --config-file="$out/server.xml" >> "$root/clickhouse/server.log" 2>&1 & pid=$!
  ep='http://127.0.0.1:18123/?default_format=CSVWithNames&wait_end_of_query=1&max_threads=2&use_query_cache=0'
  cq=(curl --fail-with-body -sS)
  ready=0
  for _ in {1..40}; do
    if "${cq[@]}" --max-time 1 "$ep" --data-binary 'SELECT version() AS engine_version' > "$out/version.csv" 2> "$out/startup.last.err"; then ready=1; break; fi
    kill -0 "$pid"; sleep .2
  done
  [[ $ready == 1 ]]
  ddl='CREATE TABLE IF NOT EXISTS stress_events (session UInt64 NOT NULL, ts Int64 NOT NULL, pos UInt32 NOT NULL, type LowCardinality(String) NOT NULL) ENGINE=MergeTree ORDER BY (session,pos)'
else
  mkdir -p "$root/firebolt/home"
  export HOME="$root/firebolt/home" XDG_CONFIG_HOME="$root/firebolt/home"
  "$fb" server start --server-config ../stress-v1/firebolt.yaml --data-dir "$root/firebolt/db" --detach --wait-timeout 15 --log "$root/firebolt/server.log" > "$out/server-state.json"
  pid=$(jq -er '.pid' "$out/server-state.json"); sock=$(jq -er '.unix_socket' "$out/server-state.json"); [[ -S "$sock" ]]
  cq=(curl --fail-with-body -sS --unix-socket "$sock")
  ep='http://localhost/?output_format=CSVWithNames&max_threads=2&enable_result_cache=false&enable_subresult_cache=false&enable_scan_cache=false'
  "$fb" --version > "$out/version.txt"
  ddl='CREATE TABLE IF NOT EXISTS stress_events (session BIGINT NOT NULL, ts BIGINT NOT NULL, pos INTEGER NOT NULL, type TEXT NOT NULL) PRIMARY INDEX session,pos'
fi
q() { "${cq[@]}" --max-time "$1" "$ep" --data-binary "$2"; }
if [[ "$step" == setup ]]; then
  q 15 "$ddl" > "$out/ddl.response"
  for i; do
    stem=$(printf 'shard-%02d' "$i"); source="$root/csv/$stem.csv"; mark="$out/$stem.verified.json"
    [[ ! -e "$mark" && -s "$source" ]]
    read -r first last rows sha < <(jq -er ".ordered_shards[$i]|[.first_session_id,.last_session_id,.rows,.sha256]|@tsv" ../manifest-200m-verified.json)
    printf '%s  %s\n' "$sha" "$source" | sha256sum -c
    [[ $(q 12 "SELECT count(*) AS n FROM stress_events WHERE session BETWEEN $first AND $last" | tail -n 1 | tr -d '\r') == 0 ]]
    if [[ "$engine" == clickhouse ]]; then
      "${cq[@]}" --max-time 35 --output "$out/$stem.insert.response" "$ep&query=INSERT%20INTO%20stress_events%20FORMAT%20CSVWithNames&async_insert=0" --data-binary "@$source"
      q 25 "SELECT session,ts,pos,type FROM stress_events WHERE session BETWEEN $first AND $last ORDER BY session,pos" | tr -d '"\r' | sha256sum | cut -d' ' -f1 > "$out/$stem.stream-sha256.txt"
    else
      scratch="$root/firebolt/$stem"; mkdir "$scratch"
      python3 - "$source" "$scratch" <<'F5BV'
from itertools import islice
from pathlib import Path
import sys
with Path(sys.argv[1]).open('rb') as source:
    header=source.readline(); assert header==b'session,ts,pos,type\n'
    for i in range(12):
        line=source.readline()
        if not line: break
        with (Path(sys.argv[2])/f'shard-{i:02}.csv').open('wb') as out:
            out.write(header); out.write(line); out.writelines(islice(source,899_999))
    assert not source.read(1)
F5BV
      for part in "$scratch"/shard-*.csv; do
        "${cq[@]}" --max-time 10 --output "$out/$stem.$(basename "$part" .csv).insert.response" "$ep" --form "sql=INSERT INTO stress_events (session,ts,pos,type) SELECT CAST(session AS BIGINT),CAST(ts AS BIGINT),CAST(pos AS INTEGER),type FROM READ_CSV('upload://events.csv',HEADER=>TRUE,INFER_SCHEMA=>FALSE)" --form "events.csv=@$part"
      done
      rm "$scratch"/shard-*.csv; rmdir "$scratch"
      {
        printf 'session,ts,pos,type\n'
        for ((lo=first;lo<=last;lo+=10000)); do
          hi=$((lo+9999)); if ((hi>last)); then hi=$last; fi
          q 12 "SELECT session,ts,pos,type FROM stress_events WHERE session BETWEEN $lo AND $hi ORDER BY session,pos" > "$root/firebolt/proof.csv" || exit 23
          IFS= read -r header < "$root/firebolt/proof.csv"
          [[ "$header" == '"session","ts","pos","type"' || "$header" == 'session,ts,pos,type' ]] || exit 24
          tail -n +2 "$root/firebolt/proof.csv" | tr -d '"\r' || exit 25
        done
      } | sha256sum | cut -d' ' -f1 > "$out/$stem.stream-sha256.txt"
      rm "$root/firebolt/proof.csv"
    fi
    actual=$(cat "$out/$stem.stream-sha256.txt"); [[ "$actual" == "$sha" ]]
    jq -n --arg digest "$actual" --argjson first "$first" --argjson last "$last" --argjson rows "$rows" '{sha256:$digest,first:$first,last:$last,rows:$rows}' > "$mark"
    printf '%s %s %s rows %s\n' "$engine" "$stem" "$rows" "$actual"
  done
else
  python3 - "$out" ../manifest-200m-verified.json <<'C1QE'
from pathlib import Path
import json, sys
out=Path(sys.argv[1]); m=json.loads(Path(sys.argv[2]).read_text()); s=m['ordered_shards']
assert len(s)==21 and sum(k['rows'] for k in s)==200000000
for k in s:
    v=json.loads((out/f"shard-{k['index']:02}.verified.json").read_text())
    assert v=={'sha256':k['sha256'],'first':k['first_session_id'],'last':k['last_session_id'],'rows':k['rows']}
C1QE
  q 20 'SELECT count(*) AS n FROM stress_events' > "$out/global-count.csv"
  [[ $(tail -n 1 "$out/global-count.csv" | tr -d '\r') == 200000000 ]]
  ps -p "$pid" -o pid,ppid,nlwp,comm,args > "$out/server-process.txt"
  [[ $(ps --ppid "$pid" -o comm= | grep -Ec 'clickhouse|firebolt' || true) == 0 ]]
  python3 load_runner_200m.py --engine "$engine" --pid "$pid" --sock "${sock:-}" --plan plan-200m.json --out "$out" --phase "$@"
fi
