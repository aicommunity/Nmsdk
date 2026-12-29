"""U04 measurements. Run in a new directory on the comparison server only."""
import csv
import json
from itertools import groupby
from pathlib import Path
import sys
import numpy as np

N = 1600
cycle = [120, 320, 220, 420, 120]
ids = range(1, 5)
cases = [c + str(k) for k in ids for c in 'PN']
labels = [p + c for p in ('ref', 'shift') for c in cases]
control = ['quiet', 'pulse', 'lineA', 'lineB', 'a1', 'a2', 'a3', 'b1', 'b2', 'b3']


def need(cond, message):
    if not cond:
        raise ValueError(message)


def peaks(x):
    return int(np.argmax(x)), float(np.max(x))


def centroid(x):
    return float(np.dot(np.arange(len(x)), x) / np.sum(x))


def maxabs(x):
    return float(np.max(np.abs(x)))


def edges(x):
    return np.flatnonzero(np.diff(x, prepend=0) > 0).tolist()


def events(c):
    k = int(c[-1])
    a, b = cycle[k-1:k+1]
    if c[-2] == 'N':
        a, b = b, a
    return [[20, a, 520], [60, b, 520]]


def expected(name, i):
    name = name.removeprefix('fire')
    if name == 'quiet':
        return [[], []]
    if name == 'pulse':
        return [[20], [20]]
    if name in control:
        both = events(f'P{i}')
        j = int(name[-1:].lower() == 'b' if name.startswith('line') else name[0] == 'b')
        result = [[], []]
        result[j] = both[j] if name.startswith('line') else [both[j][int(name[-1])-1]]
        return result
    offset = 37 if name.startswith('shift') else 0
    return [[k + offset for k in wave] for wave in events(name)]


def read(path, i, fire):
    rows = {}
    with path.open() as f:
        reader = csv.reader(f, delimiter='\t')
        header = next(reader)
        need(header[:7] == ['trial', 'tick', 'a', 'b', 'raw', 'v', 'out'], 'header')
        for name, records in groupby(reader, lambda r: r[0]):
            data = np.array([r[1:] for r in records], dtype=float)
            need(name not in rows and data.shape == (N, 24) and np.isfinite(data).all(), name)
            need(np.array_equal(data[:, 0], np.arange(N)), 'clock')
            for j, wave in enumerate(expected(name, i)):
                y = np.zeros(N)
                for k in wave:
                    y[k:k+20] = 1.
                need(np.array_equal(y, data[:, j+1]), f'{name} line {j}')
            need(np.isin(data[:, 5], [0., 1.]).all(), 'nonbinary output')
            rows[name] = {field: data[:, n] for n, field in enumerate(header[1:])}
    need(set(rows) == set(control+labels+(['fire'+c for c in labels] if fire else [])), 'coverage')
    return rows


def result(y, shift):
    e = edges(y)
    return dict(fronts=e, before=sum(t < 520+shift for t in e),
                in_window=sum(520+shift <= t <= 1020+shift for t in e),
                after=sum(t > 1020+shift for t in e), repeats=max(0, len(e)-1),
                high_at_end=bool(y[-1]))


def measure(root, i, union):
    stem = f'm{i:02d}'
    paths = np.loadtxt(root / (stem + '.paths'), dtype=int).tolist()
    own = f'refP{i}'
    expected_paths = [[addr, 520-t, 1+(520-t+2)//4]
                      for addr, line in zip([12, 73], events(own)) for t in line]
    need(paths == expected_paths, 'geometry')
    lo, hi, threshold = np.loadtxt(root / (stem + '.threshold')).tolist()
    rows = read(root / (stem + '.tsv'), i, threshold < 1)
    def v(c):
        return rows[c]['v']
    peak = v(own)
    need(hi == max(peak[520:1021]) and
         lo == max(max(peak[:520]), max(peak[1021:]), max(v('quiet')), max(v('lineA')), max(v('lineB'))),
         'calibration bounds')
    need(threshold == (0.5*(lo+hi) if lo < hi else 1.), 'calibration threshold')
    curves = rows['pulse']
    cable = []
    for j, (address, lag, length) in enumerate(paths, 1):
        trace = curves[f'soma{j}']
        ref = curves['soma3' if address == 12 else 'soma6']
        t, peak_value = peaks(trace)
        delay = t - int(np.argmax(ref))
        center = centroid(trace) - centroid(ref)
        cable.append(dict(address=address, lag=lag, length=length, peak=peak_value, at=t,
                          tip_peak=float(max(curves[f'tip{j}'])), base_peak=float(max(curves[f'base{j}'])),
                          ratio=peak_value/float(max(ref)), peak_delay=delay,
                          centroid_delay=center, centroid_error=center-lag, peak_error=delay-lag))
    spatial = maxabs(v(own)-v('lineA')-v('lineB')+v('quiet'))
    temporal = {j: maxabs(v('line'+j.upper())-sum(v(j+str(k)) for k in (1, 2, 3))+2*v('quiet'))
                for j in ('a', 'b')}
    shifts = {}
    for c in cases:
        shifts[c] = maxabs(v('ref'+c)[:-37]-v('shift'+c)[37:])
    responses = {}
    for c in labels:
        shift = 37 if c.startswith('shift') else 0
        y = rows['fire'+c]['out'] if threshold < 1 else np.zeros(N)
        trial = result(y, shift)
        hits = np.flatnonzero(v(c) >= threshold)
        first = int(hits[0]) if len(hits) else None
        trial.update(first_predicted=first, peak=peaks(v(c)))
        if threshold < 1:
            trial['first_agrees'] = (trial['fronts'] or [None])[0] == first
        responses[c] = trial
        union[c] = np.maximum(union[c], y)

    # Diagnostic only. Distinguish same-class competitors from the four foils.
    neg, npeak = max(((c, float(max(v('ref'+c)))) for c in cases if c[0] == 'N'), key=lambda t:t[1])
    other = max(float(max(v('refP'+str(k)))) for k in ids if k != i)
    late_t, late_peak = peaks(peak[520:1021])
    limit = max(lo, npeak, other)
    return dict(low=lo, high=hi, threshold=threshold, admitted=threshold < 1,
                calibration_gap=hi-lo, target_peak_tick=late_t+520, target_peak=late_peak,
                largest_foil=neg, foil_peak=npeak, largest_other=other,
                diagnostic_gap_binary=hi-max(npeak, lo), diagnostic_gap_unique=hi-limit,
                cables=cable, spatial=spatial, temporal=temporal, shifts=shifts, outputs=responses)


def main(root):
    equations = json.loads((root / 'equations.json').read_text())
    need(equations['ok'] and equations['mode'] == 'all' and equations['checked_trials'] == 104, 'equations')
    union = {c: np.zeros(N) for c in labels}
    models = [measure(root, i, union) for i in ids]
    outputs = {c: result(y, 37 if c.startswith('shift') else 0) for c, y in union.items()}
    for group in ('ref', 'shift'):
        trials = {c: outputs[group+c] for c in cases}
        print(group, 'union', {c: t['fronts'] for c, t in trials.items()})
    for i, m in enumerate(models, 1):
        print(i, 'threshold, own peak, tick, strongest foil, binary and individual gaps',
              m['threshold'], m['target_peak'], m['target_peak_tick'], m['largest_foil'], m['foil_peak'],
              m['diagnostic_gap_binary'], m['diagnostic_gap_unique'])
    data = dict(models=models, combined=outputs, equations_max=equations['max_abs_error'])
    with (root / 'summary.json').open('x') as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write('\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
