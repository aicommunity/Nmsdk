"""Audit row alignment of the separate, incomplete dendrite table.

All estimates in this file are from a passive calculation. They never
supply inputs or targets to the console or the primary comparisons.
"""

import numpy as np
from cold_archive import draft, draft_title, origin_samples, sheet
from cold_panel import pattern
from train_prediction import learn, peak


def align(measured, predicted):
    # Monotone alignment to a subsequence, minimizing total absolute segment error.
    # A missing entry costs nothing, but every measured row must be used.
    n, m = len(measured), len(predicted)
    cost = np.full((n + 1, m + 1), 1000000, dtype=int)
    back = np.zeros((n + 1, m + 1), dtype=bool)
    cost[0, :] = 0
    for i, x in enumerate(measured, 1):
        for j, y in enumerate(predicted, 1):
            use = cost[i - 1, j - 1] + sum(abs(u - v) for u, v in zip(x, y))
            back[i, j] = use < cost[i, j - 1]
            cost[i, j] = min(use, cost[i, j - 1])
    assert n <= m
    ids = []
    i, j = n, m
    while i:
        if back[i, j]:
            ids.append(j)
            i -= 1
        j -= 1
    return ids[::-1]


def compatible_tick(index, D):
    # During uninterrupted growth at step n, there are n segments
    # and max(n-1,1) synapses. At the sign crossing, compare both
    # absolute differences in double, using a single clock for all inputs.
    t = origin_samples()
    x = pattern(str(index))

    def front(i):
        u = 0.1 + np.floor(x[i] * 10000 + 0.5) / 10000
        h = int(u * 2000)
        return h + (((t + h) / 2000.0 - t / 2000.0) < u).astype(int)

    cal = front(4)
    valid = np.ones(len(t), dtype=bool)
    for i in range(4):
        f = front(i)
        prev = np.zeros(len(t))
        d = np.zeros(len(t), dtype=int)
        for n in range(1, 27):
            now = t + (n - 1) * 1333
            dt = (now + cal + 1 + peak(1, 1)[0]) / 2000.0 - (
                now + f + n + peak(n, max(1, n - 1))[0]
            ) / 2000.0
            reached = (d == 0) & (dt <= 0)
            d[reached] = n - ((abs(dt[reached]) > abs(prev[reached])) & (n > 1)).astype(
                int
            )
            prev = dt
            if np.all(d):
                break
        valid &= d == D[i]
    return int(t[valid][0]) if valid.any() else None


def audit():
    v = sheet(draft, draft_title)
    assert [j for j in range(1, 151) if v.get("L" + str(j + 1))] == list(range(1, 111))
    assert sum(bool(v.get("W" + str(i))) for i in range(2, 152)) == 1
    original = [[int(v[c + str(j + 1)]) for c in "LMNOP"] for j in range(1, 111)]
    pred = []
    for j in range(1, 151):
        x = pattern(str(j))
        assert int(v["A" + str(j + 1)]) == j
        assert (
            max(abs(u - float(v[c + str(j + 1)])) for u, c in zip(x, "BCDEF")) < 1e-16
        )
        pred.append(learn(None, np.array(x).round(4), 1, 1333)[-1]["graph"][:5])
    indices = align(original, pred)
    latest = [151 - u for u in reversed(align(original[::-1], pred[::-1]))]
    result = []
    for i, (x, j) in enumerate(zip(original, indices)):
        result.append(
            {
                "sheet_row": i + 2,
                "listed_id": i + 1,
                "recorded_D": x,
                "listed_id_estimate": pred[i],
                "first_candidate": j,
                "last_candidate": latest[i],
                "candidate_estimate": pred[j - 1],
                "candidate_clock_ticks": compatible_tick(j, x),
            }
        )
    return result
