"""Recompute the control series from the archived signals without a simulator."""
import csv
import hashlib
from iaf_controls import fields, grid, levels, rates
from project_controls import dest, np, plan, profiles, root


def rows(name):
    with (root/dest/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def times(data, hz):
    edges = np.flatnonzero(data['pulse'][:, 2])
    assert np.array_equal(edges, np.r_[hz//10:hz//10+hz//1000, 3*hz//10:3*hz//10+hz//1000])
    return (np.arange(len(data['pulse']))+1-edges[0])*1000/hz


def spikes(level, t):
    events = t[np.diff((level > 0).astype(int), prepend=0) == 1]
    return events[events > 0]


def test_projects():
    hashes = {(r['family'], int(r['Hz']), r['signal']): r['both_sha256'] for r in rows('Repeat')}
    metrics = {(r['family'], int(r['Hz']), r['profile']): r for r in rows('Measurements')}
    for family in plan['families']:
        name = family['name']
        for hz in plan['frequency_hz']:
            with np.load(root/dest/f'{name}-{hz}.npz') as data:
                t = times(data, hz)
                for k in data.files:
                    assert digest(data[k]) == hashes.pop((name, hz, k))
                for k in profiles(family):
                    v, level = data[k].T
                    row = metrics.pop((name, hz, k))
                    assert len(spikes(level, t)) == int(row['count'])
                    assert v[(t >= 5) & (t <= 100)].max() == float(row['peak_au'])
                    delta = (v-data['reference'][:, 0])[t > 0]
                    assert max(abs(delta)) == float(row['max_error_au'])
    assert not hashes and not metrics


def test_factorial():
    params = levels()
    records = {(int(r['Hz']), r['bits']): r for r in rows('IaF-Factorial')}
    for hz in rates:
        with np.load(root/dest/f'Factorial-{hz}.npz') as data:
            t = times(data, hz)
            for bits in grid:
                r = records.pop((hz, bits))
                assert digest(data[bits]) == r['both_sha256']
                for col, field, bit in zip(('Cm_F','TauM_s','VReset_au'), fields, bits):
                    assert float(r[col]) == float(params['C'+bit][field])
                events = spikes(data[bits][:, 1], t)
                assert len(events) == int(r['count'])
                assert np.array_equal(events, [float(x) for x in r['times_ms'].split(';') if x])
                if bits[0] == '1':
                    assert len(events) == 2*int(bits[1])
            if hz in plan['frequency_hz']:
                with np.load(root/dest/f'IaF-{hz}.npz') as src:
                    for key, label in [('000','C0'), ('111','C1'), ('pulse','pulse')]:
                        assert np.array_equal(data[key], src[label])
    assert not records


if __name__ == '__main__':
    test_projects()
    test_factorial()
    print('Project controls and IaF factorial passed')
