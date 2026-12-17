"""Independent, pre-spike discrete response check for the specific passive Iris model.

The two ionic channels have opposite unit rest voltages, equal time constants
and zero feedback up to threshold. A single isolated impulse drives each branch.
This calculation is not used by the GUI, by training, or as a source of reference bits.
"""

import csv
import functools
import json
from pathlib import Path

import numpy as np
from author_data import author

folder = Path("Bin/Configs/StructTrainAutoPreset/iris-mean")
delays = np.loadtxt(folder / "input_data.txt")
obs = Path("Docs/GUI/ExperimentCatalog/Results")
answers = json.loads((obs / "answers.json").read_text("utf8"))
truth = np.arange(150) // 50 == 1


def bits(b):
    return "".join(map(str, np.asarray(b, dtype=int)))


@functools.lru_cache(None)
def kernel(n, s):
    z = [0.0] * (n + 1)
    response = []
    p = 0.0
    for i in range(1334):
        p += (1 - p) / 2 if i < 2 else -p / 10
        g = 0.01 * (1000 / 86 + s - 1) * p
        z[0] += 0.05 * (1 + g) * (g - (1 + g) * z[0])
        for j in range(1, len(z)):
            z[j] += 0.05 * (z[j - 1] - z[j])
        response.append(z[-1])
    return np.array(response)


def fronts(start=0, stimuli=delays, period=1334):
    t = np.arange(150)[:, None] * period + int(start)
    offsets = stimuli + 0.1
    k = (offsets * 2000).astype(int)
    return k + (((t + k) * 500 / 1e6 - t * 500 / 1e6) < offsets)


def response(D, S, start=0, stimuli=delays, lag=0, period=1334):
    steps = np.arange(period)
    assert len(D) == len(S) == 5 and 1 <= period <= 1334
    v = np.zeros((150, len(steps)))
    first = fronts(start, stimuli, period)
    for i, (l, k) in enumerate(zip(D, S)):
        t = steps[None, :] - first[:, i, None] - lag * l
        v += np.where(t >= 0, kernel(l, k)[t], 0.0)
    return v / 5


def compare():
    archived = list(author())
    series = []
    for i, r in enumerate(
        csv.DictReader((obs / "epochs.csv").open(encoding="utf-8-sig"))
    ):
        current = answers[i]
        for label, prefix, key in [
            ("current", "", "answers"),
            ("old", "archive_", "archive"),
            ("paper", "", "bits"),
        ]:
            if label == "paper" and i == 14:
                continue
            if label == "paper":
                D, S, actual = (archived[i][key] for key in ("D", "S", "bits"))
            else:
                D, S = [list(map(int, r[prefix + z].split())) for z in ("D", "S")]
                actual = current[key]
            if label == "old" and i == 14:
                S[0] = 4
            start = 0 if i == 14 else i * (155 * 1334 + 1) + 5 * 1334 + 1
            m = response(D, S, start).max(axis=1)
            pred = bits(m > 0.0115)
            series.append(
                {
                    "stage": i + 1 if i < 14 else "mean",
                    "version": label,
                    "D": D,
                    "S": S,
                    "observed": actual,
                    "estimated": pred,
                    "mismatch": [
                        j + 1 for j, (x, y) in enumerate(zip(actual, pred)) if x != y
                    ],
                    "errors": sum(int(x) != v for x, v in zip(actual, truth.tolist())),
                    "estimated_errors": int(((m > 0.0115) != truth).sum()),
                }
            )
    return series


def reconstruction():
    # One forward difference per segment is the alternative to in-place propagation.
    # Count disagreement with the authors, without optimizing any parameter.
    result = []
    for i, r in enumerate(author()):
        start = i * (155 * 1334 + 1) + 5 * 1334 + 1
        for test, t0, x, lag in [
            ("same_clock", start, delays, 0),
            ("reset", 0, delays, 0),
            ("rounded4", start, delays.round(4), 0),
            ("lag", start, delays, 1),
            ("lag4", start, delays.round(4), 1),
            ("historical", (i * 155 + 5) * 1333 + i + 1, delays.round(4), 1),
        ]:
            wave = response(
                r["D"], r["S"], t0, x, lag, 1333 if test == "historical" else 1334
            )
            peak = wave.max(axis=1)
            observed = np.array(list(r["bits"]), int)
            estimate = peak > 0.0115
            # Best possible threshold is only a lower bound, never a new reference.
            candidates = np.unique(np.r_[0.0, peak])
            floor = (
                ((peak[None, :] > candidates[:, None]) != observed).sum(axis=1).min()
            )
            result.append(
                {
                    "stage": i + 1,
                    "test": test,
                    "bits": bits(estimate),
                    "errors": int(sum(estimate != truth)),
                    "flips": int(sum(estimate != observed)),
                    "floor": int(floor),
                    "max_gap": float(
                        max(abs(peak[estimate != observed] - 0.0115), default=0)
                    ),
                }
            )
    return result


if __name__ == "__main__":
    for row in compare():
        print(
            row["stage"],
            row["version"],
            row["errors"],
            row["estimated_errors"],
            len(row["mismatch"]),
            row["mismatch"][:4],
        )
