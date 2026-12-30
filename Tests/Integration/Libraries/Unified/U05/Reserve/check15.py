"""Independent U05.15 audit of protected potential reserves and held-out traces.

From U05-15 with PYTHONPATH=../U05-13/tools:../U05-12/tools run
python3 tools/check15.py work/series15 train, then repeat with test
after locking the decisions and collecting the held-out records.
"""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import hashlib
from itertools import product
import json
from pathlib import Path
import shutil

from check_margin import CORNERS, NEGATIVE, bounds, describe, distance, reserve, rows
from prior_terminal import TOL, audit, check_record, projection, require
from equations import TICKS, read_paths
import numpy as np


CYCLES = {29: (117, 338, 204, 465), 33: (144, 402, 213, 306),
          37: (126, 342, 216, 443), 41: (154, 390, 239, 319),
          45: (196, 448, 274, 372), 49: (109, 317, 178, 422)}
CENTERS = {start+k: (seq[k], seq[(k+1) % 4])
           for start, seq in CYCLES.items() for k in range(4)}
IDS = tuple(f"T{gain}{i:02d}" for gain, i in product((12, 16), CENTERS))
DESIGNS = ("R00", "J01", "J02")
ARMS = ("R", "JM", "JG", "JN", "JP")
PRIOR_ARMS = ("R", "AM", "AG", "DM", "DG", "JM", "JG")
PRIOR_PATHS = ("R00", "A01", "A02", "D01", "D02", "J01", "J02")
SCORE_COLUMNS = "design lower upper threshold admitted distinct protect lost"
CALIBRATION = ("00", "10", "01")
PROBES = tuple(p+c for p, c in product(("20", "02"), CORNERS))
CONTROL = ("00", "30", "03", "21", "12", "40", "04", "31", "13", "22", "back")


def space(folder):
    require(shutil.disk_usage(folder).free >= 33 * 2**30, "comparison server disk reserve")


def decision_hash(folder):
    h = hashlib.sha256()
    for name in ("arms.tsv", "old.tsv", "scores.tsv", "reserve.tsv", "cost.tsv",
                 *(d+"/paths.tsv" for d in DESIGNS)):
        data = (folder/name).read_bytes()
        h.update(name.encode())
        h.update(len(data).to_bytes(8, "big"))
        h.update(data)
    return h.hexdigest()


def indexed(path, columns, keys):
    result = {}
    for key, *row in rows(path, columns):
        require(key in keys and key not in result, (path, key))
        result[key] = row
    require(set(result) == set(keys), str(path)+" missing entries")
    return result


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
    require(len(source) == (30 if training else 44), "stimulus count")
    return {k: audit.levels(k, seq) for k, seq in source.items()}


def distinct_mask(records):
    # Compare the complete ordered pair of rising-edge lists before any
    # axonal delays. Do not equate pulse duration with synaptic excitation.
    def signature(name):
        return tuple(tuple(np.flatnonzero(np.diff(records[name][:, j], prepend=0) > 0))
                     for j in (2, 3))

    seen = {signature(name) for name in records if name not in PROBES}
    distinct = 0
    for bit, name in enumerate(PROBES):
        code = signature(name)
        if code not in seen:
            distinct |= 1 << bit
            seen.add(code)
    return distinct


def crossings(voltage, threshold):
    return [int(np.flatnonzero(voltage[n] >= threshold).min(initial=TICKS)) for n in PROBES]


def reserves(voltage, threshold):
    return [float(voltage[n][520:1021].max())-threshold for n in PROBES]


def timely(times):
    return sum(1 << j for j, t in enumerate(times) if 520 <= t <= 1020)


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
    # Only the 22 calibration inputs enter the bounds. All eight other
    # measurements are evaluated at the threshold obtained without them.
    fit = {k: v for k, v in measured.items() if k not in PROBES}
    theory = {k: v for k, v in predicted.items() if k not in PROBES}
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
    return dict(lower=m[0], upper=m[1], threshold=m[2], admitted=m[3],
                margin=reserve(m) if m[3] else None,
                theory_margin=reserve(t) if t[3] else None,
                reserves=values, theory_reserves=expected, reserve_error=worst,
                distinct=distinct_mask(raw), times=times, timely=timely(times),
                k2=k2[2] if k2 else None, error=error, bound_error=gap)


def geometry(folder):
    paths = {d: read_paths(folder/d/"paths.tsv") for d in DESIGNS}
    base = paths["R00"]
    require([p.address for p in base] == [12]*3+[73]*3, folder)
    for name, current in paths.items():
        step = int(name[-2:])
        axon, dendrite = step, int(step > 0)
        expected = list(base)
        for j in (1, 4):
            p = base[j]
            require(p.length == 25 and p.contacts == 2, "middle path")
            expected[j] = p._replace(length=p.length-dendrite, delay=p.delay+axon)
        require(current == expected and all(1 <= p.delay <= 641 for p in current),
                (folder, name, "geometry"))
    return paths


def edits(a, b):
    return sum(abs(p.delay-q.delay) + abs(p.length-q.length)
               for p, q in zip(a, b, strict=True))


def protected_change(base, row, field):
    # Compare to the original R00 on exactly the same probe indices. The
    # position of the weakest member may change between two constructions.
    keep = [j for j in range(len(PROBES)) if base["protect"] & (1 << j)]
    if not keep:
        return None, None, None, 0
    before = [base[field][j] for j in keep]
    after = [row[field][j] for j in keep]
    changes = [a-b for a, b in zip(after, before, strict=True)]
    fallen = sum(1 << j for j in keep if row[field][j] < base[field][j]-TOL)
    return min(after), min(after)-min(before), min(changes), fallen


def allowed(base, row, arm, field):
    if arm == "JM":
        return True
    if row["lost"]:
        return False
    if arm == "JG" or not base["protect"]:
        return True
    keep = [j for j in range(len(PROBES)) if base["protect"] & (1 << j)]
    if arm == "JN":
        return min(row[field][j] for j in keep) >= min(base[field][j] for j in keep)-TOL
    require(arm == "JP", "unexpected guard")
    return all(row[field][j] >= base[field][j]-TOL for j in keep)


def select(scores, arm, metric):
    best = "R00"
    rejected = []
    field = "theory_reserves" if metric == "theory_margin" else "reserves"
    if arm != "R":
        for name in DESIGNS[1:]:
            row = scores[name]
            if not row["admitted"]:
                continue
            if row[metric] > scores[best][metric]+TOL:
                if allowed(scores["R00"], row, arm, field):
                    best = name
                else:
                    rejected.append(name)
    return best, rejected


def compare_previous(key, paths, stored, reported, costs, old):
    earlier = Path("../U05-14/work/series14")/key
    previous = indexed(earlier/"scores.tsv", SCORE_COLUMNS, PRIOR_PATHS)
    decisions = indexed(earlier/"arms.tsv", "arm design threshold", PRIOR_ARMS)
    edits_log = indexed(earlier/"cost.tsv", "arm forward undo net", PRIOR_ARMS)
    require(audit.calibration(earlier/"old.tsv", size=1)[0] == old, key+" previous old K2")
    for d in DESIGNS:
        require(paths[d] == read_paths(earlier/d/"paths.tsv"), (key, d, "U05.14 paths"))
        require(tuple(map(float, stored[d])) == tuple(map(float, previous[d])),
                (key, d, "U05.14 score or mask"))
    for arm in ("R", "JM", "JG"):
        require(reported[arm][0] == decisions[arm][0] and
                float(reported[arm][1]) == float(decisions[arm][1]),
                (key, arm, "U05.14 decision"))
        require(tuple(map(int, costs[arm])) == tuple(map(int, edits_log[arm])),
                (key, arm, "U05.14 structural costs"))


def train(folder):
    key, i = folder.name, int(folder.name[3:])
    source = events(i, True)
    paths = geometry(folder)
    old = audit.calibration(folder/"old.tsv", size=1)[0]
    require(0 < old < 1., "return threshold")
    stored = indexed(folder/"scores.tsv", SCORE_COLUMNS, DESIGNS)
    extra = indexed(folder/"reserve.tsv", "design p0 p1 p2 p3 p4 p5 p6 p7", DESIGNS)
    upstream = {}
    measured = {name: inspect(folder/name, paths[name], int(key[1:3])/10, source, upstream)
                for name in DESIGNS}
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
        eligibility = {a: allowed(base, row, a, "reserves") for a in ARMS[1:]}
        require(eligibility == {a: allowed(base, row, a, "theory_reserves") for a in ARMS[1:]},
                (key, name, "different guard in independent projection"))
        require(not eligibility["JP"] or eligibility["JN"], (key, name, "guard order"))
        row["eligible"] = eligibility

    reported = indexed(folder/"arms.tsv", "arm design threshold", ARMS)
    costs = indexed(folder/"cost.tsv", "arm forward undo net", ARMS)
    if i < 37:
        compare_previous(key, paths, stored, reported, costs, old)
    arms = {}
    for a in ARMS:
        design, veto = select(measured, a, "margin")
        require((design, veto) == select(measured, a, "theory_margin"), (a, "ranking"))
        choice = measured[design]
        require(reported[a][0] == design and float(reported[a][1]) == choice["threshold"],
                (a, reported[a], design, choice))
        route = DESIGNS[:1] if a == "R" else DESIGNS
        direct = [edits(paths[p], paths[q]) for p, q in zip(route, route[1:])]
        forward = sum(direct)
        undo = sum(direct[route.index(design):])
        net = edits(paths["R00"], paths[design])
        require(forward+undo <= 12 and forward-undo == net and
                (forward, undo, net) == tuple(map(int, costs[a])),
                (a, costs[a], forward, undo, net))
        guarded = a in ("JG", "JN", "JP")
        require(not guarded or choice["lost"] == 0, (a, "lost protected reaction"))
        require(a == "R" or choice["eligible"][a], (key, a, "selection violates guard"))
        arms[a] = dict(design=design, threshold=choice["threshold"], margin=choice["margin"],
                       gain=choice["margin"]-base["margin"], forward=forward, undo=undo,
                       edits=forward+undo, net=net, calibration=len(route)*22,
                       probes=len(route)*8 if guarded else 0,
                       presentations=len(route)*(30 if guarded else 22),
                       matched_presentations=len(route)*30, vetoed=veto,
                       loses=choice["lost"].bit_count(),
                       candidate_losses=sum(bool(measured[d]["lost"]) for d in route),
                       changed_by_guard=guarded and design != arms["JM"]["design"],
                       changed_vs_JG=a in ("JN", "JP") and design != arms["JG"]["design"],
                       reserve_vetoes=sum(not measured[d]["lost"] for d in veto),
                       minimum=choice["minimum"], minimum_change=choice["minimum_change"],
                       worst_change=choice["worst_change"], fallen=choice["fallen"].bit_count())
    return dict(arms=arms, scores=measured, old_threshold=old, k2=base["k2"],
                distinct=base["distinct"], protect=protected,
                records=len(source)*len(paths), decision_hash=decision_hash(folder),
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

    arms = frozen["arms"]
    owners = {}
    for a in ARMS:
        item = arms[a]
        owner = owners.setdefault(item["design"], a)
        require(arms[owner]["threshold"] == item["threshold"], "design threshold conflict")
    names = {a+p+c for a, p, c in product(owners.values(), CONTROL, CORNERS)}
    raw = audit.read_traces(folder/"test.tsv", names, header=False)
    first, margins, peaks = {}, {}, {}
    error, prefix, sensitive = 0., 0, 0
    for a in ARMS:
        design = arms[a]["design"]
        owner = owners[design]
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
    return dict(first=first, margins=margins, peaks=peaks, owners=owners, records=len(raw),
                compared=len(table), prefix_ticks=prefix, sensitive=sensitive, max_abs_error=error)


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
                  rejected_candidates=sum(not t["admitted"] for x in models
                                          for t in x["scores"].values()))
    for a in ARMS:
        items = [x["arms"][a] for x in models]
        sums = ("forward", "undo", "edits", "net", "calibration", "probes", "presentations",
                "matched_presentations", "loses", "candidate_losses", "changed_by_guard",
                "changed_vs_JG", "reserve_vetoes", "fallen")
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
    require(len(IDS) == 48 and TOL == 1e-10 and TICKS == 1600, "test parameters")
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
        require(records == len(IDS)*3*30, "training coverage")
        for key, x in models.items():
            reverse = f"T{28-int(key[1:3])}{key[3:]}"
            require(x["old_threshold"] == models[reverse]["k2"], key+" previous K2")
        report.update(max_bound_error=max(x["max_bound_error"] for x in models.values()),
                      max_reserve_error=max(x["max_reserve_error"] for x in models.values()),
                      reserves=len(models)*len(DESIGNS)*len(PROBES),
                      matched_K2=len(models), matched_previous=sum(int(k[3:]) < 37 for k in IDS),
                      matched_previous_candidates=3*sum(int(k[3:]) < 37 for k in IDS),
                      matched_previous_decisions=3*sum(int(k[3:]) < 37 for k in IDS),
                      candidates=len(models)*len(DESIGNS), decisions=len(models)*len(ARMS))
    else:
        report.update(compared=sum(x["compared"] for x in models.values()),
                      prefix_ticks=sum(x["prefix_ticks"] for x in models.values()),
                      sensitive=sum(x["sensitive"] for x in models.values()))
        require(report["compared"] == 10560 and records == 44*sum(len(x["owners"]) for x in models.values()),
                "test coverage")
    summary = {}
    summarize = training_summary if training else test_summary
    for group in ("old", "new", "all"):
        subset = {k: m for k, m in models.items()
                  if group == "all" or (int(k[3:]) < 37) == (group == "old")}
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
