"""Calibrate from single-line fronts only, before any U05.09 training."""
import csv
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def calibrate(gain):
    src = Path(f'domain/stem{gain}.tsv')
    assert digest(src) == digest(Path('../U05-08') / src)
    rows = {}
    with src.open() as stream:
        for r in csv.DictReader(stream, delimiter='\t'):
            addr, mid = int(r['address']), int(r['middle'])
            first = {12: 20, 73: 60}[addr]
            if not first + 41 <= mid <= 479:
                continue
            bits = r['bits']
            assert set(bits) == {'0', '1'}
            t = [i for i, x in enumerate(bits) if x == '1' and (not i or bits[i-1] == '0')]
            assert len(t) == 3 and (addr, mid) not in rows
            rows[addr, mid] = [x-y for x, y in zip(t, (first, mid, 520))]
    assert len(rows) == 798
    delays = [d for v in rows.values() for d in v]
    lo, hi = min(delays), max(delays)
    assert 0 < lo <= hi < 4*lo
    return dict(source=str(src), sha256=digest(src), lines=len(rows), events=len(delays),
                lower=lo, upper=hi)


if __name__ == '__main__':
    data = {g: calibrate(g) for g in (12, 16)}
    with open('protocol/bounds.tsv', 'x') as out:
        for g, row in data.items():
            print(g, row['lower'], row['upper'], sep='\t', file=out)
    with open('protocol/calibration.json', 'x') as out:
        json.dump(dict(script=digest(Path(__file__)), scans=data), out, indent=2)
        print(file=out)
