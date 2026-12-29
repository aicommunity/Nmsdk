"""Independent replay of the subthreshold NSPNeuronGen traces in U04.

Python 3.10+, standard library only. Pass the trace directory for m01..m04
or a single mNN.tsv for debugging. Both modes write equations.json next to
the traces. Exit 0 for agreement, 1 for a mismatch, 2 for invalid input/I/O.
The only stimuli used below are the recorded levels a,b. Neither the target
delays nor any recorded internal potential enters the forward calculation.
"""
import argparse
import csv
import json
import math
import sys
from itertools import groupby
from pathlib import Path


HZ = 20_000
TICKS = 1600
WIDTH = 20
TAU_TICKS = 0.001 * HZ  # secretion and dissociation
RM, RS, CAPACITY = 10e6, 86e6, 25e-12
ALPHA = 1.0 / (HZ * RM * CAPACITY)
TOL = 1e-10
ADDRESSES = (12, 73)
BRANCHES = 6
STAGES = ("tip", "base", "soma")
FIELDS = ["raw", "v", "out"] + [
    f"{stage}{i}" for i in range(1, BRANCHES + 1) for stage in STAGES
]
HEADER = ["trial", "tick", "a", "b", *FIELDS]


def paths_for(path):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.reader(src, delimiter="\t"))
    if len(rows) != BRANCHES or any(len(row) != 3 for row in rows):
        raise ValueError(f"{path.name}: expected six address, delay, length triples")
    paths = []
    for row in rows:
        address, delay, length = map(int, row)
        if address not in ADDRESSES or not 0 <= delay < TICKS or not 1 <= length <= TICKS:
            raise ValueError(f"{path.name}: invalid path {row}")
        paths.append((address, delay, length))
    return paths


def tip_response(levels):
    # NPulseSynapseCommon::ACalculate + NPulseSynapse::ACalculate2.
    # A rising edge starts a 20-tick pulse, including the current tick.
    # NPulseChannel::AReset gives -1 and +1 for the two resting channels.
    # With no inhibition or output spikes the second one stays at +1.
    # In SumPotential coordinates x = 1 + ExcChannel.Output, the tip
    # drive is z = Rm*G and the time constant is Rm*C/(1+z).
    rho = x = 0.0
    previous = stop = 0
    wave = []
    for tick, level in enumerate(levels):
        if level and not previous:
            stop = tick + WIDTH
        previous = level
        rho += (float(tick < stop) - rho) / TAU_TICKS
        z = (RM / RS) * rho
        x += ALPHA * (1.0 + z) * (z - (1.0 + z) * x)
        wave.append(x)
    return wave


def passive(drive):
    # NPulseNeuron::UpdateComputationOrder propagates toward the soma.
    # Each passive section sees the *current* tick of its predecessor.
    value = 0.0
    wave = []
    for x in drive:
        value += ALPHA * (x - value)
        wave.append(value)
    return wave


def predict(paths, a, b):
    tips = {12: tip_response(a), 73: tip_response(b)}
    membranes, somas = [], []
    for address, _, length in paths:
        tip = base = tips[address]
        for _ in range(length - 1):
            base = passive(base)
        soma = passive(base)
        membranes.extend((tip, base, soma))
        somas.append(soma)
    # NPulseLTZoneCommon divides the 12 channel contributions by 12/2.
    # NPulseLTZoneThreshold has no additional low-pass stage. Threshold 1
    # must never be reached here, so feedback (gain 2) is identically zero.
    raw = [sum(values) / BRANCHES for values in zip(*somas)]
    if max(raw) >= 1.0:
        raise ValueError("the reference is no longer subthreshold")
    return [raw, raw, [0.0] * TICKS, *membranes]


def trial_rows(name, rows):
    data = [[] for _ in range(2 + len(FIELDS))]
    for tick, row in enumerate(rows):
        if tick >= TICKS or len(row) != len(HEADER) or int(row[1]) != tick:
            raise ValueError(f"{name}: expected tick {tick} and {len(HEADER)} fields")
        values = list(map(float, row[2:]))
        if not all(map(math.isfinite, values)) or any(x not in (0.0, 1.0) for x in values[:2]):
            raise ValueError(f"{name}: nonfinite value or invalid input at tick {tick}")
        for series, value in zip(data, values):
            series.append(value)
    if len(data[0]) != TICKS:
        raise ValueError(f"{name}: expected {TICKS} ticks, got {len(data[0])}")
    return data


def compare(name, rows, paths, worst):
    a, b, *measured = trial_rows(name, rows)
    expected = predict(paths, a, b)
    maxima = {}
    for field, trace, reference in zip(FIELDS, measured, expected, strict=True):
        errors = [abs(x - y) for x, y in zip(trace, reference, strict=True)]
        largest = max(errors)
        maxima[field] = largest
        if field not in worst or largest > worst[field]["error"]:
            tick = errors.index(largest)
            worst[field] = dict(trial=name, tick=tick, error=largest,
                                observed=trace[tick], expected=reference[tick])
    # A spike in any subthreshold trial invalidates the feedback-free model.
    return {"ok": maxima["out"] == 0.0 and max(maxima.values()) <= TOL,
            "max_abs_error": max(maxima.values()), "by_field": maxima}


def check_file(path):
    paths = paths_for(path.with_suffix(".paths"))
    trials, skipped, worst = {}, [], {}
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        if next(reader, None) != HEADER:
            raise ValueError(f"{path.name}: unexpected header")
        for name, rows in groupby(reader, lambda row: row[0] if row else ""):
            if not name or name in trials or name in skipped:
                raise ValueError(f"{path.name}: missing or repeated trial {name!r}")
            if name.startswith("fire"):
                skipped.append(name)
                continue
            trials[name] = compare(name, rows, paths, worst)
    if not trials:
        raise ValueError(f"{path.name}: no subthreshold trials")
    stages = {s: max(worst[f"{s}{i}"]["error"] for i in range(1, BRANCHES + 1))
              for s in STAGES}
    stages.update({s: worst[s]["error"] for s in ("raw", "v", "out")})
    return {"ok": all(t["ok"] for t in trials.values()), "paths": paths,
            "checked_trials": len(trials), "checked_ticks": len(trials) * TICKS,
            "skipped_fire": skipped, "max_abs_error": max(stages.values()),
            "max_by_stage": stages, "worst_by_field": worst, "trials": trials}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="directory or one U04 .tsv file")
    source = parser.parse_args().source
    if source.is_dir():
        root = source
        traces = [root / f"m{i:02d}.tsv" for i in range(1, 5)]
    elif source.suffix == ".tsv":
        root, traces = source.parent, [source]
    else:
        parser.error("expected a trace directory or .tsv file")
    results, errors = {}, {}
    for path in traces:
        try:
            results[path.name] = check_file(path)
        except (OSError, ValueError, csv.Error) as exc:
            errors[path.name] = str(exc)
    status = 2 if errors else int(any(not item["ok"] for item in results.values()))
    report = {"ok": status == 0, "mode": "single" if len(traces) == 1 else "all",
              "tolerance": TOL, "out_tolerance": 0, "ticks_per_trial": TICKS,
              "checked_trials": sum(item["checked_trials"] for item in results.values()),
              "max_abs_error": max((item["max_abs_error"] for item in results.values()), default=None),
              "files": results, "errors": errors}
    target = root / "equations.json"
    try:
        target.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"{target}: {exc}", file=sys.stderr)
        return 2
    print(target, "trials", report["checked_trials"], "max error", report["max_abs_error"],
          "exit", status)
    for file, message in errors.items():
        print(f"{file}: {message}", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
