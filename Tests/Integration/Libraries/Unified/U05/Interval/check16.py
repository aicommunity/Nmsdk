"""Independently verify U05.16 threshold intervals, choices and held-out traces.

From U05-16 with PYTHONPATH=tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
run python3 tools/check16.py work/series16 train, then repeat with test after
freezing the training decisions and collecting the held-out records.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import product
import json
from pathlib import Path

from check15 import (ARMS as LEGACY, CALIBRATION, DESIGNS, PROBES, SCORE_COLUMNS,
                     allowed, crossings, distinct_mask, edits, geometry, indexed,
                     protected_change, reserves, select, space, timely)
from check_margin import CORNERS, NEGATIVE, bounds, describe, distance, reserve, rows
from prior_terminal import TOL, audit, check_record, projection, require
from equations import TICKS, read_paths
import numpy as np


CYCLES = {37: (126, 342, 216, 443), 53: (148, 350, 237, 425),
          57: (172, 411, 262, 320), 61: (205, 418, 305, 155)}
CENTERS = {start+k: (seq[k], seq[(k+1) % 4])
           for start, seq in CYCLES.items() for k in range(4)}
IDS = tuple(f"T{gain}{i:02d}" for gain, i in product((12, 16), CENTERS))
RULES = ("T", "F")
ARMS = (*LEGACY, "T", "JT", "F", "JF")
RESERVE_COLUMNS = "design p0 p1 p2 p3 p4 p5 p6 p7"
CONTROL = ("00", "40", "04", "31", "13", "22", "50", "05", "41", "14", "32", "23", "back")


def decision_hash(folder):
    h = hashlib.sha256()
    for name in ("arms.tsv", "old.tsv", "scores.tsv", "reserve.tsv", "interval.tsv", "cost.tsv",
                 *(d+"/paths.tsv" for d in DESIGNS)):
        data = (folder/name).read_bytes()
        h.update(name.encode())
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()


def far_points(i):
    x, y = CENTERS[i]
    start = i - (i-1) % 4
    panel = [CENTERS[j] for j in range(start, start+4)]
    points = {}
    for j, (u, v) in enumerate(((x-60, y), (x+60, y), (x, y-60), (x, y+60))):
        if 41 <= u <= 499 and 81 <= v <= 499 and all(
                max(abs(a-u), abs(b-v)) >= 60 for a, b in panel):
            points[f"far{j}"] = (u, v)
    return points


def events(i, training):
    x, y = CENTERS[i]
    own = (20, x, 520, 60, y, 520)
    blank = (None,)*3
    if training:
        patterns = (*CALIBRATION, "20", "02")
        source = dict(center=own, quiet=blank*2, lineA=own[:3]+blank, lineB=blank+own[3:])
        for k in range(6):
            source[f"drop{k+1}"] = own[:k] + (None,) + own[k+1:]
    else:
        patterns, source = CONTROL, {}
    for p, c in product(patterns, CORNERS):
        da, db = map(int, "00" if p == "back" else p)
        dx, dy = (20 if sign == "p" else -20 for sign in c)
        source[p+c] = 20, x+dx, 520+da, 60, y+dy, 520+db
    require(len(source) == (30 if training else 52), "stimulus count")
    if training:
        for name, (u, v) in far_points(i).items():
            source[name] = 20, u, 520, 60, v, 520
    return {k: audit.levels(k, seq) for k, seq in source.items()}


def inspect(path, paths, gain, source, upstream):
    raw = audit.read_traces(path/"train.tsv", source, header=False)
    measured, predicted = {}, {}
    error = 0.
    for name, x in source.items():
        sent, v = projection(paths, gain, x)
        fronts, _, stop, err = check_record(name, raw[name], x, sent, v, 1.)
        require(not fronts and stop == TICKS, (path, name, "subthreshold"))
        signal = raw[name][:, 2:4].astype(np.uint8).tobytes()
        require(upstream.setdefault(name, signal) == signal, (path, name, "upstream"))
        error = max(error, err)
        measured[name], predicted[name] = raw[name][:, 4], v
    # Reconstruct the U05.15 decision on its original 30 stimuli. Distant
    # negatives enter neither the bounds nor the uniqueness test.
    original = {k: v for k, v in raw.items() if not k.startswith("far")}
    require(len(original) == 30, (path, "original stimuli"))
    fit = {k: measured[k] for k in original if k not in PROBES}
    theory = {k: predicted[k] for k in original if k not in PROBES}
    require(len(fit) == 22 and all(n in fit for n in NEGATIVE), "fit partition")
    m, t = bounds(fit, CALIBRATION), bounds(theory, CALIBRATION)
    gap = distance(m, t, path)
    times = crossings(measured, m[2])
    require(times == crossings(predicted, m[2]) == crossings(predicted, t[2]),
            (path, "probe first crossing"))
    # Compute each probe reserve twice. The second estimate uses the model
    # prediction for both the waveform and the candidate's calibrated threshold.
    values = reserves(measured, m[2])
    expected = reserves(predicted, t[2])
    worst = max(abs(a-b) for a, b in zip(values, expected, strict=True))
    require(worst <= TOL, (path, "probe reserve", worst))
    k2 = None
    if path.name == "R00":
        k2 = bounds(fit, ("00",))
        gap = max(gap, distance(k2, bounds(theory, ("00",)), path))
        require(k2[3] and m[3], "baseline not admitted")
    score = dict(lower=m[0], upper=m[1], threshold=m[2], admitted=m[3],
                margin=reserve(m) if m[3] else None,
                theory_margin=reserve(t) if t[3] else None,
                reserves=values, theory_reserves=expected, reserve_error=worst,
                distinct=distinct_mask(original), times=times, timely=timely(times),
                k2=k2[2] if k2 else None, error=error, bound_error=gap)
    return score, (m, measured), (t, predicted)


def compare_previous(key, paths, stored, extra, reported, costs, old):
    earlier = Path("../U05-15/work/series15")/key
    previous = indexed(earlier/"scores.tsv", SCORE_COLUMNS, DESIGNS)
    values = indexed(earlier/"reserve.tsv", RESERVE_COLUMNS, DESIGNS)
    decisions = indexed(earlier/"arms.tsv", "arm design threshold", LEGACY)
    edits_log = indexed(earlier/"cost.tsv", "arm forward undo net", LEGACY)
    require(audit.calibration(earlier/"old.tsv", size=1)[0] == old, key+" previous old K2")
    for d in DESIGNS:
        require(paths[d] == read_paths(earlier/d/"paths.tsv"), (key, d, "U05.15 paths"))
        require(tuple(map(float, stored[d])) == tuple(map(float, previous[d])),
                (key, d, "U05.15 score or mask"))
        require(tuple(map(float, extra[d])) == tuple(map(float, values[d])),
                (key, d, "U05.15 reserves"))
    for arm in LEGACY:
        require(reported[arm][0] == decisions[arm][0] and
                float(reported[arm][1]) == float(decisions[arm][1]),
                (key, arm, "U05.15 decision"))
        require(tuple(map(int, costs[arm])) == tuple(map(int, edits_log[arm])),
                (key, arm, "U05.15 structural costs"))


def far_firing(waves, threshold):
    return [k for k, v in waves.items() if k.startswith("far") and v.max() >= threshold]


def intervals(trials, protect):
    # All comparisons refer to the unmodified R00 with its original threshold.
    original, baseline = trials["R00"]
    e0 = reserves(baseline, original[2])
    gap = reserve(original)+TOL
    keep = [i for i in range(len(PROBES)) if protect & (1 << i)]
    result = {}
    for d, (cal, waves) in trials.items():
        lower, upper = cal[:2]
        early = [float(waves[p][:520].max()) for p in PROBES]
        peak = [float(waves[p][520:1021].max()) for p in PROBES]
        distant = {k: float(v.max()) for k, v in waves.items() if k.startswith("far")}
        low = max([lower+gap] + [early[j] for j in keep])
        high = min([upper-gap] + [peak[j] for j in keep] +
                   [peak[j]-e0[j]+TOL for j in keep])
        result[d] = {}
        for rule in RULES:
            lo = max([low, *distant.values()]) if rule == "F" else low
            midpoint = (lo+high)/2
            valid = lo < midpoint < high
            theta = midpoint if valid else 1.
            m = min(theta-lower, upper-theta) if valid else None
            row = dict(low=lo, high=high, width=high-lo, threshold=theta, valid=valid, margin=m)
            if valid:
                times = crossings(waves, theta)
                values = reserves(waves, theta)
                require(not (protect & ~timely(times)) and
                        all(values[j] >= e0[j]-TOL for j in keep), (d, rule, "protected probes"))
                fired = far_firing(waves, theta)
                require(rule != "F" or not fired, (d, "distant negative fired"))
                row.update(times=times, reserves=values, far_fired=fired)
            result[d][rule] = row
    return result


def verify_intervals(folder, observed, predicted):
    error = 0.
    records = rows(folder/"interval.tsv", "design rule low high threshold valid")
    for (d, r), record in zip(product(DESIGNS, RULES), records, strict=True):
        a, b = observed[d][r], predicted[d][r]
        require(record[:2] == [d, r], (folder, record, "interval order"))
        keys = ("low", "high", "threshold", "valid")
        actual = (*map(float, record[2:5]), int(record[5]))
        require(actual == tuple(a[k] for k in keys), (folder, d, r, actual, a))
        error = max(error, distance(tuple(a[k] for k in keys), tuple(b[k] for k in keys),
                                    (folder, d, r)))
        if a["valid"]:
            require(a["times"] == b["times"] and a["far_fired"] == b["far_fired"],
                    (folder, d, r, "interval crossings"))
            error = max(error, abs(a["margin"]-b["margin"]),
                        *(abs(x-y) for x, y in zip(a["reserves"], b["reserves"], strict=True)))
    require(error <= TOL, (folder, "interval error", error))
    return error


def choose_interval(table, route, rule, initial):
    # A rejected step never stops subsequent trials. A missing winner means
    # the original threshold survives, even when R00 was a candidate itself.
    accepted = []
    best = initial
    for d in route:
        entry = table[d][rule]
        if entry["valid"] and entry["margin"] > best+TOL:
            accepted.append(d)
            best = entry["margin"]
    return accepted


def train(folder):
    key, i = folder.name, int(folder.name[3:])
    source = events(i, True)
    paths = geometry(folder)
    old = audit.calibration(folder/"old.tsv", size=1)[0]
    require(0 < old < 1., "return threshold")
    stored = indexed(folder/"scores.tsv", SCORE_COLUMNS, DESIGNS)
    extra = indexed(folder/"reserve.tsv", RESERVE_COLUMNS, DESIGNS)
    upstream, measured, direct, theory = {}, {}, {}, {}
    for d in DESIGNS:
        measured[d], direct[d], theory[d] = inspect(folder/d, paths[d], int(key[1:3])/10,
                                                    source, upstream)
    base = measured["R00"]
    protected = base["protect"] = base["distinct"] & base["timely"]
    for name, row in measured.items():
        row["lost"] = protected & ~row["timely"]
        row["protect"] = protected
        require(row["distinct"] == base["distinct"], (name, "active input changed"))
        observed = (*map(float, stored[name][:3]), *map(int, stored[name][3:]))
        expected = (row["lower"], row["upper"], row["threshold"], int(row["admitted"]),
                    row["distinct"], protected, row["lost"])
        require(observed == expected, (key, name, observed, expected))
        require(list(map(float, extra[name])) == row["reserves"], (key, name, "stored reserves"))
        low, change, weakest, fallen = protected_change(base, row, "reserves")
        row.update(minimum=low, minimum_change=change, worst_change=weakest, fallen=fallen)
        eligibility = {a: allowed(base, row, a, "reserves") for a in LEGACY[1:]}
        require(eligibility == {a: allowed(base, row, a, "theory_reserves") for a in LEGACY[1:]},
                (key, name, "different guard in independent projection"))
        require(not eligibility["JP"] or eligibility["JN"], (key, name, "guard order"))
        row["eligible"] = eligibility

    reported = indexed(folder/"arms.tsv", "arm design threshold", ARMS)
    costs = indexed(folder/"cost.tsv", "arm forward undo net", ARMS)
    require(tuple(reported) == ARMS, (folder, "arm order"))
    if i < 53:
        compare_previous(key, paths, stored, extra, reported, costs, old)
    options = intervals(direct, protected)
    expected_options = intervals(theory, protected)
    interval_error = verify_intervals(folder, options, expected_options)
    far = far_points(i)
    arms = {}
    for a in ARMS:
        route = DESIGNS if a.startswith("J") else DESIGNS[:1]
        accepted, veto = [], []
        if a in LEGACY:
            design, veto = select(measured, a, "margin")
            require((design, veto) == select(measured, a, "theory_margin"), (a, "ranking"))
            choice = measured[design]
            require(a == "R" or choice["eligible"][a], (key, a, "selection violates guard"))
        else:
            rule = a[-1]
            accepted = choose_interval(options, route, rule, base["margin"])
            require(accepted == choose_interval(expected_options, route, rule, base["theory_margin"]),
                    (a, "interval ranking"))
            design = accepted[-1] if accepted else "R00"
            choice = options[design][rule] if accepted else base
        theta = choice["threshold"]
        require(reported[a][0] == design and float(reported[a][1]) == theta,
                (a, reported[a], design, theta))
        steps = [edits(paths[p], paths[q]) for p, q in zip(route, route[1:])]
        forward = sum(steps)
        undo = sum(steps[route.index(design):])
        net = edits(paths["R00"], paths[design])
        require(forward+undo <= 12 and forward-undo == net and
                (forward, undo, net) == tuple(map(int, costs[a])),
                (a, costs[a], forward, undo, net))
        guarded = a not in ("R", "JM")
        negatives = len(far)*len(route) if a in ("F", "JF") else 0
        fired = far_firing(direct[design][1], theta)
        require(fired == far_firing(theory[design][1], theta), (key, a, "negative crossings"))
        lost = protected & ~timely(choice["times"])
        low, change, weakest, fallen = protected_change(base, choice, "reserves")
        require(not guarded or not lost, (key, a, "lost protected reaction"))
        require(a in ("JM", "JG", "JN") or not fallen, (key, a, "decreased excess"))
        require(a not in ("F", "JF") or not accepted or not fired, (key, a, "distant firing"))
        arms[a] = dict(design=design, threshold=theta, margin=choice["margin"],
                       gain=choice["margin"]-base["margin"], forward=forward, undo=undo,
                       edits=forward+undo, net=net, calibration=len(route)*22,
                       probes=len(route)*8 if guarded else 0, negatives=negatives,
                       presentations=len(route)*(30 if guarded else 22)+negatives,
                       matched_presentations=len(route)*len(source), vetoed=veto,
                       loses=lost.bit_count(), minimum=low, minimum_change=change,
                       worst_change=weakest, fallen=fallen.bit_count(),
                       accepted=accepted, fallback=a not in LEGACY and not accepted,
                       changed_threshold=theta != base["threshold"],
                       far_fired=fired, far_errors=len(fired))
    return dict(arms=arms, scores=measured, old_threshold=old, k2=base["k2"],
                intervals=options, theory_intervals=expected_options, far=far,
                distinct=base["distinct"], protect=protected,
                records=len(source)*len(paths), decision_hash=decision_hash(folder),
                max_interval_error=interval_error,
                max_abs_error=max(r["error"] for r in measured.values()),
                max_reserve_error=max(r["reserve_error"] for r in measured.values()),
                max_bound_error=max(r["bound_error"] for r in measured.values()))


def test(folder, frozen):
    require(decision_hash(folder) == frozen["decision_hash"], "training decision changed")
    source = events(int(folder.name[3:]), False)
    paths = geometry(folder)
    gain = int(folder.name[1:3])
    table = {}
    for a, p, c, t in rows(folder/"first.tsv", "arm pattern corner tick"):
        require((a, p, c) not in table and 0 <= int(t) <= TICKS, "first table")
        table[a, p, c] = int(t)
    require(set(table) == set(product(ARMS, CONTROL, CORNERS)), "control coverage")

    matched = 0
    if int(folder.name[3:]) < 53:
        earlier = Path("../U05-15/work/series15")/folder.name/"first.tsv"
        prior = {}
        for a, p, c, t in rows(earlier, "arm pattern corner tick"):
            if p in CONTROL:
                require((a, p, c) not in prior, (earlier, a, p, c))
                prior[a, p, c] = int(t)
        common = ("00", "40", "04", "31", "13", "22", "back")
        require(set(prior) == set(product(LEGACY, common, CORNERS)) and
                all(table[k] == t for k, t in prior.items()), (folder.name, "U05.15 controls"))
        matched = len(prior)
    arms = frozen["arms"]
    # Even during back, keep separate trials for the distinct working
    # thresholds. A path name alone no longer identifies a control record.
    owners, owner_by_arm = {}, {}
    for a in ARMS:
        item = arms[a]
        pair = item["design"]+":"+item["threshold"].hex()
        owner_by_arm[a] = owners.setdefault(pair, a)
    names = {a+p+c for a, p, c in product(owners.values(), CONTROL, CORNERS)}
    raw = audit.read_traces(folder/"test.tsv", names, header=False)
    first, margins, peaks = {}, {}, {}
    error, prefix, sensitive = 0., 0, 0
    for a in ARMS:
        design = arms[a]["design"]
        owner = owner_by_arm[a]
        if a == owner:
            first[a], margins[a], peaks[a] = {}, {}, {}
            for p in CONTROL:
                back = p == "back"
                threshold = frozen["old_threshold"] if back else arms[a]["threshold"]
                current = (28-gain if back else gain)/10
                first[a][p], margins[a][p], peaks[a][p] = [], [], []
                for c in CORNERS:
                    name = a+p+c
                    x = source[p+c]
                    sent, voltage = projection(paths[design], current, x)
                    fronts, _, stop, err = check_record(name, raw[name], x, sent, voltage, threshold)
                    first[a][p].append(fronts[0] if fronts else TICKS)
                    # These peaks are projections without output feedback.
                    peak = float(voltage[520:1021].max())
                    peaks[a][p].append(peak)
                    margins[a][p].append(peak-threshold)
                    error = max(error, err)
                    prefix += stop
                    sensitive += int(np.any(np.abs(voltage[:stop]-threshold) <= TOL))
        else:
            first[a], margins[a], peaks[a] = first[owner], margins[owner], peaks[owner]
        for p in CONTROL:
            require(first[a][p] == [table[a, p, c] for c in CORNERS],
                    (a, p, owner, "active first tick"))
    return dict(first=first, margins=margins, peaks=peaks, owners=owners, owner_by_arm=owner_by_arm,
                records=len(raw), matched_previous=matched, compared=len(table), prefix_ticks=prefix, sensitive=sensitive, max_abs_error=error)


def one(task):
    folder, frozen = task
    space(folder)
    try:
        return train(folder) if frozen is None else test(folder, frozen)
    except Exception as exc:
        raise ValueError(f"{folder} verification failed: {exc}") from exc


def training_summary(models):
    result = dict(arms={}, cases=len(models), extra_probes=8*len(models),
                  distinct=sum(m["distinct"].bit_count() for m in models),
                  protect=sum(m["protect"].bit_count() for m in models),
                  empty_protection=sum(m["protect"] == 0 for m in models),
                  far=sum(len(m["far"]) for m in models),
                  empty_far=sum(not m["far"] for m in models),
                  shared_presentations=sum(m["records"] for m in models),
                  intervals={d: {} for d in DESIGNS})
    for d, r in product(DESIGNS, RULES):
        entries = [m["intervals"][d][r] for m in models]
        result["intervals"][d][r] = dict(
            valid=sum(e["valid"] for e in entries),
            empty=sum(e["low"] >= e["high"] for e in entries),
            unrepresentable=sum(e["low"] < e["high"] and not e["valid"] for e in entries),
            width=describe(e["width"] for e in entries))
    for a in ARMS:
        items = [x["arms"][a] for x in models]
        sums = ("forward", "undo", "edits", "net", "calibration", "probes", "negatives",
                "presentations", "matched_presentations", "loses", "fallen", "far_errors",
                "fallback", "changed_threshold")
        result["arms"][a] = dict(
            best=dict(Counter(r["design"] for r in items)),
            improved=sum(r["gain"] > TOL for r in items),
            vetoed=sum(len(r["vetoed"]) for r in items),
            minimum=describe(r["minimum"] for r in items),
            minimum_change=describe(r["minimum_change"] for r in items),
            worst_change=describe(r["worst_change"] for r in items),
            margin=describe(r["margin"] for r in items),
            gain=describe(r["gain"] for r in items),
            **{name: sum(r[name] for r in items) for name in sums})
    return result


def test_summary(models):
    result = dict(arms={}, cases=len(models), records=sum(x["records"] for x in models),
                  compared=sum(x["compared"] for x in models))
    for a in ARMS:
        result["arms"][a] = {}
        for p in CONTROL:
            first = [t for x in models for t in x["first"][a][p]]
            result["arms"][a][p] = dict(
                comparisons=len(first), silent=first.count(TICKS),
                early=sum(t < 520 for t in first), late=sum(1020 < t < TICKS for t in first),
                margin=describe(t for x in models for t in x["margins"][a][p]))
    return result


def main(args):
    space(args.root)
    dest = args.root/(args.stage+".json")
    require(not dest.exists() and 1 <= args.workers <= 5, "check destination or worker count")
    require(len(IDS) == 32 and TOL == 1e-10 and TICKS == 1600, "test parameters")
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
    report = dict(ok=True, stage=args.stage, cases=len(models), records=records,
                  zone_ticks=records*TICKS, max_abs_error=max(x["max_abs_error"] for x in models.values()))
    if training:
        require(records == sum(3*(30+len(far_points(int(k[3:])))) for k in IDS),
                "training coverage")
        prior = sum(int(k[3:]) < 53 for k in IDS)
        for key, x in models.items():
            reverse = f"T{28-int(key[1:3])}{key[3:]}"
            require(x["old_threshold"] == models[reverse]["k2"], key+" previous K2")
        report.update(max_bound_error=max(x["max_bound_error"] for x in models.values()),
                      max_reserve_error=max(x["max_reserve_error"] for x in models.values()),
                      max_interval_error=max(x["max_interval_error"] for x in models.values()),
                      reserves=len(models)*len(DESIGNS)*len(PROBES),
                      intervals=len(models)*len(DESIGNS)*len(RULES),
                      matched_K2=len(models), matched_previous=prior,
                      matched_previous_candidates=len(DESIGNS)*prior,
                      matched_previous_decisions=len(LEGACY)*prior,
                      candidates=len(models)*len(DESIGNS), decisions=len(models)*len(ARMS))
    else:
        report.update(compared=sum(x["compared"] for x in models.values()),
                      matched_previous_controls=sum(x["matched_previous"] for x in models.values()),
                      prefix_ticks=sum(x["prefix_ticks"] for x in models.values()),
                      sensitive=sum(x["sensitive"] for x in models.values()))
        require(report["compared"] == 14976 and records == 52*sum(len(x["owners"]) for x in models.values()),
                "test coverage")
    summary = {}
    summarize = training_summary if training else test_summary
    for group in ("old", "new", "all"):
        subset = {k: m for k, m in models.items()
                  if group == "all" or (int(k[3:]) < 53) == (group == "old")}
        summary[group] = {g: summarize([m for k, m in subset.items() if g == "both" or k[1:3] == g])
                          for g in ("12", "16", "both")}
    space(args.root)
    with dest.open("x", encoding="utf-8") as out:
        json.dump(dict(report, summary=summary, models=models), out, indent=2, allow_nan=False)
        out.write("\n")
    print(json.dumps(report, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("stage", choices=("train", "test"))
    parser.add_argument("--workers", type=int, default=4)
    main(parser.parse_args())
