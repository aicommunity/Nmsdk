"""Measure final U05 trials (Python 3.10+, NumPy). Usage: python3 measure.py DIR.

Counts describe the 4 models, 12 other-positive and 16 negative opportunities
in a complete group. Refusal leaves those trials unevaluated. A native hit
means at least one rising edge in the window. First and strict hits are also
reported. Threshold diagnostics concern the *first* crossing only. The A/H
equal-delay control is calculated and does not simulate output feedback.
"""
import argparse
import csv
import json
import math
import sys
from pathlib import Path

import numpy as np


N = 1600
IDS = range(1, 5)
GROUPS = "FIDSRAH"
CYCLE = (120, 320, 220, 420, 120)
POS = [f"refP{i}" for i in IDS]
NEG = [f"refN{i}" for i in IDS]
REFS = POS + NEG
PROBES = ["pulse", "quiet", "lineA", "lineB"]
HEADER = ["trial", "tick", "a", "b", "v", "out", *(f"soma{i}" for i in range(1, 7))]


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def window(name):
    delta = 37 if name.startswith("shift") else 0
    return 520 + delta, 1020 + delta


def events(name, own):
    name = name.removeprefix("fire")
    if name == "quiet":
        return [], []
    if name == "pulse":
        return [20], [20]
    i = own if name in PROBES else int(name[-1])
    a, b = CYCLE[i - 1:i + 1]
    if name in NEG:
        a, b = b, a
    offset = 37 if name.startswith("shift") else 0
    lines = ([] if name == "lineB" else [20, a, 520],
             [] if name == "lineA" else [60, b, 520])
    return [[t + offset for t in line] for line in lines]


def read_traces(folder, own, admitted):
    labels = REFS + [f"shiftP{own}"]
    names = PROBES + labels + (["fire" + name for name in labels] if admitted else [])
    traces = {name: np.empty((N, len(HEADER) - 2)) for name in names}
    seen = {name: np.zeros(N, dtype=bool) for name in names}
    with (folder / "trace.tsv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        need(next(reader, None) == HEADER, "trace.tsv: header")
        for r in reader:
            need(len(r) == len(HEADER), f"trace.tsv:{reader.line_num}: columns")
            name, tick = r[0], int(r[1])
            need(name in traces and 0 <= tick < N and not seen[name][tick],
                 f"unexpected or duplicate {name} tick {tick}")
            traces[name][tick] = r[2:]
            seen[name][tick] = True
    for name, trace in traces.items():
        need(seen[name].all() and np.isfinite(trace).all(), f"{name}: coverage or nonfinite value")
        for j, fronts in enumerate(events(name, own)):
            expected = np.zeros(N)
            for t in fronts:
                expected[t:t + 20] = 1.0
            need(np.array_equal(trace[:, j], expected), f"{name}: input {j}")
        out = trace[:, 3]
        need(((out == 0) | (out == 1)).all(), f"{name}: nonbinary output")
        if not name.startswith("fire"):
            need(not out.any() and trace[:, 2].max() < 1, f"{name}: not subthreshold")
    return traces


def geometry(folder, group, own, pulse):
    with (folder / "paths.tsv").open(encoding="utf-8-sig", newline="") as stream:
        paths = [tuple(map(int, row)) for row in csv.reader(stream, delimiter="\t")]
    expected = [(addr, 520 - t) for addr, line in zip((12, 73), events(f"refP{own}", own))
                for t in line]
    need(all(len(p) == 5 for p in paths) and
         sorted(p[:2] for p in paths) == sorted(expected), "paths.tsv: address or lag")
    axon = group in "AH"
    reference = {p[0]: j for j, p in enumerate(paths) if p[1] == 0}
    peaks = [(int(x.argmax()), float(x.max())) for x in pulse[:, 4:].T]
    need(all(a > 0 for _, a in peaks), "pulse: missing soma response")
    branches = []
    for j, (address, lag, length, contacts, links) in enumerate(paths):
        need(1 <= length <= 144 and 1 <= contacts <= 8 and
             (1 <= links <= 641 if axon else links == 0), f"path {j+1}: bounds")
        if lag == 0:
            need((length, contacts, links) == (1, 1, int(axon)), "reference changed")
        if group in "IA":
            need((length, contacts) == (1, 1), f"path {j+1}: unit dendrite expected")
        if group == "F":
            need(length == 1 + (lag + 2) // 4, f"path {j+1}: F length")
        if group in "FD":
            need(contacts == 1, f"path {j+1}: unexpected contacts")
        t, amplitude = peaks[j]
        t0, a0 = peaks[reference[address]]
        branches.append(dict(address=address, lag=lag, length=length, contacts=contacts,
                             links=links, peak_tick=t, peak=amplitude,
                             reference=reference[address] + 1, time_error=t - t0 - lag,
                             amplitude_error_pct=100 * (amplitude / a0 - 1)))
    resources = dict(dendrite_segments=sum(p[2] for p in paths), soma_segments=len(paths),
                     contacts=sum(p[3] for p in paths), axon_links=sum(p[4] for p in paths))
    return dict(branches=branches, resources=resources,
                max_time_error=max(abs(p["time_error"]) for p in branches),
                max_amplitude_error_pct=max(abs(p["amplitude_error_pct"]) for p in branches))


def maxima(name, v):
    lo, hi = window(name)
    return dict(before=float(v[:lo].max()), inside=float(v[lo:hi + 1].max()),
                after=float(v[hi + 1:].max()), peak=float(v.max()), peak_tick=int(v.argmax()))


def calibration(scores, own):
    # No foil, other positive, or shifted trial enters calibration.
    target = scores[f"refP{own}"]
    low = max(target["before"], target["after"],
              *(scores[name]["peak"] for name in ("quiet", "lineA", "lineB")))
    high = target["inside"]
    return low, high, 0.5 * (low + high) if low < high else 1.0


def separation(scores, own, low, high):
    foil = max(NEG, key=lambda n: scores[n]["peak"])
    peak = scores[foil]["peak"]
    return dict(strongest_negative=foil, negative_peak=peak, target_minus_negative=high - peak,
                gap_including_calibration=high - max(low, peak))


def first_region(scores, threshold):
    for region in ("before", "inside", "after"):
        if scores[region] >= threshold:
            return region
    return "silent"


def first_tick(wave, threshold):
    crossings = np.flatnonzero(wave >= threshold)
    return int(crossings[0]) if crossings.size else None


def diagnostic(scores, own, threshold, traces=None):
    if threshold is None:
        return None  # The F group was not available.
    if threshold == 1.0:
        return dict(threshold=threshold, admitted=False)
    labels = REFS + [f"shiftP{own}"]
    where = {n: first_region(scores[n], threshold) for n in labels}
    ticks = ({n: first_tick(traces[n][:, 2], threshold) for n in labels}
             if traces is not None else None)
    return dict(threshold=threshold, admitted=True, first_region=where, first_ticks=ticks,
                own_misses=int(where[f"refP{own}"] != "inside"),
                other_misses=sum(where[n] != "inside" for n in POS if n != f"refP{own}"),
                shift_misses=int(where[labels[-1]] != "inside"),
                false_trials=sum(where[n] != "silent" for n in NEG))


def equal_delay(control, own, threshold):
    required = PROBES + REFS + [f"shiftP{own}"]
    need(set(control) == set(required), "ablation: coverage")
    for name, peaks in control.items():
        parts = [peaks[k] for k in ("before", "inside", "after")]
        need(peaks["window"] == list(window(name)) and all(map(math.isfinite, parts))
             and max(parts) == peaks["peak"] < 1, f"ablation: {name} peaks")
    low, high, new = calibration(control, own)
    return dict(low=low, high=high, separation=separation(control, own, low, high),
                original=diagnostic(control, own, threshold),
                recalibrated=diagnostic(control, own, new))


def spikes(name, output):
    fronts = np.flatnonzero(np.diff(output.astype(np.int8), prepend=0) > 0).tolist()
    lo, hi = window(name)
    inside = sum(lo <= t <= hi for t in fronts)
    return dict(fronts=fronts, count=len(fronts), early=sum(t < lo for t in fronts),
                late=sum(t > hi for t in fronts), repeat=max(0, len(fronts) - 1),
                in_window=inside, hit=bool(inside), first_hit=bool(fronts and lo <= fronts[0] <= hi),
                strict_hit=bool(inside == 1 and len(fronts) == 1 and not output[-1]),
                high_at_end=bool(output[-1]))


def measure_model(root, group, own, fixed, controls, union):
    key = f"{group}{own:02d}"
    folder = root / key
    with (folder / "threshold.tsv").open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.reader(src, delimiter="\t"))
    need(len(rows) == 1 and len(rows[0]) == 3, "threshold.tsv: one triple expected")
    low, high, threshold = map(float, rows[0])
    admitted = threshold != 1.0
    traces = read_traces(folder, own, admitted)
    scores = {n: maxima(n, trace[:, 2]) for n, trace in traces.items() if not n.startswith("fire")}
    recalculated = calibration(scores, own)
    need((low, high, threshold) == recalculated,
         f"threshold.tsv: stored {(low, high, threshold)}, expected {recalculated}")
    model = geometry(folder, group, own, traces["pulse"])
    diagnostics = dict(individual=diagnostic(scores, own, threshold, traces),
                       fixed_F=diagnostic(scores, own, threshold if group == "F" else fixed, traces))
    if group in "AH":
        diagnostics["equal_delay"] = equal_delay(controls[key]["trials"], own, threshold)
    responses = {}
    if admitted:
        for name in REFS + [f"shiftP{own}"]:
            y = traces["fire" + name][:, 3]
            row = spikes(name, y)
            predicted = diagnostics["individual"]["first_ticks"][name]
            first = row["fronts"][0] if row["fronts"] else None
            row.update(first_predicted=predicted, first_actual=first, first_agrees=predicted == first)
            responses[name] = row
            if name in union:
                union[name] |= y.astype(bool)
    model.update(admitted=admitted, low=low, high=high, threshold=threshold, gap=high - low,
                 separation=separation(scores, own, low, high), peaks=scores,
                 diagnostics=diagnostics, outputs=responses)
    return model


def aggregate_diagnostics(rows):
    available = [d for d in rows if d is not None]
    if not available:
        return None
    active = [d for d in available if d["admitted"]]
    totals = {key: sum(d[key] for d in active) if active else None
              for key in ("own_misses", "other_misses", "shift_misses", "false_trials")}
    return dict(admitted=len(active), refused=len(available) - len(active),
                negative_evaluated=4 * len(active), **totals)


def aggregate(models, union):
    active = {i: m["outputs"] for i, m in models.items() if m["admitted"]}
    subsets = {
        "own": [r[f"refP{i}"] for i, r in active.items()],
        "other": [r[n] for i, r in active.items() for n in POS if n != f"refP{i}"],
        "negative": [r[n] for r in active.values() for n in NEG],
        "shift": [r[f"shiftP{i}"] for i, r in active.items()],
    }
    native = {}
    fields = ("hit", "first_hit", "strict_hit", "early", "late", "repeat", "high_at_end", "count")
    for (name, trials), total in zip(subsets.items(), (4, 12, 16, 4), strict=True):
        counts = {field: sum(r[field] for r in trials) if trials else None for field in fields}
        native[name] = dict(opportunities=total, evaluated=len(trials), **counts)
    # A negative with any response is a false trial, even outside the window.
    native["negative"]["false_trials"] = (sum(r["count"] > 0 for r in subsets["negative"])
                                           if active else None)
    ref = subsets["own"] + subsets["other"] + subsets["negative"]
    all_fired = ref + subsets["shift"]
    totals = {k: sum(r[k] for r in ref) if ref else None
              for k in ("early", "late", "repeat", "high_at_end", "count")}
    matches = sum(r["first_agrees"] for r in all_fired)
    first = dict(checked=len(all_fired), matched=matches, mismatched=len(all_fired) - matches,
                 matched_silence=sum(r["first_agrees"] and r["first_actual"] is None for r in all_fired),
                 accuracy=matches / len(all_fired) if all_fired else None)
    combined = {n: spikes(n, y) for n, y in union.items()} if active else None
    diagnostics = [m["diagnostics"] for m in models.values()]
    comparisons = {k: aggregate_diagnostics([d[k] for d in diagnostics])
                   for k in ("individual", "fixed_F")}
    if "equal_delay" in diagnostics[0]:
        comparisons["equal_delay"] = {
            k: aggregate_diagnostics([d["equal_delay"][k] for d in diagnostics])
            for k in ("original", "recalibrated")}
    resources = {k: sum(m["resources"][k] for m in models.values())
                 for k in models[1]["resources"]}
    return dict(admitted=len(active), refused=4 - len(active), native=native, reference_totals=totals,
                first_prediction=first, combined=combined, diagnostics=comparisons, resources=resources,
                max_time_error=max(m["max_time_error"] for m in models.values()),
                max_amplitude_error_pct=max(m["max_amplitude_error_pct"] for m in models.values()))


def print_group(group, stats):
    native, totals, first = stats["native"], stats["reference_totals"], stats["first_prediction"]
    counts = [native["own"]["hit"], native["other"]["hit"], native["negative"]["false_trials"],
              native["shift"]["hit"], totals["early"], totals["late"], totals["repeat"]]
    combined = stats["combined"]
    fronts = ",".join(str(combined[n]["count"]) for n in REFS) if combined else "-"
    print(group, stats["admitted"], *("-" if x is None else x for x in counts),
          f"{first['matched']}/{first['checked']}", fronts, stats["max_time_error"],
          f"{stats['max_amplitude_error_pct']:.6g}")


def measure(root):
    report = dict(groups={}, models={}, incomplete_groups={})
    print("group admitted own/4 other/12 false/16 shift/4 early late repeat first OR(P1–4,N1–4) dt amp%")
    controls = None
    for group in GROUPS:  # F must precede all groups using its measured thresholds.
        missing = [i for i in IDS if not (root / f"{group}{i:02d}").is_dir()]
        if missing:
            if len(missing) < 4:
                report["incomplete_groups"][group] = missing
            continue
        if group in "AH" and controls is None:
            ablation = json.loads((root / "ablation.json").read_text(encoding="utf-8"))
            need(ablation["method"] == "calculated_equal_delay" and ablation["delay_ticks"] == 1,
                 "expected calculated equal-delay control")
            controls = ablation["models"]
        union = {n: np.zeros(N, dtype=bool) for n in REFS}
        models = {}
        for i in IDS:
            key = f"{group}{i:02d}"
            fixed = report["models"].get(f"F{i:02d}", {}).get("threshold")
            try:
                model = measure_model(root, group, i, fixed, controls, union)
            except (ValueError, KeyError) as exc:
                raise ValueError(f"{key}: {exc}") from exc
            models[i] = report["models"][key] = model
        stats = report["groups"][group] = aggregate(models, union)
        print_group(group, stats)
    need(report["groups"], "no complete group of four models")
    report["ok"] = all(s["first_prediction"]["mismatched"] == 0 for s in report["groups"].values())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    root = parser.parse_args().directory
    try:
        report = measure(root)
        (root / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n",
                                           encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, csv.Error) as exc:
        print(f"U05 measurement error: {exc}", file=sys.stderr)
        return 2
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
