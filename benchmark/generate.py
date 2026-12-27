#!/usr/bin/env python3
"""New deterministic aggregate-calibrated scale fixture, not a clone of the smoke input.

CSV contract: session (integer), ts (UTC epoch second), pos (zero-based),
type (clicks/carts/orders). Regenerate rungs with the same seed: each is a
prefix of the full row stream, possibly stopping within its last session.
"""
import argparse
import bisect
from collections import Counter
import datetime as dt
from hashlib import sha256
from itertools import accumulate
import json
from pathlib import Path
import random

TYPES = ('clicks', 'carts', 'orders')
SEED = 20261222
ID_BASE = 2000000
UTC_EPOCH = int(dt.datetime(2026, 10, 1, tzinfo=dt.timezone.utc).timestamp())
DAY = 86400
HEADER = b'session,ts,pos,type\n'


def dist(mapping, keys):
    counts = tuple(accumulate(int(mapping[k]) for k in keys))
    return tuple(keys), counts


def draw(rng, distribution):
    keys, weights = distribution
    return keys[bisect.bisect_right(weights, rng.randrange(weights[-1]))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--aggregates', type=Path, required=True)
    parser.add_argument('--rows', type=int, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    if args.rows < 1:
        parser.error('--rows must be positive')
    agg_raw = args.aggregates.read_bytes()
    agg = json.loads(agg_raw)
    lengths = sorted(agg['len_buckets'], key=int)
    gaps = sorted(agg['gap_buckets_sec'], key=int)
    length_dist = dist(agg['len_buckets'], lengths)
    gap_dist = dist(agg['gap_buckets_sec'], gaps)
    first = dist(agg['first_type'], TYPES)
    transitions = {t: dist(agg['transitions'][t], TYPES) for t in TYPES}
    lower_len = {v: (2 if i == 0 else int(lengths[i-1]) + 1) for i, v in enumerate(lengths)}
    lower_gap = {v: (0 if i == 0 else int(gaps[i-1]) + 1) for i, v in enumerate(gaps)}
    # Match the smoke generator's first-gap-bin tie fraction and upper-tail truncation.
    rng = random.Random(SEED)
    digest = sha256(HEADER)
    counts = Counter()
    sid, rows, last_truncated = ID_BASE, 0, False
    with args.out.open('xb') as sink:
        sink.write(HEADER)
        while rows < args.rows:
            sid += 1
            k = draw(rng, length_dist)
            full_size = rng.randint(lower_len[k], int(k))
            size = min(full_size, args.rows - rows)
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
            raw = ''.join(chunk).encode('ascii')
            sink.write(raw)
            digest.update(raw)
            rows += size
    manifest = {'seed': SEED, 'rows': rows, 'sessions': sid-ID_BASE,
                'first_session_id': ID_BASE+1, 'last_session_id': sid,
                'last_session_truncated': last_truncated, 'counts': dict(sorted(counts.items())),
                'first_possible_utc_second': UTC_EPOCH, 'format': 'ASCII CSV, LF',
                'bytes': args.out.stat().st_size, 'sha256': digest.hexdigest(),
                'aggregates_sha256': sha256(agg_raw).hexdigest()}
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
