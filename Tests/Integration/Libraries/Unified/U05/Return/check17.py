"""Independent U05.17 check of adaptive return probes and frozen controls.

From U05-17 with PYTHONPATH=tools:../U05-16/tools:../U05-15/tools:../U05-14/tools:../U05-13/tools:../U05-12/tools
run python3 tools/check17.py work/series17 train, then repeat with test after
freezing the training decisions and collecting the held-out records.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import product
import json
from pathlib import Path

import check16 as prior
from check15 import (CALIBRATION, DESIGNS, PROBES, SCORE_COLUMNS, edits,
                     geometry, indexed, protected_change, space, timely)
from check_margin import CORNERS, NEGATIVE, bounds, describe, rows
from prior_terminal import TOL, audit, check_record, projection, require
from equations import TICKS, read_paths
import numpy as np


PREVIOUS = Path("../U05-16/work/series16")
CYCLES = {37: (126, 342, 216, 443), 53: (148, 350, 237, 425),
          65: (137, 376, 252, 451), 69: (184, 428, 278, 339), 73: (214, 403, 317, 161)}
CENTERS = {start+k: (seq[k], seq[(k+1) % 4])
           for start, seq in CYCLES.items() for k in range(4)}
IDS = tuple(f"T{gain}{i:02d}" for gain, i in product((12, 16), CENTERS))
RULES = ("T", "F")
ARMS = ("F", "JF", "G", "H")
GATED = ("G", "H")
WORK = ("00", "50", "05", "41", "14", "32", "23", "60", "06", "33")
RETURN = ("back", "b10", "b01", "b20", "b02", "r00")
CONTROL = (*WORK, *RETURN[:-1], "w00", "r00")


def opposite(folder):
    key = folder.name
    return folder.parent/f"W{28-int(key[1:3])}{key[3:]}"


def decision_hash(folder):
    h = hashlib.sha256()
    files = ("arms.tsv", "old.tsv", "scores.tsv", "reserve.tsv", "interval.tsv", "cost.tsv",
             "gate.tsv", *(d+"/"+n for d, n in product(DESIGNS, ("paths.tsv", "train.tsv", "return.tsv"))))
    for path in [*(folder/n for n in files), opposite(folder)/"threshold.tsv"]:
        data = path.read_bytes()
        h.update(str(path.relative_to(folder.parent)).encode())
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
        da, db = map(int, "00" if p == "back" else p[-2:])
        dx, dy = (20 if sign == "p" else -20 for sign in c)
        source[p+c] = 20, x+dx, 520+da, 60, y+dy, 520+db
    require(len(source) == (30 if training else 68), "stimulus count")
    if training:
        for name, (u, v) in far_points(i).items():
            source[name] = 20, u, 520, 60, v, 520
    return {k: audit.levels(k, seq) for k, seq in source.items()}


def compare_previous(key, folder, paths, reported, costs):
    earlier = PREVIOUS/key
    decisions = indexed(earlier/"arms.tsv", "arm design threshold", prior.ARMS)
    edits_log = indexed(earlier/"cost.tsv", "arm forward undo net", prior.ARMS)
    for name in ("scores.tsv", "reserve.tsv", "interval.tsv", "old.tsv"):
        require((folder/name).read_text().split() == (earlier/name).read_text().split(),
                (key, name, "U05.16 calibration"))
    for d in DESIGNS:
        require(paths[d] == read_paths(earlier/d/"paths.tsv"), (key, d, "U05.16 paths"))
    for a in ("F", "JF"):
        require(reported[a][0] == decisions[a][0] and
                float(reported[a][1]) == float(decisions[a][1]), (key, a, "U05.16 decision"))
        require(tuple(map(int, costs[a])) == tuple(map(int, edits_log[a])),
                (key, a, "U05.16 edits"))


def return_probes(folder, paths, source, gain, threshold, target):
    # The four records have no output feedback. Apply the saved K2 threshold
    # only after validating their entire duration against the old gain.
    names = ["00"+c for c in CORNERS]
    raw = audit.read_traces(folder/"return.tsv", names, header=False)
    times, excess, error = [], [], 0.
    for name in names:
        sent, v = projection(paths, gain, source[name])
        fronts, _, stop, err = check_record(name, raw[name], source[name], sent, v, 1.)
        require(not fronts and stop == TICKS, (folder, name, "return probe"))
        pair = raw[name][:, 4], v
        ticks = [int(np.flatnonzero(z >= threshold).min(initial=TICKS)) for z in pair]
        peaks = [float(z[520:1021].max())-threshold for z in pair]
        require(ticks[0] == ticks[1], (folder, name, "K2 crossing"))
        times.append(ticks[0])
        excess.append(peaks)
        error = max(error, err, abs(peaks[0]-peaks[1]))
    observed, theory = map(list, zip(*excess, strict=True))
    missed = sum(not 520 <= t <= 1020 for t in times)
    weak = min(observed)+TOL < target
    require(error <= TOL and weak == (min(theory)+TOL < target), (folder, "return reserve"))
    return dict(times=times, reserves=observed, theory_reserves=theory, minimum=min(observed),
                target=target, missed=missed, weak=weak, G=bool(missed), H=bool(missed or weak),
                max_abs_error=error)


def choose(arm, options, probes, initial):
    # F is the starting choice even when its own interval was empty. Gates
    # only constrain the two structural trials, never the initial choice.
    accepted = prior.choose_interval(options, DESIGNS[:1], "F", initial)
    best = options["R00"]["F"]["margin"] if accepted else initial
    trigger = arm in GATED and probes["R00"][arm]
    route = DESIGNS if arm == "JF" or trigger else DESIGNS[:1]
    vetoed = []
    for d in route[1:]:
        item = options[d]["F"]
        if item["valid"] and item["margin"] > best+TOL:
            if arm in GATED and probes[d][arm]:
                vetoed.append(d)
            else:
                accepted.append(d)
                best = item["margin"]
    design = accepted[-1] if accepted else "R00"
    return design, route, trigger, trigger and design == "R00", accepted, vetoed


def train(folder):
    key, i = folder.name, int(folder.name[3:])
    source = events(i, True)
    paths = geometry(folder)
    old = audit.calibration(folder/"old.tsv", size=1)[0]
    saved, lower, upper, threshold = audit.calibration(opposite(folder)/"threshold.tsv")
    require(saved == old == threshold and 0 < old < 1. and lower < old < upper,
            (key, "return calibration"))
    target = (upper-lower)/32
    old_gain = (28-int(key[1:3]))/10
    stored = indexed(folder/"scores.tsv", SCORE_COLUMNS, DESIGNS)
    extra = indexed(folder/"reserve.tsv", prior.RESERVE_COLUMNS, DESIGNS)
    upstream, measured, direct, theory = {}, {}, {}, {}
    probes = {}
    for d in DESIGNS:
        measured[d], direct[d], theory[d] = prior.inspect(
            folder/d, paths[d], int(key[1:3])/10, source, upstream)
        probes[d] = return_probes(folder/d, paths[d], source, old_gain, old, target)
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

    reported = indexed(folder/"arms.tsv", "arm design threshold", ARMS)
    costs = indexed(folder/"cost.tsv", "arm forward undo net", ARMS)
    gates = indexed(folder/"gate.tsv", "arm trigger unresolved presentations", GATED)
    require(tuple(reported) == ARMS and tuple(gates) == GATED, (folder, "arm order"))
    if i < 65:
        compare_previous(key, folder, paths, reported, costs)
    options = prior.intervals(direct, protected)
    expected_options = prior.intervals(theory, protected)
    interval_error = prior.verify_intervals(folder, options, expected_options)
    far = far_points(i)
    arms = {}
    for a in ARMS:
        proposal = choose(a, options, probes, base["margin"])
        require(proposal == choose(a, expected_options, probes, base["theory_margin"]),
                (key, a, "interval ranking"))
        design, route, trigger, unresolved, accepted, veto = proposal
        choice = options[design]["F"] if accepted else base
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
        n = len(route)
        returns = 4*n if a in GATED else 0
        presentations = n*(30+len(far))+returns
        if a in GATED:
            require(tuple(map(int, gates[a])) == (int(trigger), int(unresolved), presentations),
                    (key, a, gates[a], trigger, unresolved, presentations))
            require(probes[design][a] == unresolved, (key, a, "gate after selection"))
        fired = prior.far_firing(direct[design][1], theta)
        require(fired == prior.far_firing(theory[design][1], theta), (key, a, "negative crossings"))
        lost = protected & ~timely(choice["times"])
        low, change, weakest, fallen = protected_change(base, choice, "reserves")
        require(not lost and not fallen and (not accepted or not fired), (key, a, "F constraints"))
        arms[a] = dict(design=design, threshold=theta, margin=choice["margin"],
                       gain=choice["margin"]-base["margin"], forward=forward, undo=undo,
                       edits=forward+undo, net=net, calibration=n*22, probes=n*8,
                       negatives=n*len(far), return_probes=returns, presentations=presentations,
                       matched_presentations=n*(len(source)+4), vetoed=veto,
                       loses=lost.bit_count(), minimum=low, minimum_change=change,
                       worst_change=weakest, fallen=fallen.bit_count(),
                       accepted=accepted, fallback=not accepted, trigger=trigger,
                       unresolved=unresolved, searched=n == 3, changed_paths=design != "R00",
                       return_missed=probes[design]["missed"], return_weak=probes[design]["weak"],
                       return_minimum=probes[design]["minimum"],
                       changed_threshold=theta != base["threshold"],
                       far_fired=fired, far_errors=len(fired))
    require(not arms["G"]["trigger"] or arms["H"]["trigger"], (key, "gate nesting"))
    for a in GATED:
        if not arms[a]["changed_paths"]:
            require(arms[a]["threshold"] == arms["F"]["threshold"], (key, a, "retain F"))
    return_error = max(p["max_abs_error"] for p in probes.values())
    return dict(arms=arms, scores=measured, old_threshold=old, k2=base["k2"],
                intervals=options, theory_intervals=expected_options, far=far,
                distinct=base["distinct"], protect=protected, returns=probes,
                old_lower=lower, old_upper=upper, return_target=target,
                records=(len(source)+4)*len(paths), decision_hash=decision_hash(folder),
                max_interval_error=interval_error, max_return_error=return_error,
                max_abs_error=max(return_error, *(r["error"] for r in measured.values())),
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
    if int(folder.name[3:]) < 65:
        earlier = PREVIOUS/folder.name/"first.tsv"
        earlier_ticks = {}
        for a, p, c, t in rows(earlier, "arm pattern corner tick"):
            if a in ("F", "JF") and p in CONTROL:
                require((a, p, c) not in earlier_ticks, (earlier, a, p, c))
                earlier_ticks[a, p, c] = int(t)
        common = (*WORK[:7], "back")
        require(set(earlier_ticks) == set(product(("F", "JF"), common, CORNERS)) and
                all(table[k] == t for k, t in earlier_ticks.items()), (folder.name, "U05.16 controls"))
        matched = len(earlier_ticks)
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
    repeated = 0
    for a, c in product(owners.values(), CORNERS):
        for start, repeat in (("00", "w00"), ("back", "r00")):
            require(np.array_equal(raw[a+start+c], raw[a+repeat+c]),
                    (folder.name, a, repeat, c, "full repeated trace"))
            repeated += 1
    first, margins, peaks = {}, {}, {}
    error, prefix, sensitive = 0., 0, 0
    for a in ARMS:
        design = arms[a]["design"]
        owner = owner_by_arm[a]
        if a == owner:
            first[a], margins[a], peaks[a] = {}, {}, {}
            for p in CONTROL:
                back = p in RETURN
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
        require(first[a]["back"] == frozen["returns"][design]["times"],
                (folder.name, a, "K2 probes vs active return"))
    return dict(first=first, margins=margins, peaks=peaks, owners=owners, owner_by_arm=owner_by_arm,
                records=len(raw), matched_previous=matched, compared=len(table), repeated=repeated,
                prefix_ticks=prefix, sensitive=sensitive, max_abs_error=error)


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
                "fallback", "changed_threshold", "return_probes", "trigger", "unresolved",
                "searched", "changed_paths", "return_missed", "return_weak")
        result["arms"][a] = dict(
            best=dict(Counter(r["design"] for r in items)),
            improved=sum(r["gain"] > TOL for r in items),
            vetoed=sum(len(r["vetoed"]) for r in items),
            minimum=describe(r["minimum"] for r in items),
            minimum_change=describe(r["minimum_change"] for r in items),
            worst_change=describe(r["worst_change"] for r in items),
            margin=describe(r["margin"] for r in items),
            gain=describe(r["gain"] for r in items),
            return_minimum=describe(r["return_minimum"] for r in items),
            **{name: sum(r[name] for r in items) for name in sums})
    return result


def test_summary(models):
    result = dict(arms={}, cases=len(models), records=sum(x["records"] for x in models),
                  compared=sum(x["compared"] for x in models))
    result["repeated"] = sum(x["repeated"] for x in models)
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
    require(len(IDS) == 40 and TOL == 1e-10 and TICKS == 1600, "test parameters")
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
        require(records == sum(3*(34+len(far_points(int(k[3:])))) for k in IDS),
                "training coverage")
        prior_count = sum(int(k[3:]) < 65 for k in IDS)
        for key, x in models.items():
            reverse = f"T{28-int(key[1:3])}{key[3:]}"
            require(x["old_threshold"] == models[reverse]["k2"], key+" previous K2")
        report.update(max_bound_error=max(x["max_bound_error"] for x in models.values()),
                      max_reserve_error=max(x["max_reserve_error"] for x in models.values()),
                      max_interval_error=max(x["max_interval_error"] for x in models.values()),
                      reserves=len(models)*len(DESIGNS)*len(PROBES),
                      intervals=len(models)*len(DESIGNS)*len(RULES),
                      return_records=len(models)*len(DESIGNS)*len(CORNERS),
                      max_return_error=max(x["max_return_error"] for x in models.values()),
                      matched_K2=len(models), matched_previous=prior_count,
                      matched_previous_candidates=len(DESIGNS)*prior_count,
                      matched_previous_decisions=2*prior_count,
                      candidates=len(models)*len(DESIGNS), decisions=len(models)*len(ARMS))
    else:
        report.update(compared=sum(x["compared"] for x in models.values()),
                      repeated=sum(x["repeated"] for x in models.values()),
                      matched_previous_controls=sum(x["matched_previous"] for x in models.values()),
                      prefix_ticks=sum(x["prefix_ticks"] for x in models.values()),
                      sensitive=sum(x["sensitive"] for x in models.values()))
        pairs = sum(len(x["owners"]) for x in models.values())
        require(report["compared"] == 10880 and records == 68*pairs and
                report["repeated"] == 8*pairs and report["matched_previous_controls"] == 1024,
                "test coverage")
    summary = {}
    summarize = training_summary if training else test_summary
    for group in ("old", "new", "all"):
        subset = {k: m for k, m in models.items()
                  if group == "all" or (int(k[3:]) < 65) == (group == "old")}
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
