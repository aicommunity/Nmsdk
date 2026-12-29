"""Replay U05 subthreshold traces and compute the equal-delay A/H control.

Usage: python3 equations.py DIR   (Python 3.10+, NumPy, SciPy)
DIR may contain any subset of the 28 model directories, or be one itself.
Writes equations.json and ablation.json in DIR. Exit 0 means the traces
agree, 1 means a numerical or output mismatch, 2 means invalid input or I/O.
"""
import argparse
import csv
import json
import re
import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.signal import lfilter


HZ = 20_000
TICKS = 1600
WIDTH = 20
TAU_TICKS = 0.001 * HZ
RM, RS, CAPACITY = 10e6, 86e6, 25e-12
ALPHA = 1.0 / (HZ * RM * CAPACITY)
TOL = 1e-10
BRANCHES = 6
ADDRESSES = (12, 73)
MODEL = re.compile(r"[IFDSRAH]0[1-4]")
FIELDS = ["v", "out", *(f"soma{i}" for i in range(1, BRANCHES + 1))]
HEADER = ["trial", "tick", "a", "b", *FIELDS]


class Branch(NamedTuple):
    address: int
    target_lag: int
    length: int
    contacts: int
    delay: int


def read_paths(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.reader(src, delimiter="\t"))
    if len(rows) != BRANCHES or any(len(row) != 5 for row in rows):
        raise ValueError("paths.tsv: expected six rows with five fields each")
    paths = [Branch(*map(int, row)) for row in rows]
    for branch in paths:
        if not (branch.address in ADDRESSES and 0 <= branch.target_lag < TICKS
                and 1 <= branch.length <= 144 and 1 <= branch.contacts <= 8
                and branch.delay >= 0):
            raise ValueError(f"paths.tsv: invalid path {branch}")
    return paths


def read_trials(path):
    # Index by (trial, tick), independent of the order of presentation.
    data, seen, skipped = {}, {}, set()
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        if next(reader, None) != HEADER:
            raise ValueError("trace.tsv: unexpected header")
        for row in reader:
            if not row or not row[0]:
                raise ValueError(f"trace.tsv:{reader.line_num}: missing trial")
            name = row[0]
            if name.startswith("fire"):
                skipped.add(name)
                continue
            if len(row) != len(HEADER):
                raise ValueError(f"trace.tsv:{reader.line_num}: expected {len(HEADER)} columns")
            if name not in data:
                data[name] = np.empty((TICKS, len(HEADER) - 2), dtype=np.float64)
                seen[name] = np.zeros(TICKS, dtype=bool)
            tick = int(row[1])
            if not 0 <= tick < TICKS or seen[name][tick]:
                raise ValueError(f"{name}: invalid or repeated tick {tick}")
            data[name][tick] = row[2:]
            seen[name][tick] = True
    if not data:
        raise ValueError("trace.tsv: no subthreshold trials")
    for name, trace in data.items():
        if not seen[name].all():
            raise ValueError(f"{name}: missing tick {int(np.argmin(seen[name]))}")
        if not np.isfinite(trace).all():
            raise ValueError(f"{name}: nonfinite value")
        levels = trace[:, :2]
        if not ((levels == 0) | (levels == 1)).all():
            raise ValueError(f"{name}: nonbinary generator level")
    return data, sorted(skipped)


@lru_cache(maxsize=256)
def tip_response(levels, contacts):
    # The complete level sequence is part of the cache key. All synapses
    # share the same generator, but their conductances add before integration.
    # In NPulseMembrane.SumPotential the resting channels (-1,+1) cancel.
    # With no feedback or inhibition, x = ExcChannel.Output + 1.
    rho = x = 0.0
    previous = stop = 0
    wave = np.empty(TICKS)
    for tick, high in enumerate(levels):
        if high and not previous:
            stop = tick + WIDTH
        previous = high
        rho += (float(tick < stop) - rho) / TAU_TICKS
        z = (RM / RS) * contacts * rho
        x += ALPHA * (1.0 + z) * (z - (1.0 + z) * x)
        wave[tick] = x
    return wave


@lru_cache(maxsize=512)
def soma_response(levels, length, contacts):
    # L - 1 passive dendritic sections and one soma. The predecessor
    # contributes on this same tick: y[k] = .2*x[k] + .8*y[k-1].
    wave = tip_response(levels, contacts)
    for _ in range(length):
        wave = lfilter([ALPHA], [1.0, ALPHA - 1.0], wave)
    return wave


def predict(paths, levels, equal_delay=False):
    # Each trial starts at rest. A zero-padded input delay therefore shifts
    # its complete causal response by exactly the same number of ticks,
    # even with nonlinear synaptic shunting. Never wrap the tail around.
    # Only the actual lengths, contact counts and delays are used here.
    somas = np.zeros((BRANCHES, TICKS))
    for row, branch in zip(somas, paths, strict=True):
        delay = 1 if equal_delay else branch.delay
        if delay < TICKS:
            response = soma_response(levels[branch.address], branch.length, branch.contacts)
            row[delay:] = response[:TICKS - delay]
    # LTZoneThreshold averages the six sums of channel potentials. No
    # spike at threshold 1 means zero feedback throughout this replay.
    v = somas.mean(axis=0)
    if not np.isfinite(somas).all() or v.max() >= 1.0:
        raise ValueError("reference no longer finite and subthreshold")
    return v, somas


def peaks(name, v):
    offset = 37 if name.startswith("shift") else 0
    lo, hi = 520 + offset, 1020 + offset
    result = {"window": [lo, hi]}
    for label, start, stop in (("before", 0, lo), ("inside", lo, hi + 1),
                               ("after", hi + 1, TICKS), ("peak", 0, TICKS)):
        tick = start + int(np.argmax(v[start:stop]))
        result[label] = float(v[tick])
        result[label + "_tick"] = tick
    return result


def check_model(folder):
    paths = read_paths(folder / "paths.tsv")
    data, skipped = read_trials(folder / "trace.tsv")
    trials, worst, ablation = {}, {}, {}
    for name, trace in sorted(data.items()):
        levels = {address: trace[:, i].astype(np.uint8).tobytes()
                  for i, address in enumerate(ADDRESSES)}
        v, somas = predict(paths, levels)
        expected = np.vstack((v, np.zeros(TICKS), somas))
        observed = trace[:, 2:].T
        errors = np.abs(observed - expected)
        maxima = {}
        for index, field in enumerate(FIELDS):
            tick = int(errors[index].argmax())
            error = float(errors[index, tick])
            maxima[field] = error
            if field not in worst or error > worst[field]["error"]:
                worst[field] = dict(trial=name, tick=tick, error=error,
                                    observed=float(observed[index, tick]),
                                    expected=float(expected[index, tick]))
        largest = max(maxima.values())
        trials[name] = {"ok": largest <= TOL and maxima["out"] == 0.0,
                        "max_abs_error": largest, "by_field": maxima}
        if folder.name[0] in "AH":
            control_v, _ = predict(paths, levels, equal_delay=True)
            ablation[name] = peaks(name, control_v)
    summary = {"ok": all(row["ok"] for row in trials.values()),
               "paths": [p._asdict() for p in paths], "skipped_fire": skipped,
               "checked_trials": len(trials), "checked_ticks": len(trials) * TICKS,
               "max_abs_error": max(row["max_abs_error"] for row in trials.values()),
               "max_by_field": {k: row["error"] for k, row in worst.items()},
               "worst_by_field": worst, "trials": trials}
    return summary, ablation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory.resolve()
    if not root.is_dir():
        parser.error("expected a trace directory")
    folders = sorted(p for p in root.iterdir() if p.is_dir() and MODEL.fullmatch(p.name))
    if not folders and MODEL.fullmatch(root.name):
        folders = [root]
    results, controls, errors = {}, {}, {}
    if not folders:
        errors["directory"] = "no U05 model directories found"
    for folder in folders:
        try:
            results[folder.name], ablation = check_model(folder)
            if ablation:
                controls[folder.name] = {"trials": ablation}
        except (OSError, ValueError, csv.Error) as exc:
            errors[folder.name] = str(exc)
    status = 2 if errors else int(any(not item["ok"] for item in results.values()))
    report = {"ok": status == 0, "tolerance": TOL, "out_tolerance": 0.0,
              "ticks_per_trial": TICKS, "checked_models": len(results),
              "checked_trials": sum(item["checked_trials"] for item in results.values()),
              "checked_ticks": sum(item["checked_ticks"] for item in results.values()),
              "max_abs_error": max((item["max_abs_error"] for item in results.values()), default=None),
              "max_by_field": {k: max((m["max_by_field"][k] for m in results.values()), default=None)
                               for k in FIELDS},
              "models": results, "errors": errors}
    diagnostic = {"method": "calculated_equal_delay", "delay_ticks": 1,
                  "native_replay_ok": status == 0, "models": controls}
    try:
        for filename, output in (("equations.json", report), ("ablation.json", diagnostic)):
            (root / filename).write_text(json.dumps(output, indent=2, allow_nan=False) + "\n",
                                         encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"{root}: {exc}", file=sys.stderr)
        return 2
    print("models", len(results), "trials", report["checked_trials"],
          "max error", report["max_abs_error"], "exit", status)
    for model, message in errors.items():
        print(f"{model}: {message}", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
