#!/usr/bin/env bash
# Offline reproduction: fixture -> ClickHouse table -> frozen oracle + CH submissions -> comparison.
# The Keewano side ran on the vendor's hosted service and is not reproduced here (see setup_notes.md).
set -euo pipefail
cd "$(dirname "$0")/.."
echo "== 1. Regenerate the fixture (expect byte-identical sha256) =="
cd data && python3 synth_slice.py && cd ..
EXPECTED=62629d72f439a1c93dd2b36192605f1e64940a5be1027ad47fe67cd9f5279107
ACTUAL=$(sha256sum data/pilot_slice.tsv | cut -d' ' -f1)
[ "$ACTUAL" = "$EXPECTED" ] && echo "fixture sha256 MATCHES pinned $EXPECTED" || { echo "MISMATCH"; exit 1; }
echo "== 2. Build the ClickHouse table (requires ./clickhouse binary; see setup_notes.md) =="
CH=${CH_BINARY:-./clickhouse}
[ -x "$CH" ] || { echo "no clickhouse binary; set CH_BINARY"; exit 1; }
mkdir -p .chdata
python3 - <<'PY'
import collections
sess = collections.defaultdict(list)
for line in open('data/pilot_slice.tsv'):
    sid, ts, ty = line.split('\t'); sess[int(sid)].append((int(ts), ty.strip()))
with open('.chdata/slice_pos.tsv','w') as f:
    for sid in sorted(sess):
        for i, (ts, ty) in enumerate(sess[sid]):
            f.write(f'{sid}\t{ts}\t{i}\t{ty}\n')
PY
TZ=UTC "$CH" local --path .chdata --query "CREATE TABLE IF NOT EXISTS otto_slice_pos (session UInt32, ts DateTime64(0), pos UInt32, type LowCardinality(String)) ENGINE=MergeTree ORDER BY (session, pos)"
TZ=UTC "$CH" local --path .chdata --query "INSERT INTO otto_slice_pos FORMAT TSV" < .chdata/slice_pos.tsv
echo "== 3. Frozen oracle =="
cd oracle && python3 oracle_trial.py && cd ..
echo "== 4. ClickHouse first-pass submissions (verbatim) =="
TZ=UTC "$CH" local --path .chdata --query "$(cat submissions/ch_A.sql)"
echo "---"
TZ=UTC "$CH" local --path .chdata --query "$(cat submissions/ch_B.sql)"
echo "== 5. Expected (results/oracle_vs_firstpass.json): all three sides identical on tasks N2/N3 =="
