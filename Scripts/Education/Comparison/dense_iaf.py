"""Compare five native IaF paths against a common dense Simulink trace."""
from midpoint_results import readrows, events
from campaign import root, np, table
import gzip
import hashlib

folder = 'Results/Midpoint/Dense'
base = root / folder
samples = base.parent / 'Sampling'


def signal(block):
    key, = [r['key'] for r in readrows(base / 'ports.csv')
            if r['block'] == 'Paper2022/' + block and r['port'] == '1']
    raw = gzip.decompress((base / (key + '.csv.gz')).read_bytes())
    digest, = [r['sha256'] for r in readrows(base / 'Repeat.csv') if r['key'] == key]
    assert hashlib.sha256(raw).hexdigest() == digest
    return np.loadtxt(raw.splitlines(), delimiter=',').T


front, = events(*signal('Stimulus'))
tm, vm = signal('IaF')
tm = (tm - front) * 1000
jump, = tm[1:][(np.diff(vm) < -.02) & (tm[1:] > 0)]
summary, detail = [], []
for hz in (2000, 4000, 8000, 16000, 32000):
    control = np.loadtxt(base.parent / f'S4/Fig5-IaF-{hz}.csv.gz', delimiter=',', skiprows=1)
    for method in ('sequential', 'mid_m', 'legacy', 'lagged', 'midpoint'):
        prefix, log = ('IaF', 'Native') if method in ('sequential', 'mid_m') else ('Grid', 'Grid')
        data = np.loadtxt(samples / f'{prefix}-{method}-{hz}.csv.gz', delimiter=',', skiprows=1)
        checks = [r for r in readrows(samples / (log + '-Runs.csv'))
                  if int(r['Hz']) == hz and r['method'] == method and r['trial'] in ('1','2')]
        assert sorted(r['trial'] for r in checks) == ['1','2']
        assert all(hashlib.sha256(data.tobytes()).hexdigest() == r['numeric_sha256'] for r in checks)
        cols = [0,1,2,5,6,7]
        assert np.array_equal(data[:, cols], control[:, cols])
        if method == 'sequential':
            assert np.array_equal(data, control)
        x = data[data[:, 1] > 1e-8]
        t, p, level, a = x[:, 1:6][:, [0,2,3,4]].T
        assert len(t) == hz // 10 and t[-1] <= tm[-1] + 1e-8
        m = np.interp(t, tm, vm)
        spike, = np.flatnonzero(np.diff(level) > .5) + 1
        reset, = np.flatnonzero(np.diff(p) < -.02) + 1
        target = np.searchsorted(t, jump)
        spread = np.ptp([m, p, a], axis=0)
        worst = np.argmax(spread)
        summary.append([hz, method, jump, t[target], t[spike], t[reset], spike-target, reset-spike,
                        reset-target, t[worst], spread[worst], sum(spread > .0005)])
        for i in range(min(target, spike, reset)-1, max(target, spike, reset)+2):
            detail.append([hz, method, i-target, t[i], m[i], p[i], a[i], level[i], spread[i]])
        print(hz, method, spike-target, reset-spike, reset-target, round(spread[worst],7), sum(spread > .0005))
table(folder+'/IaFPaths', 'Hz method reset_matlab_ms target_ms spike_ms reset_ms spike_offset_ticks '
      'feedback_ticks reset_offset_ticks worst_ms maximum_au outside', summary)
table(folder+'/IaFSteps', 'Hz method offset_ticks end_ms matlab_au native_au reference_au level spread_au', detail)
