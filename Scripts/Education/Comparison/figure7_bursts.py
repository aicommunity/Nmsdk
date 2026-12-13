"""Test frequency estimates over every contiguous burst compatible with Fig. 7b."""
from figure7_bounds import datasets, root, json, np, table
from collections import Counter


def estimates(t, eps):
    gaps = np.diff(t)
    assert min(gaps) > 2 * eps
    # The span has just two endpoints. For the mean of reciprocals,
    # relaxing shared endpoints gives conservative outer bounds.
    for shift in (0, 2 * eps, -2 * eps):
        yield (1000 * len(gaps) / (t[-1] - t[0] + shift),
               np.mean(1000 / (gaps + shift)))


def scan(trains, target, freq, extra, eps):
    for ns, t, count, hz, tol in zip([1, 2, 3, 4, 6], trains, target, freq,
                                     [.5, .05, .05, .05, .05], strict=True):
        n = count + extra
        for start in range(len(t) - n + 1):
            block = t[start:start + n]
            for method, (v, lo, hi) in zip(('inverse_mean', 'mean_inverse'),
                                           zip(*estimates(block, eps))):
                assert lo <= v <= hi
                yield [ns, n, start, method, hz, tol, v, lo, hi,
                       abs(v - hz) <= tol, lo <= hz + tol and hi >= hz - tol]


def main():
    values, lower, upper = estimates(np.array([0., 10., 30.]), .25)
    assert values == (2000 / 30, 75.) and lower[0] == 2000 / 30.5
    assert upper[0] == 2000 / 29.5
    spec = json.loads((root / 'Experiments/size-2015.json').read_text())
    target, freq = spec['figure7b_counts'], spec['figure7a_hz']
    details, summary = [], []
    for key, trains in datasets():
        for extra, unit in enumerate(('spikes', 'intervals')):
            candidates = list(scan(trains, target, freq, extra, .25))
            details.extend([*key, unit, *r] for r in candidates)
            for method in ('inverse_mean', 'mean_inverse'):
                by_method = [r for r in candidates if r[3] == method]
                sets = [{r[0] for r in by_method if r[i]} for i in (-2, -1)]
                assert sets[0] <= sets[1]
                missing = sorted({1, 2, 3, 4, 6} - sets[1])
                summary.append([*key, unit, method, len(by_method), len(sets[0]),
                                len(sets[1]), ' '.join(map(str, missing))])
    assert len(summary) == 208
    header = 'version group implementation Hz unit '
    prefix = 'Results/2015/Figure7-Burst'
    table(prefix + 's', header + 'Ns spikes skip estimator target_Hz tolerance_Hz estimate_Hz lower_Hz upper_Hz match possible', details)
    table(prefix + 'Summary', header + 'estimator blocks matched_cells possible_cells excluded_Ns', summary)
    print(len(details), Counter((r[4], r[5], r[8]) for r in summary))
    print(Counter(r[9] for r in summary).most_common(5))


if __name__ == '__main__':
    main()
