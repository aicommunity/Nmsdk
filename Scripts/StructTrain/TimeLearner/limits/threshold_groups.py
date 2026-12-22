"""Evaluate train-only sensitivity of both threshold bounds on released G recordings."""
import argparse
import gzip
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.labelled_reader import bounds, verify, properties, require, sha
from TimeLearner.limits.fixed_grid import encode
from TimeLearner.limits.areas import table
from TimeLearner.limits.protocol import YES, NO, classify, ACCEPT


def rule(rows, low, high):
    require(all(r['role'] == 'train' for r in rows) and low < high, 'invalid calibration')
    full = bounds(rows, rows)
    # Omit each distinct neighbourhood of radius half the acceptance tolerance.
    # This depends on observations, not the (unknown) centre or the row order.
    groups = {tuple(i for i, t in enumerate(rows)
                    if max(abs(x-y) for x,y in zip(r['ticks'], t['ticks'])) <= ACCEPT//2)
              for r in rows}
    dn = dp = 0.
    valid = 0
    for omit in groups:
        rest = [r for i, r in enumerate(rows) if i not in omit]
        if {r['label'] for r in rest} != {YES, NO}:
            continue
        valid += 1
        b = bounds(rest, rest)
        dn = max(dn, full['low']-b['low'])
        dp = max(dp, b['high']-full['high'])
    lo, hi = low+dn, high-dp
    midpoint = (low+high)*.5
    corrected = (lo+hi)*.5
    supported = valid > 0 and min(full['positive'], full['negative']) > 1
    use = supported and lo < corrected < hi and 0 < corrected < 1
    return dict(theta=corrected if use else midpoint, original=midpoint, groups=valid,
                correction_negative=dn, correction_positive=dp, low=low, high=high,
                state='insufficient' if not supported else 'adjusted' if use else 'overlap')


def propose(folder):
    f = verify(folder)
    require(f['success'] and f['rule'] == 'tolerant', 'wrong source')
    rows = [r for r in f['observations'] if r['role'] == 'train']
    b = f['measurement']
    r = rule(rows, b['low'], b['high'])
    require(r['original'] == f['threshold'] and r == rule(rows[::-1], b['low'], b['high']),
            'wrong reference or changed by permutation')
    return f, dict(source=f['name'], model=f['model'], binary=f['binary'], **r)


def assess(f, row, folder, grid):
    provenance = json.loads((grid/'source.json').read_bytes())
    request = json.loads(properties(folder/'project')['PacketModel'])
    require(provenance['model'] == f['model'] and provenance['data'] == sha(grid/'peaks.gz') and
            (grid/'model.txt').read_text() == encode(f, request), 'wrong held map')
    errors = {key:[0,0] for key in ('original','theta')}
    p, n, total = float('inf'), -float('inf'), 0
    with gzip.open(grid/'peaks.gz', 'rt') as data:
        for i,j,x,y,z,_ in map(str.split, data):
            total += 1
            label = classify(f['target'], (20, int(i), int(j), 520), f['rule'])[1]
            early, late, tail = map(float, (x, y, z))
            if label == YES:
                p, n = min(p,late), max(n,early)
            elif label == NO:
                n = max(n,early,late,tail)
            for key, counts in errors.items():
                counts[0] += int(label == YES and not early < row[key] <= late)
                counts[1] += int(label == NO and max(early,late,tail) >= row[key])
    require(total == 72771, 'incomplete map')
    return dict(row, map_low=n, map_high=p, old_missed=errors['original'][0],
                old_false=errors['original'][1], missed=errors['theta'][0], false=errors['theta'][1])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('models', type=Path)
    p.add_argument('grids', type=Path)
    p.add_argument('names', nargs='+')
    p.add_argument('--prefix', type=Path, required=True)
    a = p.parse_args()
    pairs = [propose(a.models/name) for name in a.names]
    table(a.prefix.with_suffix('.choices.csv'), [row for f, row in pairs])
    table(a.prefix.with_suffix('.outcomes.csv'),
          [assess(f, r, a.models/f['name'], a.grids/f['name']) for f,r in pairs])
