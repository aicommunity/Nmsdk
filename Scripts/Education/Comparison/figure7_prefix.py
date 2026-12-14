"""Can a common duration count Fig. 7b spikes without discarding the onset?"""
from figure7_bounds import datasets, root, json, np, table


def main():
    spec = json.loads((root / 'Experiments/size-2015.json').read_text())
    target = spec['figure7b_counts']
    assert target == [7, 5, 4, 3, 2]
    results = []
    for key, trains in datasets():
        counts = list(map(len, trains))
        if any(m < n for m, n in zip(counts, target)):
            results.append([*key, *counts, 'insufficient', *([''] * 7)])
            continue
        a, b = trains[0], trains[-1]
        assert len(b) >= 3
        gap = a[6] - b[2]
        aligned = (a[6] - a[0]) - (b[2] - b[0])
        # Each event can move by eps, hence 2 eps or 4 eps per contrast.
        eps = min(gap / 2, aligned / 4)
        assert eps > .25
        for anchor in (0, 1):
            times = [t - anchor*t[0] for t in trains]
            # Independent enumeration of every distinct prefix count vector.
            for end in np.unique(np.concatenate(times)):
                assert [np.count_nonzero(t <= end) for t in times] != target
        results.append([*key, *counts, 'order', a[0], a[6], b[0], b[2], gap, aligned, eps])
    valid = [r for r in results if r[9] == 'order']
    assert len(results) == 52 and len(valid) == 38
    print(np.min([r[-3:] for r in valid], axis=0))
    table('Results/2015/Figure7-Prefix',
          'version group method Hz N1 N2 N3 N4 N6 reason L1_first_ms L1_seventh_ms '
          'L6_first_ms L6_third_ms input_gap_ms first_gap_ms uncertainty_bound_ms', results)


if __name__ == '__main__':
    main()
