"""Independent pre-threshold calculation for the 5-input, passive Iris learner.

Only the two input rows, acquisition clock and neuron constants enter the
calculation. No archived graph, recognition result or classification label is used.
"""

from functools import lru_cache

import numpy as np
from transfer import bits, delays, fronts, kernel, response


@lru_cache(None)
def peak(length, count):
    wave = kernel(length, count)
    return int(np.argmax(wave)), float(wave.max())


def direction(value):
    return int(value > 0) - int(value < 0)


def better(change, prev):
    return change * prev < 0 and abs(change) <= abs(prev)


def learn(seed, pattern, order, period, tests=150, epochs=14):
    cold = seed is None
    d, s = ([1] * 5, [1] * 5) if cold else (seed[:5].copy(), seed[5:].copy())
    dd, ds = [0] * 5, [0] * 5
    error_t, error_a = [0] * 5, [0] * 5
    target = peak(1, 1)[1]
    result = []
    for e in range(1 if cold else epochs):
        start = e * ((5 + tests) * period + 1)
        first = fronts(start, np.broadcast_to(pattern, (150, 5)))[0].tolist()
        if e:
            ds = [1] * 4 + [0]
        for j in range(80 if cold else 5):
            if cold or j == 0:
                d = [max(1, n + step) for n, step in zip(d, dd)]
            s = [max(1, n + step) for n, step in zip(s, ds)]
            info = [peak(n, k) for n, k in zip(d, s)]
            tick = [t + order * n + v[0] + j * 1333 for t, n, v in zip(first, d, info)]
            amp = [a for _, a in info]
            for i in range(4):
                t = tick[4] - tick[i]
                a = target - amp[i]
                repeated = bool(e or j)
                if t == 0 or (repeated and (dd[i] == 0 or better(t, error_t[i]))):
                    dd[i] = 0
                else:
                    dd[i] = direction(t)
                locked = dd[i] == 0 or (not cold and j > 0)
                if (
                    repeated
                    and locked
                    and (ds[i] == 0 or abs(a) <= 5e-6 or better(a, error_a[i]))
                ):
                    ds[i] = 0
                else:
                    ds[i] = direction(a)
                error_t[i] = t
                error_a[i] = a
            result.append(
                {
                    "stage": 0 if cold else e + 1,
                    "iteration": j + 1,
                    "graph": d + s,
                    "times": [v + start for v in tick],
                    "amp": amp,
                    "dd": dd[:],
                    "ds": ds[:],
                }
            )
            # ExperimentNum=2 sets CalculateMode=1. The fifth presentation still runs after convergence.
            if cold and not any(dd + ds):
                return result
    assert not cold
    return result


def predict(order=1, period=1333, rounded=True, tests=150, seed_order=None, first=51):
    x = delays.round(4) if rounded else delays
    cold = learn(
        None, x[first - 1], order if seed_order is None else seed_order, period
    )
    replay = (
        learn(cold[-1]["graph"], x[60], order, period, tests=tests)
        if first == 51
        else []
    )
    return cold, replay


def recognize(rows, order, period, rounded):
    x = delays.round(4) if rounded else delays
    result = []
    # Five learning windows are followed by one transition tick before testing.
    for e, row in enumerate(rows[4::5]):
        g = row["graph"]
        t = (155 * e + 5) * period + e + 1
        values = response(g[:5], g[5:], t, x, order, period)
        result.append(bits(values.max(axis=1) > 0.0115))
    return result
