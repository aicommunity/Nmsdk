"""Independently verify U05.13 pulse records, margin search and fixed test decisions.

From U05-13 on user-X99 with PYTHONPATH=../U05-12/tools:
  python3 tools/check_margin.py work/series13 train
  python3 tools/check_margin.py work/series13 test
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import csv
import hashlib
from itertools import product
import json
from pathlib import Path

from prior_terminal import IDS, TOL, audit, check_record, projection, require
from equations import TICKS, read_paths
import numpy as np


PREVIOUS = Path("../U05-12/work/series12")
CORNERS = ("mm", "mp", "pm", "pp")
TRAIN = ("00", "10", "01")
TEST = (*TRAIN, "20", "02", "11", "back")
ARMS = ("K", "R", "J")
NEGATIVE = ("quiet", "lineA", "lineB", *(f"drop{k}" for k in range(1, 7)))
STEPS = range(6)
KNOWN = ("T1611", "T1627")


def rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.reader(src, delimiter="\t")
        require(next(reader, None) == fields.split(), f"{path} columns")
        for row in reader:
            require(len(row) == len(fields.split()), f"{path}:{reader.line_num}")
            yield row


def decision_hash(folder):
    # Bind the controls to the exact paths, calibrated thresholds and search log.
    digest = hashlib.sha256()
    for name in ("arms.tsv", "steps.tsv", "last.tsv", *(f"S{k:02d}/paths.tsv" for k in STEPS)):
        data = (folder/name).read_bytes()
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    return digest.hexdigest()


def source(events, i, pattern, corner):
    x = events[f"corner{i}_{corner}"].copy()
    for line, delta in enumerate(map(int, "00" if pattern == "back" else pattern)):
        require(x[line, 520:540].all() and not x[line, 540:].any(), "last impulse")
        x[line, 520:540] = 0
        x[line, 520+delta:540+delta] = 1
    return x


def bounds(voltage, patterns):
    """K2 with the original midpoint cap and a 1/32 reserve."""
    def inside(v):
        return float(v[520:1021].max())

    def outside(v):
        return float(max(v[:520].max(), v[1021:].max()))

    lo = max(outside(voltage["center"]), *(float(voltage[n].max()) for n in NEGATIVE))
    hi = inside(voltage["center"])
    midpoint = (lo+hi)/2
    corners = [voltage[p+c] for p, c in product(patterns, CORNERS)]
    lower = max(lo, *map(outside, corners))
    upper = min(hi, *map(inside, corners))
    value = min(midpoint, upper-(upper-lower)/32)
    admitted = lo < midpoint < hi and lower < value < upper
    return lower, upper, value if admitted else 1., admitted


def distance(first, second, where):
    gap = max(abs(x-y) for x, y in zip(first[:3], second[:3], strict=True))
    require(first[3] == second[3] and gap <= TOL, (where, first, second))
    return gap


def reserve(triple):
    lower, upper, threshold = triple[:3]
    return min(threshold-lower, upper-threshold)


def inspect_step(folder, paths, gain, records):
    raw = audit.read_traces(folder/"train.tsv", records, header=False)
    actual, predicted, error = {}, {}, 0.
    for name, x in records.items():
        sent, v = projection(paths, gain, x)
        fronts, _, stop, err = check_record(name, raw[name], x, sent, v, 1.)
        require(not fronts and stop == TICKS, f"{folder} {name} subthreshold trace")
        actual[name], predicted[name] = raw[name][:, 4], v
        error = max(error, err)
    measured = bounds(actual, TRAIN)
    theory = bounds(predicted, TRAIN)
    gap = distance(measured, theory, folder)
    peaks = {name: float(v[520:1021].max()) for name, v in actual.items() if name not in NEGATIVE}
    return actual, measured, theory, peaks, gap, error


def improve(best, trials, k):
    current = trials[k]
    if current[3] and (best < 0 or reserve(current) > reserve(trials[best])+TOL):
        return k
    return best


def train(folder):
    key, i = folder.name, int(folder.name[-2:])
    events, _ = audit.stimuli(i)
    gain = int(key[1:3])/10
    records = dict(center=events[f"refP{i}"])
    records.update({n: events[n] for n in NEGATIVE})
    records.update({p+c: source(events, i, p, c) for p, c in product(TRAIN, CORNERS)})
    old = PREVIOUS/key/"A00"
    original = read_paths(old/"paths.tsv")
    saved = audit.calibration(old/"threshold.tsv")
    require(len(records) == 22 and 0 < saved[3] < 1 and 0 < saved[0] < 1, key+" initial K2")
    trajectory = list(rows(folder/"steps.tsv", "step lower upper threshold admitted best edits"))
    measured, predicted, peaks, steps = [], [], [], []
    best = theory_best = -1
    err = bound_error = 0.
    forward = 0
    for k, row in zip(STEPS, trajectory, strict=True):
        base = folder/f"S{k:02d}"
        paths = read_paths(base/"paths.tsv")
        for j, (path, prior) in enumerate(zip(paths, original, strict=True)):
            expected = prior
            if j in (1, 4) and k:
                expected = prior._replace(length=prior.length-1, delay=prior.delay+k)
            require(path == expected and 1 <= path.delay <= 641, f"{base} path {j}")
        actual, trial, theory, maxima, gap, wave_error = inspect_step(base, paths, gain, records)
        if k == 0:
            baseline = bounds(actual, ("00",))
            require(baseline[:3] == saved[1:] and baseline[3], (key, "U05.12 K2", baseline, saved))
        measured.append(trial)
        predicted.append(theory)
        peaks.append(maxima)
        err, bound_error = max(err, wave_error), max(bound_error, gap)
        best = improve(best, measured, k)
        theory_best = improve(theory_best, predicted, k)
        # One dendrite and one relay per changed branch initially, then a relay each.
        forward += 4 if k == 1 else 2 if k > 1 else 0
        require(int(row[0]) == k and tuple(map(float, row[1:4])) == trial[:3]
                and int(row[4]) == trial[3] and int(row[5]) == best == theory_best
                and int(row[6]) == forward, (base, row, trial, best, theory_best, forward))
        steps.append(dict(lower=trial[0], upper=trial[1], threshold=trial[2], admitted=trial[3],
                          margin=reserve(trial) if trial[3] else None, best=best, edits=forward))

    final = max(0, best)
    net = 2*final + 2*int(final > 0)
    undo = forward-net
    last = tuple(map(int, (folder/"last.tsv").read_text(encoding="utf-8-sig").split()))
    require(last == (best, forward+undo), (key, "rollback", last, best, forward, undo))
    expected = {"K": (0, baseline), "R": (0, measured[0]),
                "J": (final, measured[final] if best >= 0 else measured[0])}
    arms = {}
    for arm, index, value in rows(folder/"arms.tsv", "arm step threshold"):
        step, (lo, hi, th, accepted) = expected[arm]
        require(arm not in arms and step == int(index) and th == float(value),
                (key, arm, step, index, th, value))
        extended = measured[step]
        # For K the extended margin may be negative even though its own K2 passed.
        margins = {name: peak-th for name, peak in peaks[step].items()} if accepted else {}
        arms[arm] = dict(step=step, lower=lo, upper=hi, threshold=th, admitted=accepted,
                         margin=min(th-lo, hi-th) if accepted else None,
                         extended_margin=reserve((extended[0], extended[1], th)) if accepted else None,
                         positive_margin=min(margins.values()) if accepted else None,
                         active_peaks=peaks[step], positive_margins=margins)
    require(set(arms) == set(ARMS), key+" arms")
    return dict(arms=arms, steps=steps, best=best, old_threshold=saved[0], forward=forward,
                undo=undo, edits=forward+undo, net_edits=net, records=len(records)*len(STEPS),
                max_abs_error=err, max_bound_error=bound_error, decision_hash=decision_hash(folder))


def test(folder, frozen):
    key, i = folder.name, int(folder.name[-2:])
    require(decision_hash(folder) == frozen["decision_hash"], key+" training choice changed")
    old = PREVIOUS/key/"A00"
    fixed = audit.calibration(old/"threshold.tsv")[0]
    require(fixed == frozen["old_threshold"], key+" old threshold")
    events, _ = audit.stimuli(i)
    gain = int(key[1:3])
    table = {}
    for a, p, c, t in rows(folder/"first.tsv", "arm pattern corner tick"):
        require((a, p, c) not in table and 0 <= int(t) <= TICKS, f"{key} first table")
        table[a, p, c] = int(t)
    require(set(table) == set(product(ARMS, TEST, CORNERS)), key+" incomplete trials")
    names = [a+p+c for a, p, c in table]
    traces = audit.read_traces(folder/"test.tsv", names, header=False)
    first, margins, peaks = {}, {}, {}
    error, prefix, sensitive = 0., 0, 0
    for a in ARMS:
        arm = frozen["arms"][a]
        paths = read_paths(folder/f"S{arm['step']:02d}"/"paths.tsv")
        first[a], margins[a], peaks[a] = {}, {}, {}
        for p in TEST:
            threshold = fixed if p == "back" else arm["threshold"]
            current = (28-gain if p == "back" else gain)/10
            first[a][p], margins[a][p], peaks[a][p] = [], [], []
            for c in CORNERS:
                name = a+p+c
                x = source(events, i, p, c)
                sent, v = projection(paths, current, x)
                fronts, _, stop, err = check_record(name, traces[name], x, sent, v, threshold)
                tick = fronts[0] if fronts else TICKS
                require(table[a, p, c] == tick, (key, name, tick, table[a, p, c]))
                error = max(error, err)
                prefix += stop
                sensitive += int(np.any(np.abs(v[:stop]-threshold) <= TOL))
                # Projection without firing feedback, including after the first event.
                peak = float(v[520:1021].max())
                if p in TRAIN:
                    observed = arm["active_peaks"][p+c]
                    require(abs(peak-observed) <= TOL, (key, name, "peak", peak, observed))
                first[a][p].append(tick)
                peaks[a][p].append(peak)
                margins[a][p].append(peak-threshold if threshold < 1. else None)
    return dict(first=first, peaks=peaks, margins=margins, prefix_ticks=prefix,
                records=len(names), sensitive=sensitive, max_abs_error=error)


def one(task):
    folder, frozen = task
    try:
        return train(folder) if frozen is None else test(folder, frozen)
    except Exception as exc:
        raise ValueError(f"{folder} verification failed: {exc}") from exc


def describe(values):
    data = [v for v in values if v is not None]
    if not data:
        return dict(n=0)
    return dict(n=len(data), minimum=min(data), mean=sum(data)/len(data), maximum=max(data),
                median=float(np.median(data)), below_zero=sum(v < 0 for v in data))


def training_summary(models):
    result = dict(best=dict(Counter(x["best"] for x in models)),
                  forward=sum(x["forward"] for x in models), undo=sum(x["undo"] for x in models),
                  edits=sum(x["edits"] for x in models), net_edits=sum(x["net_edits"] for x in models),
                  rejected_candidates=sum(not t["admitted"] for x in models for t in x["steps"]))
    for a, cost in zip(ARMS, (14, 22, 132), strict=True):
        arms = [x["arms"][a] for x in models]
        result[a] = dict(admitted=sum(r["admitted"] for r in arms), presentations=len(models)*cost,
                         **{f: describe(r[f] for r in arms) for f in
                            ("margin", "extended_margin", "positive_margin")})
    result["J_minus_R"] = describe(x["arms"]["J"]["margin"]-x["arms"]["R"]["margin"]
                                   for x in models if all(x["arms"][a]["admitted"] for a in "RJ"))
    return result


def test_summary(models):
    result = {}
    for a in ARMS:
        result[a] = {}
        for p in TEST:
            first = [t for x in models for t in x["first"][a][p]]
            result[a][p] = dict(records=len(first), silent=first.count(TICKS),
                                early=sum(t < 520 for t in first),
                                late=sum(1020 < t < TICKS for t in first),
                                margin=describe(t for x in models for t in x["margins"][a][p]))
    return result


def known_examples(models, stage):
    details = {}
    for key in KNOWN:
        i = int(key[-2:])
        x, y = audit.centers(i)[i]
        item = details[key] = dict(point=[x-20, y+20])
        for a in ARMS:
            m = models[key]
            if stage == "train":
                arm = m["arms"][a]
                item[a] = dict(step=arm["step"], threshold=arm["threshold"],
                               peak=arm["active_peaks"]["01mp"],
                               margin=arm["positive_margins"].get("01mp"))
            else:
                item[a] = {p: dict(first=m["first"][a][p][1], peak=m["peaks"][a][p][1],
                                   margin=m["margins"][a][p][1]) for p in TEST}
    return details


def main(args):
    dest = args.root/(args.stage+".json")
    require(not dest.exists() and 1 <= args.workers <= 5, "check destination or worker count")
    require(len(IDS) == 56 and TOL == 1e-10 and TICKS == 1600, "U05.12 parameters")
    training = args.stage == "train"
    if training:
        frozen = dict.fromkeys(IDS)
    else:
        saved = json.loads((args.root/"train.json").read_text())
        require(saved["ok"] and saved["stage"] == "train" and set(saved["models"]) == set(IDS),
                "training incomplete")
        frozen = saved["models"]
    tasks = [(args.root/key, frozen[key]) for key in IDS]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        models = dict(zip(IDS, pool.map(one, tasks), strict=True))
    records = sum(x["records"] for x in models.values())
    require(records == len(IDS)*(132 if training else 84), "active trace count")
    report = dict(ok=True, stage=args.stage, cases=len(models), records=records,
                  zone_ticks=records*TICKS, max_abs_error=max(x["max_abs_error"] for x in models.values()))
    if training:
        report.update(max_bound_error=max(x["max_bound_error"] for x in models.values()),
                      matched_K2=len(models))
    else:
        report.update(prefix_ticks=sum(x["prefix_ticks"] for x in models.values()),
                      sensitive=sum(x["sensitive"] for x in models.values()))
    print(json.dumps(report, allow_nan=False))
    summarize = training_summary if training else test_summary
    groups = {g: summarize([m for k, m in models.items() if g == "both" or k[1:3] == g])
              for g in ("12", "16", "both")}
    examples = known_examples(models, args.stage)
    with dest.open("x", encoding="utf-8") as out:
        json.dump(dict(report, summary=groups, examples=examples, models=models),
                  out, indent=2, allow_nan=False)
        out.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("stage", choices=("train", "test"))
    parser.add_argument("--workers", type=int, default=5)
    main(parser.parse_args())
