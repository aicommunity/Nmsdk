"""Reconstruct selected event trains, then compare reciprocal mean intervals."""
import csv
import gzip
import io
from functools import lru_cache
import numpy as np
import body_series as body
import linked_grid as links
import linked_edges as edges
import size_body as size
from model_selection import root, unique, check


@lru_cache(None)
def rows(path):
    with (root / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def stamps(text):
    return np.array([float(x) for x in text.split(';') if x])


def trains(r):
    g, c, hz = r['group'], r['case'], int(r['Hz'])
    a = rows('Model-History/Matched-Cases.csv')[int(r['anchor']) - 2]
    check((a['group'], a['case']) == (g, c), r)
    if r['publication'] == '2022':
        records = rows('Results/Table2022/Measurements.csv')
        models = ['MATLAB', 'Article', *r['native'].split()]
        return {k: stamps(unique([x for x in records if
                (x['group'], x['case'], x['profile'], x['Hz'], x['implementation']) ==
                (g, c, 'C2', r['Hz'], k)])['events_ms']) for k in models}
    if g.startswith('SizeD'):
        mode = r['series'].split('-')[1]
        port = unique([x for x in rows(size.folder + 'MATLAB/ports.csv')
                       if x['block'] == r['cell'] and x['port'] == '2'])
        data = gzip.decompress((size.out / 'MATLAB' / mode / (port['key'] + '.csv.gz')).read_bytes())
        m = size.events(*np.loadtxt(io.BytesIO(data), delimiter=',').T)
        with np.load(size.out / f'{g}-{c}-{hz}.npz') as raw:
            p, b = size.relay_events(raw, hz)
    elif g.startswith('Pace') or r['publication'] == '2015':
        motor = r['publication'] == '2015'
        m = body.events(*body.signal('016' if motor else '013', 9 if motor else 7,
                                     r['cell'].partition('/')[2], 1 if motor else 2))
        _, _, p, b = body.cpp(g, c, int(a['Ns']), hz)
    elif g in ('Pairs', 'Electric'):
        m = links.events(*links.matlab(a, 7, 1))
        if g == 'Electric':
            with np.load(links.out / g / f'{g}-{c}-{hz}.npz') as raw:
                p, b = links.relay_events(raw, hz)
        else:
            with np.load(links.out / f'Edges-{hz}.npz') as raw:
                p = edges.decode(raw[c], hz)[0]
            with np.load(links.out / f'Reference/{c[:-1]}-{hz}-cuts.npz') as raw:
                x = raw['samples']
            i = int(c.endswith('B'))
            starts = np.flatnonzero(np.diff(x[:, i + 2], prepend=0) > 0)
            b = starts / hz + x[starts, i + 4]
    elif g.startswith('FF'):
        folder = 'Results/N02-frequency/Grid64/'
        if g == 'FF50':
            data = [x for x in rows(folder + 'Body/Common/Events.csv') if x['cell'] == c and x['e'] == '9']
            m, p, b = [np.array([float(x[k]) for x in data]) for k in ('MATLAB_ms', 'PulseLib_ms', 'Article_ms')]
        else:
            text, = {x['matlab_events_ms'] for x in rows('Results/Inertia/Comparison.csv')
                     if (x['group'], x['cell'], x['series']) == (g, c, r['series'])}
            m = stamps(text)
            p, b = [np.array([float(x['ms']) for x in rows(folder + 'Events.csv')
                              if (x['group'], x['cell'], x['model']) == (g, c, k)])
                    for k in ('PulseLib', 'NArticleNeuron')]
        return dict(MATLAB=m, PulseLib=p, Article=b)
    elif g.startswith('Reset_'):
        mode = r['series'].split('-')[1]
        m = np.array([float(x['time_s']) for x in rows('Results/Multistate/Events.csv')
                      if (x['mode'], x['implementation']) == (mode, 'Simulink')])
        with np.load(root / f'Results/Multistate/{g}-{c}-{hz}.npz') as raw:
            p, b = links.relay_events(raw, hz)
    else:
        check(a['series'] == r['series'] and a['Hz'] == r['Hz'], r)
        left, right = [rows(a['table'])[int(a[k]) - 2] for k in ('native_row', 'reference_row')]
        for item, name in [(left, 'PulseLib'), (right, 'NArticleNeuron')]:
            check((item['series'], item['group'], item['cpp_Hz'], item['implementation']) ==
                  (r['series'], g, r['Hz'], name), item)
            check(item['cell'] == (r['cell'].partition('/')[2] if g == 'Multistate' else c), item)
        check(left['matlab_events_ms'] == right['matlab_events_ms'], r)
        return dict(MATLAB=stamps(left['matlab_events_ms']), PulseLib=stamps(left['cpp_events_ms']),
                    Article=stamps(right['cpp_events_ms']))
    return dict(MATLAB=m * 1000, PulseLib=p * 1000, Article=b * 1000)


def compare(r):
    if r['count'] == '':
        return 'unmeasured', None, []
    n = int(r['count'])
    series = trains(r)
    check(all(len(x) == n and np.all(np.isfinite(x)) and np.all(np.diff(x) > 0)
              for x in series.values()), (r['group'], r['case'], n, [len(x) for x in series.values()]))
    if n:
        gap = np.ptp(np.stack(list(series.values())), axis=0).max()
        check(abs(gap - float(r['max_event_ms'])) < 1e-7, (r['group'], r['case'], gap, r['max_event_ms']))
    detail = []
    for model, x in series.items():
        interval = (x[-1] - x[0]) / (n - 1) if n >= 2 else None
        detail.append([model, x[0] if n else None, x[-1] if n else None,
                       interval, 1000 / interval if interval else None])
    if n < 2:
        return 'single' if n else 'silent', None, detail
    rates = [x[-1] for x in detail]
    spread = 100 * (max(rates) / min(rates) - 1)
    return 'pass' if spread <= 1 else 'outside', spread, detail


def generate():
    data = rows('Model-History/Selection.csv')
    check(len({(r['group'], r['case']) for r in data}) == len(data) == 120, 'coverage')
    summary, detail = [], []
    for r in data:
        status, spread, values = compare(r)
        key = [r[k] for k in ('publication', 'group', 'case', 'series', 'Hz', 'count')]
        summary.append(key + [spread, status, r['max_event_ms'], r['max_curve_au'], r['curve_pass']])
        detail.extend([key + v for v in values])
    return summary, detail


if __name__ == '__main__':
    from collections import Counter
    summary, detail = generate()
    print(Counter(r[7] for r in summary))
    print(max((r[6], r[1], r[2]) for r in summary if r[6] is not None))
    for name, fields, data in [
            ('Frequency', 'spread_pct status max_event_ms max_curve_au curve_pass', summary),
            ('Frequency-Detail', 'implementation first_ms last_ms mean_interval_ms frequency_Hz', detail)]:
        with (root / f'Model-History/{name}.csv').open('w', encoding='utf-8-sig', newline='') as f:
            out = csv.writer(f, lineterminator='\n')
            out.writerow(('publication group case series cpp_Hz count ' + fields).split())
            out.writerows(data)
