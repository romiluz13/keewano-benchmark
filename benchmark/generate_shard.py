#!/usr/bin/env python3
"""Generate the exact deterministic scale stream in bounded, whole-session shards."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
from generate import DAY, HEADER, ID_BASE, SEED, TYPES, UTC_EPOCH, dist, draw


def generate(rows, size_cap, raw, root, index):
    if shutil.disk_usage(root).free < 4 * 2**30:
        raise RuntimeError('Scratch space below 4 GiB guardrail')
    agg = json.loads(raw)
    lens = sorted(agg['len_buckets'], key=int)
    gaps = sorted(agg['gap_buckets_sec'], key=int)
    length_dist = dist(agg['len_buckets'], lens)
    gap_dist = dist(agg['gap_buckets_sec'], gaps)
    first = dist(agg['first_type'], TYPES)
    transitions = {t: dist(agg['transitions'][t], TYPES) for t in TYPES}
    lower_len = {v: (2 if i == 0 else int(lens[i-1]) + 1) for i, v in enumerate(lens)}
    lower_gap = {v: (0 if i == 0 else int(gaps[i-1]) + 1) for i, v in enumerate(gaps)}
    path = root / f'shard-{index:02}.csv'
    manifest_path = path.with_suffix('.json')
    if manifest_path.exists():
        raise FileExistsError(manifest_path)
    rng = random.Random(SEED)
    source = sha256(raw).hexdigest()
    prior, sid = 0, ID_BASE
    if index > 0:
        previous = json.loads((root / f'shard-{index-1:02}.json').read_text())
        assert previous['target_rows'] == rows and previous['cap_rows'] == size_cap
        assert previous['aggregates_sha256'] == source
        sid, prior = previous['last_session_id'], previous['cumulative_rows']
        r0,r1,r2 = previous['state']
        rng.setstate((r0, tuple(r1), r2))
    first_session = sid+1
    digest = sha256(HEADER)
    counts = Counter()
    batch_rows, last_truncated = 0, False
    with path.open('xb') as sink:
        sink.write(HEADER)
        while prior + batch_rows < rows:
            before = rng.getstate() if size_cap-batch_rows < int(lens[-1]) else None
            k = draw(rng, length_dist)
            full_size = rng.randint(lower_len[k], int(k))
            size = min(full_size, rows - prior - batch_rows)
            if batch_rows+size > size_cap:
                rng.setstate(before)
                break
            sid += 1
            last_truncated = size < full_size
            t = UTC_EPOCH + rng.randrange(7 * DAY)
            kind = draw(rng, first)
            chunk = [f'{sid},{t},0,{kind}\n']
            counts[kind] += 1
            for pos in range(1, size):
                kind = draw(rng, transitions[kind])
                g = draw(rng, gap_dist)
                if g == '1':
                    t += 0 if rng.random() < 0.23 else 1
                else:
                    t += rng.randint(lower_gap[g], 14400 if g == '10801' else int(g))
                chunk.append(f'{sid},{t},{pos},{kind}\n')
                counts[kind] += 1
            block = ''.join(chunk).encode('ascii')
            sink.write(block)
            digest.update(block)
            batch_rows += size
    assert batch_rows > 0 and path.stat().st_size < 900_000_000
    result = {'seed':SEED, 'aggregates_sha256':source, 'target_rows':rows,
              'cap_rows':size_cap, 'index':index, 'rows':batch_rows,
              'sessions':sid-first_session+1, 'first_session_id':first_session,
              'last_session_id':sid, 'last_session_truncated':last_truncated,
              'cumulative_rows':prior + batch_rows, 'counts':dict(counts),
              'bytes':path.stat().st_size, 'sha256':digest.hexdigest(),
              'state':rng.getstate()}
    temp = manifest_path.with_suffix('.tmp')
    temp.write_text(json.dumps(result,sort_keys=True)+'\n')
    temp.rename(manifest_path)
    del result['state']
    print(json.dumps(result,sort_keys=True), flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--aggregates',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--rows',type=int,required=True)
    p.add_argument('--cap',type=int,default=10_000_000)
    p.add_argument('--index',type=int,required=True)
    a=p.parse_args()
    generate(a.rows,a.cap,a.aggregates.read_bytes(),a.root,a.index)
