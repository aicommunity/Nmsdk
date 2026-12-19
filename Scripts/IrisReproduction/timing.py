"""Sensitivity of spike decisions to the clock implementation.
No optimization of individual fronts. See README for the exploratory nature of this screen."""

import json
from pathlib import Path

import numpy as np
import transfer as m

x = m.delays.round(4)
a = list(m.author())
stage = np.arange(14)[:, None, None]
row = np.arange(150)[None, :, None]
ofs = x + 0.1
k = (ofs * 2000).astype(int)[None, :, :]


def fronts(meth, period, gap):
    t = (stage * 155 + row + 5) * period + (stage + 1) * gap
    if meth == "us":
        z = (t + k) * 500 / 1e6 - t * 500 / 1e6
    if meth == "mul":
        z = (t + k) * 0.0005 - t * 0.0005
    if meth == "sum":
        z = (t + k) * 0.0005
        return k + (z < t * 0.0005 + ofs)
    if meth == "sumus":
        z = (t + k) / 2000
        return k + (z < t / 2000 + ofs)
    if meth == "cumulative":
        T = np.arange(1, (14 * 155 + 2) * period + 1)
        T = np.concatenate([[0], np.cumsum(np.ones(T.size) * 0.0005)])
        z = T[t + k] - T[t]
    return k + (z < ofs)


cases = [
    (meth, period, gap)
    for meth in ["us", "mul", "sum", "sumus", "cumulative"]
    for period in (1334, 1333)
    for gap in (1, 0)
]
t = np.array([fronts(*args) for args in cases])
mismatch = [[] for _ in cases]
for i, r in enumerate(a):
    for j in range(150):
        variants, ind = np.unique(t[:, i, j, :], axis=0, return_inverse=True)

        def peak(tt, r=r):
            terms = []
            for n, count, tick in zip(r["D"], r["S"], tt):
                first = int(tick) + n
                terms.append(np.pad(m.kernel(n, count)[: 1334 - first], (first, 0)))
            return sum(terms).max() / 5

        decisions = np.array([peak(v) > 0.0115 for v in variants])
        for c in np.flatnonzero(decisions[ind] != int(r["bits"][j])):
            mismatch[c].append((i + 1, j + 1))

result = [
    {
        "clock": key[0],
        "period": key[1],
        "transition": key[2],
        "mismatches": len(diff),
        "stage_and_object": diff,
    }
    for key, diff in zip(cases, mismatch)
]
assert [
    v["mismatches"] for v in result if v["clock"] == "us" and v["transition"] == 1
] == [1, 0]
Path("Reports/StructTrainClassic/EremenkoReproduction/timing.json").write_text(
    json.dumps(result, indent=1) + "\n", encoding="utf8", newline="\n"
)
