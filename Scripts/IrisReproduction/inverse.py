"""Predict the frozen graph from a target, never from recognition accuracy."""

from functools import lru_cache

import numpy as np
from transfer import bits, delays, fronts, kernel, response, truth


@lru_cache(None)
def strength(n):
    target = kernel(1, 1).max()
    # Find the two adjacent integer counts bracketing the single segment response.
    s = 1
    while s < 64 and kernel(n, s).max() < target:
        s += 1
    return min(
        {max(1, s - 1), s},
        key=lambda count: (abs(kernel(n, count).max() - target), count),
    )


def structure(x, lag=1):
    onset = fronts(0, np.broadcast_to(x, (150, 5)))[0]
    target = onset[-1] + kernel(1, 1).argmax() + lag

    def cost(n):
        return kernel(n, strength(n)).argmax() + n * lag

    D = [min(range(1, 25), key=lambda n: abs(int(t) + cost(n) - target)) for t in onset]
    return D, [strength(n) for n in D]


def mean():
    D, S = structure((delays[50] + delays[60]) / 2)
    assert D == [12, 16, 11, 12, 1] and S == [22, 27, 21, 22, 1]
    result = response(D, S, 0, delays.round(4), 1, 1333).max(axis=1) > 0.0115
    return {
        "D": D,
        "S": S,
        "bits": bits(result),
        "fp": int(sum(result & ~truth)),
        "fn": int(sum(truth & ~result)),
    }


if __name__ == "__main__":
    print(mean())
    for x in [delays[50], delays[60], (delays[50] + delays[60]) / 2]:
        print(structure(x), structure(x.round(4)))
