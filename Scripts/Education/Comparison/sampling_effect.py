"""Hold a dense Simulink trace fixed and vary only the exported time grid."""
from midpoint_results import Stored, events, readrows
from matlab2022 import mapping
from campaign import root, table, np
import gzip
import hashlib

folder = 'Results/Midpoint/Dense'
base = root / folder
original = Stored()
hashes = {r['key']: r['sha256'] for r in readrows(base / 'Repeat.csv')}
dense = {}
for r in readrows(base / 'ports.csv'):
    key = r['key']
    raw = gzip.decompress((base / (key + '.csv.gz')).read_bytes())
    assert hashlib.sha256(raw).hexdigest() == hashes[key]
    dense[r['block'].partition('/')[2], int(r['port'])] = np.loadtxt(raw.splitlines(), delimiter=',').T


def aligned(fetch, source, name, port):
    front, = events(*fetch(source, 1))
    tx, u = fetch(name, port)
    t = (tx - front) * 1000
    assert np.all(np.diff(t) >= 0) and t[0] <= 0 and t[-1] >= 100 - 1e-8
    return t, u


rows = []
for group, cell, name, port, source, variant in mapping(True):
    if variant != 'paper':
        continue
    t, u = aligned(original.read, source, name, port)
    td, ud = aligned(lambda n, k: dense[n, k], source, name, port)
    for hz in (8000, 16000, 32000):
        data = np.loadtxt(base.parent / f'S4/{group}-{cell}-{hz}.csv.gz', delimiter=',', skiprows=1)
        data = data[(data[:, 1] > 1e-8) & (data[:, 1] <= 100 + 1e-8)]
        x, p, a = data[:, [1, 3, 5]].T
        assert len(x) == hz // 10
        lo = max(0, np.searchsorted(t, x[0], side='right') - 1)
        hi = min(len(t), np.searchsorted(t, x[-1], side='right') + 1)
        knots = t[lo:hi]
        assert td[0] <= knots[0] + 1e-8 and knots[-1] <= td[-1] + 1e-8
        coarse = np.interp(x, t, u)
        fine = np.interp(x, td, ud)
        projected = np.interp(x, knots, np.interp(knots, td, ud))
        sampling = projected - fine
        residual = coarse - projected
        delta = coarse - fine
        assert np.allclose(delta, sampling + residual, rtol=0, atol=1e-15)
        i = np.argmax(abs(delta))
        errors = [np.ptp([m, p, a], axis=0).max() for m in (coarse, projected, fine)]
        rows.append([group, cell, hz, len(knots), x[i], delta[i], sampling[i], residual[i],
                     max(abs(sampling)), max(abs(residual)), *errors])
assert len(rows) == 108
table(folder + '/SamplingEffect',
      'group cell Hz knots worst_ms difference_au sampling_au residual_au max_sampling_au '
      'max_residual_au original_spread_au projected_spread_au dense_spread_au', rows)
for hz in (8000, 16000, 32000):
    subset = [r for r in rows if r[2] == hz]
    print(hz, [sum(int(r[j] <= .0005) for r in subset) for j in (-3,-2,-1)])
    for r in subset:
        if (r[-3] <= .0005) != (r[-1] <= .0005):
            print(r[:2], ' '.join(f'{v:.6g}' for v in r[4:]))

wave = readrows(base / 'Waveforms.csv')
for r in readrows(base / 'SamplingEffect.csv'):
    for label in ('original', 'dense'):
        group = [float(v['maximum_au']) for v in wave if v['solver_grid'] == label
                 and all(v[k] == r[k] for k in ('group', 'cell', 'Hz'))]
        assert len(group) == 3 and max(group) == float(r[label + '_spread_au'])
    assert (float(r['original_spread_au']) <= .0005) == (float(r['projected_spread_au']) <= .0005)
print('Verified all 108 classifications against the original grids.')
