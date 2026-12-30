"""Verify U05.10 terminal observations from work/series10, independently of recovery logs."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from settings import configure

configure()
import audit
import numpy as np
from audit import N, require
from equations import TOL, predict
from stem import active


PRIOR = Path("../U05-09/work/series09")
IDS = tuple(f"T{gain}{i:02d}" for gain in (12, 16) for i in range(1, 29))


@lru_cache(maxsize=1)
def prior_steps():
    report = json.loads((PRIOR/"steps.json").read_text())
    require(report["ok"], "U05.09 trajectory checks")
    return report["models"]


def baseline(key, i, direct, own):
    """Recompute the attainable minimum clock from the two input trains."""
    shifts = []
    for line in own:
        sent = np.frombuffer(active(line.tobytes(), audit.GAINS[key[:-2]]), dtype=np.uint8)
        fronts = [np.flatnonzero(np.diff(x.astype(int), prepend=0) == 1) for x in (line, sent)]
        require(all(len(row) == 3 for row in fronts), f"{key} assigned events")
        shifts.extend((fronts[1]-fronts[0]).tolist())
    h = max(0, max(1+d-p.delay for p, d in zip(direct, shifts, strict=True)))
    target = [p._replace(delay=p.delay+h-d) for p, d in zip(direct, shifts, strict=True)]
    saved = prior_steps()[key]
    require(saved["converged"] and saved["minimal"] and saved["shifts"] == shifts and
            saved["offset"] == h and saved["final"] == [p.delay for p in target],
            f"{key} prior steps disagree with independent endpoint")
    require(audit.check_paths(PRIOR/key, i) == target, f"{key} prior design")
    bounds = audit.calibration(PRIOR/key/"threshold.tsv")
    require(0 < bounds[3] < 1, f"{key} prior K2 refused")
    return h, target, bounds


def projection(paths, gain, source):
    sent = {addr: active(row.tobytes(), gain) for addr, row in zip((12, 73), source, strict=True)}
    levels = np.column_stack([np.frombuffer(raw, dtype=np.uint8) for raw in sent.values()])
    v, _ = predict(paths, sent)
    return levels, v


def check_record(label, x, source, transmitted, expected, threshold):
    require(np.array_equal(x[:, :2], source.T) and np.array_equal(x[:, 2:4], transmitted),
            f"{label} source or active segment")
    voltage, output = x[:, 4], x[:, 5]
    # NPulseLTZoneThreshold retains its previous binary state below threshold
    # until the measured potential becomes strictly negative (ThresholdOff=0).
    prior = np.r_[False, output[:-1] != 0]
    high = (voltage >= threshold) | (prior & (voltage >= 0))
    require(np.array_equal(output, high), f"{label} zone transition")
    fronts, counts = audit.events_in(label, output)
    predicted = np.flatnonzero(expected >= threshold)[:1].tolist()
    require(fronts[:1] == predicted, f"{label} first firing {fronts[:1]} vs {predicted}")
    # The subthreshold equations hold through the first crossing, before
    # output feedback. For a silent record they cover the entire trace.
    stop = predicted[0]+1 if predicted else N
    error = float(np.max(np.abs(voltage[:stop]-expected[:stop])))
    require(error <= TOL, f"{label} potential error {error}")
    return fronts, counts, stop, error


def observations(path, paths, gain, events, names, thresholds, calibration=()):
    prefixes = audit.PREFIX if len(thresholds) == 2 else ("",)
    rules = audit.RULES[:len(thresholds)]
    admitted = [v < 1 for v in thresholds]
    require(all(0 < v <= 1 for v in thresholds) and admitted[0], f"{path} thresholds")
    fired = {prefix+n for prefix, ok in zip(prefixes, admitted) if ok for n in names}
    data = audit.read_traces(path, set(calibration) | fired, header=False)
    projected = {n: projection(paths, gain, events[n]) for n in set(calibration) | set(names)}
    sub_error = fire_error = 0.
    first, responses = {}, {}
    counts = {r: dict.fromkeys(audit.FIELDS, 0) for r in rules}
    prefix_ticks = 0
    for n in calibration:
        fronts, _, _, err = check_record(n, data[n], events[n], *projected[n], 1.)
        require(not fronts, f"{path} {n} not subthreshold")
        sub_error = max(sub_error, err)
    for n in names:
        first[n], responses[n] = [], []
        for j, rule in enumerate(rules):
            if not admitted[j]:
                first[n].append(None)
                responses[n].append(None)
                continue
            record = data[prefixes[j]+n]
            fronts, values, stop, err = check_record(n, record, events[n], *projected[n], thresholds[j])
            if n in calibration:
                measured = np.flatnonzero(data[n][:, 4] >= thresholds[j])[:1].tolist()
                require(fronts[:1] == measured, f"{path} {n} subthreshold crossing")
                if rule == "calibrated":
                    require(values["first_timely"] == 1, f"{path} {n} missed calibration target")
            fire_error = max(fire_error, err)
            prefix_ticks += stop
            first[n].append(fronts[0] if fronts else None)
            responses[n].append(fronts)
            for field in audit.FIELDS:
                counts[rule][field] += values[field]
        if len(thresholds) == 2 and thresholds[0] == thresholds[1]:
            require(np.array_equal(data["f_"+n], data["k_"+n]), f"{path} {n} equal thresholds")
    summary = dict(first=first, fronts=responses, thresholds=thresholds, admitted=admitted,
                   counts=counts, checked_trials=len(calibration), first_checked=len(fired),
                   checked_ticks=len(calibration)*N, prefix_ticks=prefix_ticks,
                   zone_ticks=len(fired)*N, max_subthreshold_error=sub_error,
                   max_prefix_error=fire_error, max_abs_error=max(sub_error, fire_error))
    return summary, data, projected


def compare_archive(key, events, tests, calibration, names, data):
    """P uses the new W geometry. The f_ threshold has changed, k_ has not."""
    labels = set(events) | {p+n for p in audit.PREFIX for n in tests}
    old = audit.read_traces(PRIOR/key/"trace.tsv", labels)
    selected = list(calibration) + ["k_"+n for n in names]
    for label in selected:
        require(data[label].tobytes() == old[label].tobytes(), f"{key} {label} U05.09 replay")
    return len(selected)


def verify(root, key):
    folder = root/key
    i = int(key[-2:])
    new = "W"+key[1:]
    old = ("W16" if key[1:3] == "12" else "W12")+key[-2:]
    gain, previous = audit.GAINS[new[:-2]], audit.GAINS[old[:-2]]
    events, tests = audit.stimuli(i)
    own = f"refP{i}"
    corners = [f"corner{i}_{d}" for d in ("mm", "mp", "pm", "pp")]
    names = [own, f"refN{i}", f"shiftP{i}", *corners, "edge1"]
    calibration = [own, "quiet", "lineA", "lineB", *(f"drop{k}" for k in range(1, 7)), *corners]
    direct = audit.check_paths(PRIOR/f"D{i:02d}", i)
    h0, original, old_bounds = baseline(old, i, direct, events[own])
    h1, target, new_bounds = baseline(new, i, direct, events[own])
    separate = h0 > h1
    require((folder/"P").is_dir() and (folder/"C").exists() == separate,
            f"{key} expected C iff H_old > H_new")
    fixed = old_bounds[3]
    before, _, _ = observations(folder/"before.tsv", original, gain, events, names, (fixed,))
    result = dict(old=old, new=new, old_shift=h0, new_shift=h1, separate=separate,
                  before=before, C=None)
    for branch in (("P", "C") if separate else ("P",)):
        base = folder/branch
        extra = 0 if branch == "P" else h0-h1
        expected = [p._replace(delay=p.delay+extra) for p in target]
        paths = audit.check_paths(base, i)
        require(paths == expected, f"{base} expected terminal paths at shift {h1+extra}")
        bounds = audit.calibration(base/"threshold.tsv")
        require(bounds[0] == fixed, f"{base} old K2 transfer")
        if branch == "P":
            for name in ("paths.tsv", "design.txt"):
                require((base/name).read_bytes() == (PRIOR/new/name).read_bytes(),
                        f"{base} {name} differs from {new}")
            require(bounds[1:] == new_bounds[1:], f"{base} new K2 differs from {new}")
        thresholds = fixed, bounds[3]
        trace, data, projected = observations(base/"trace.tsv", paths, gain, events, names,
                                              thresholds, calibration)
        actual = audit.calibrate({n: data[n][:, 4] for n in calibration}, i)
        theory = audit.calibrate({n: projected[n][1] for n in calibration}, i)
        error = max(abs(a-b) for a, b in zip(actual, theory, strict=True))
        require(actual == bounds[1:] and error <= TOL and (actual[2] == 1) == (theory[2] == 1),
                f"{base} K2 stored {bounds[1:]}, measured {actual}, calculated {theory}")
        if branch == "P":
            result["matched_U05_09"] = compare_archive(new, events, tests, calibration, names, data)
        back, _, _ = observations(base/"back.tsv", paths, previous, events, names, thresholds)
        result[branch] = dict(paths=paths, shift=h1+extra, bounds=bounds,
                              admitted=trace["admitted"], predicted_k2=theory, k2_error=error,
                              trace=trace, back=back)
    return result


def summarize(models):
    structures = [r[k] for r in models.values() for k in ("P", "C") if r[k] is not None]
    groups = dict(before=[r["before"] for r in models.values()],
                  trace=[s["trace"] for s in structures], back=[s["back"] for s in structures])
    all_rows = [r for group in groups.values() for r in group]
    metrics = ("checked_trials", "first_checked", "checked_ticks", "prefix_ticks", "zone_ticks")
    totals = {k: sum(r[k] for r in all_rows) for k in metrics}
    maxima = {k: max(r[k] for r in all_rows) for k in
              ("max_abs_error", "max_subthreshold_error", "max_prefix_error")}
    counts = {g: {rule: {f: sum(r["counts"][rule][f] for r in group) for f in audit.FIELDS}
                  for rule in group[0]["counts"]} for g, group in groups.items()}
    refused = sum(not s["admitted"][1] for s in structures)
    require(totals["checked_trials"] == 14*len(structures) and
            totals["first_checked"] == 8*len(models)+16*(2*len(structures)-refused), "coverage")
    return dict(ok=True, checked_models=len(models), structures=len(structures),
                separate=len(structures)-len(models), refused_k2=refused,
                matched_U05_09=sum(r["matched_U05_09"] for r in models.values()),
                max_k2_error=max(s["k2_error"] for s in structures), counts=counts, **totals, **maxima)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("ids", nargs="*", help="one or more Txxxx IDs for read-only partial checks")
    args = parser.parse_args()
    dest = args.root/"terminal.json"
    ids = args.ids or IDS
    require(len(set(ids)) == len(ids) and set(ids) <= set(IDS), "bad or repeated ID")
    if not args.ids:
        require(not dest.exists(), f"{dest} already exists")
    models = {}
    for key in ids:
        try:
            models[key] = verify(args.root, key)
        except Exception as exc:
            raise ValueError(f"{key}: {exc}") from exc
    totals = summarize(models)
    totals["partial"] = bool(args.ids)
    if not args.ids:
        with dest.open("x", encoding="utf-8") as out:
            json.dump(dict(totals, models=models), out, indent=2, allow_nan=False)
            out.write("\n")
    print(json.dumps(totals, allow_nan=False))


if __name__ == "__main__":
    main()
