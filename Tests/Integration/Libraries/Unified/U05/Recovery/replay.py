"""Independent U05.10 trajectory and cost audit on user-X99."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import steps
from steps import require, target, verify_trial, delays, analytical, plus, difference, distance

PRIOR = Path("../U05-09/work/series09")
GAINS = {"12": 1.2, "16": 1.6}
IDS = tuple(f"T{code}{i:02d}" for code in GAINS for i in range(1, 29))


def pair(key, previous):
    """Read the fixed dendrites and independently recompute both stationary endpoints."""
    i, to = int(key[-2:]), key[1:3]
    src = "16" if to == "12" else "12"
    paths, refs, _ = steps.direct(PRIOR, i)
    source = target(i)
    for code in (src, to):
        suffix = code+key[-2:]
        w = previous["models"]["W"+suffix]
        q = previous["models"]["Q"+suffix]
        saved = steps.audit.check_paths(PRIOR/("W"+suffix), i)
        require([p[:4] for p in paths] == [p[:4] for p in saved], key+" fixed paths")
        stem, _ = steps.cold(PRIOR/("W"+suffix), i, GAINS[code], saved)
        clock, final, feasible = analytical(refs, stem)
        first = w["history"][0]
        require(first["before"] == delays(paths) and difference(first["contacts"], first["before"]) == stem,
                key+" U05.09 first W observation")
        require(feasible and final == w["final"] == q["final"] == delays(saved)
                and clock == w["offset"] == q["offset"] and w["converged"] and q["converged"]
                and source == w["source"] == q["source"]
                and w["stem"] == q["stem"] == stem
                and w["direct"] == q["direct"] == delays(paths), key+" U05.09 calibration")
    return paths, refs, {code: previous["models"]["W"+code+key[-2:]] for code in (src, to)}, src, to


CASES = {"steady": "BRCP", "pulse": "RCP"}
FIELDS = "case mode t gain phase check signal ack c next before arrivals after status".split()
VECTORS = ("before", "arrivals", "after")
BUDGET = 40


def read_log(folder):
    groups = {(case, mode): [] for case, modes in CASES.items() for mode in modes}
    labels = []
    with (folder/"steps.tsv").open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, delimiter="\t")
        require(reader.fieldnames == FIELDS, f"{folder} schema")
        for record in reader:
            case, mode = record["case"], record["mode"]
            require((case, mode) in groups and None not in record, f"{folder} row {reader.line_num}")
            series = groups[case, mode]
            for field in VECTORS:
                record[field] = list(map(int, record[field].split(",")))
                require(len(record[field]) == 6, f"{folder} vector {field}")
            for field in ("t", "check", "ack", "c", "next"):
                record[field] = int(record[field])
            record["signal"] = None if record["signal"] == "NA" else int(record["signal"])
            series.append(record)
            require(record["t"] == len(series) <= BUDGET, f"{folder} numbering {case} {mode}")
            labels.append(f"{case}_{mode}_{len(series):02d}")
    require(all(groups.values()), f"{folder} incomplete cases")
    return groups, labels


def sign(x):
    return int(x > 0) - int(x < 0)


def duration(start, end):
    return max(map(abs, difference(start, end)))


def replay(key, case, mode, records, traces, paths, refs, frozen, src, to):
    i = int(key[-2:])
    source = target(i)
    base = delays(paths)
    start = base if mode == "B" else frozen[src]["final"]
    c0 = 0 if mode == "B" else frozen[src]["offset"]
    b, clock = start, c0
    prev, same = None, 0
    history = []
    worst = 0.
    for n, actual in enumerate(records, 1):
        name = f"{case}_{mode}_{n:02d}"
        gain = src if case == "pulse" and n > 1 else to
        if traces is None:
            fronts = frozen[gain]["stem"]
        else:
            fronts, err = verify_trial(name, traces[name], source, GAINS[gain], paths, b)
            require(err <= 1e-10 and fronts == frozen[gain]["stem"], f"{key} {name} active arrivals")
            worst = max(worst, err)
        arrivals = plus(fronts, b)
        require(all(0 <= a < steps.N for a in arrivals), f"{key} {name} missing contact")
        # A change in the gain label alone is invisible to the learner.
        observed = difference(arrivals, b)
        check = -1 if prev is None else int(observed != prev)
        same = same+1 if check == 0 else 1
        prev = observed
        e = [a-r-clock for a, r in zip(arrivals, refs, strict=True)]
        signal, ack = None, -1
        next_b, next_c = b, clock
        status = "running"
        if same <= 2:
            phase = "probe"
        elif mode == "R" and (clock or b != base) and history[-1]["phase"] != "learn":
            phase = "rollback"
            next_b = [x+sign(y-x) for x, y in zip(b, base, strict=True)]
            next_c = clock-sign(clock)
        else:
            phase = "learn"
            signal = max(-clock, max(1+r-x for r, x in zip(e, b, strict=True)))
            if mode == "C":
                signal = max(0, signal)
            if signal == 0:
                ack = int(not any(e))
            if ack == 1:
                status = "aligned"
            else:
                next_c = clock+sign(signal)
                next_b = [x+sign(signal-r) for x, r in zip(b, e, strict=True)]
        if status != "aligned":
            if n == BUDGET:
                status = "budget"
            elif not all(1 <= x <= 641 for x in next_b):
                status = "limit"
            if status != "running":
                next_c, next_b = clock, b
        expected = {"case": case, "mode": mode, "t": n, "gain": gain, "phase": phase,
                    "check": check, "signal": signal, "ack": ack, "c": clock, "next": next_c,
                    "before": b, "arrivals": arrivals, "after": next_b, "status": status}
        require(actual == expected, f"{key} {name} recorded {actual}, expected {expected}")
        require((status != "running") == (n == len(records)), f"{key} {name} termination")
        history.append(expected)
        b, clock = next_b, next_c

    final_gain = src if case == "pulse" else to
    target_row = frozen[final_gain]
    goal, optimal = target_row["final"], target_row["offset"]
    probes = 2+int(case == "pulse" and frozen[src]["stem"] != frozen[to]["stem"])
    lower = probes+1+max(abs(optimal-c0), duration(start, goal))
    if mode == "R":
        # R must complete even an unnecessary rollback, without further probes.
        rollback = max(c0, duration(start, base))
        predicted = probes+rollback+1+max(optimal, duration(base, goal))
        min_edits = distance(start, base)+distance(base, goal)
    else:
        rollback = 0
        predicted = lower
        min_edits = distance(start, goal)
    forced = max(c0, optimal) if mode == "C" else optimal
    endpoint = [x+forced-optimal for x in goal]
    if mode == "C":
        predicted = probes+1+max(abs(forced-c0), duration(start, endpoint))
        min_edits = distance(start, endpoint)

    report = costs(history, start, b, goal, base)
    require(report["probes"] == probes, f"{key} {case} {mode} probes")
    aligned = status == "aligned"
    if aligned:
        require(clock == forced and b == endpoint and not any(e), f"{key} {case} {mode} endpoint")
        require(report["rollback"] == rollback and len(history) == predicted
                and report["edits"] == min_edits, f"{key} {case} {mode} schedule bounds")
        if mode == "R":
            anchor = history[probes+rollback]
            require(anchor["phase"] == "learn" and anchor["c"] == 0 and anchor["before"] == base,
                    f"{key} {case} incomplete reset")
    old_steps = 0 if mode == "B" else frozen[src]["demonstrations"]
    old_edits = 0 if mode == "B" else frozen[src]["edits"]
    canonical = aligned and b == goal and clock == optimal
    report.update(equal_delays=frozen[src]["stem"] == frozen[to]["stem"],
                  case=case, mode=mode, start_gain=None if mode == "B" else src, final_gain=final_gain,
                  status=status, aligned=aligned, canonical=canonical, refused=not aligned,
                  same_geometry=b == goal, wrong_end=aligned and not canonical,
                  start=start, initial_offset=c0, final=b, offset=clock, goal=goal, optimal_offset=optimal,
                  extra_offset=clock-optimal, distance_to_goal=distance(b, goal),
                  minimum_demonstrations=lower, expected_demonstrations=predicted,
                  shortest_edits=distance(start, goal), expected_edits=min_edits,
                  prior_demonstrations=old_steps, prior_edits=old_edits,
                  total_demonstrations=old_steps+len(history), total_edits=old_edits+report["edits"],
                  max_abs_error=worst if traces is not None else None, history=history)
    return report


def costs(history, start, final, goal, base):
    minimum = start[:]
    added = removed = reversals = 0
    direction = [0]*len(start)
    phases = Counter()
    for row in history:
        name = row["phase"]
        phases[name] += 1
        for j, (a, b, target_value) in enumerate(zip(row["before"], row["after"], goal, strict=True)):
            delta = b-a
            require(abs(delta) <= 1, "unit edit")
            if delta:
                minimum[j] = min(minimum[j], b)
                added += int(delta > 0)
                removed += int(delta < 0)
                reversals += int(direction[j]*delta < 0)
                direction[j] = delta
                phases[name+"_edits"] += 1
                phases[name+"_away"] += int(abs(b-target_value) > abs(a-target_value))
        shift = row["next"]-row["c"]
        require(abs(shift) <= 1, "clock step")
        phases["up"] += int(shift > 0)
        phases["down"] += int(shift < 0)
        phases["joint"] += int(shift != 0 and row["before"] != row["after"])
    edits = added+removed
    retained = sum(minimum)
    common = sum(min(a, b) for a, b in zip(start, final, strict=True))
    away = phases["rollback_away"]+phases["learn_away"]
    require(edits+distance(final, goal) == distance(start, goal)+2*away, "edit accounting")
    return dict(paths=len(start), untouched_paths=direction.count(0),
                unchanged_lengths=sum(x == y for x, y in zip(start, final, strict=True)),
                retained_by_path=minimum, untouched_structure=not edits,
                demonstrations=len(history), probes=phases["probe"], rollback=phases["rollback"],
                learn=phases["learn"], edits=edits, added=added, removed=removed,
                rollback_checks=phases["rollback"], rollback_edits=phases["rollback_edits"],
                learn_edits=phases["learn_edits"],
                rollback_away=phases["rollback_away"], learn_away=phases["learn_away"],
                reverse_edits=away, direction_changes=reversals, shift_up=phases["up"],
                shift_down=phases["down"], joint_steps=phases["joint"],
                direct_links=sum(base), initial_links=sum(start), final_links=sum(final),
                retained_links=retained, shared_links=common, readded_links=common-retained,
                changes=sum(r["check"] == 1 for r in history),
                checks=sum(r["check"] >= 0 for r in history),
                signals=sum(r["signal"] is not None for r in history),
                zero_signals=sum(r["signal"] == 0 for r in history),
                positive_signals=sum(r["signal"] is not None and r["signal"] > 0 for r in history),
                negative_signals=sum(r["signal"] is not None and r["signal"] < 0 for r in history),
                acknowledgments=sum(r["ack"] >= 0 for r in history))


def one(root, key, previous, active):
    folder = root/key
    paths, refs, frozen, src, to = pair(key, previous)
    groups, labels = read_log(folder)
    traces = None
    if active:
        # The integer reference remains independent of the recorded voltages.
        trace = folder/"iterations.tsv"
        traces = steps.audit.read_traces(trace, labels, header=False)
        with trace.open("rb") as src_file:
            for name in labels:
                prefix = name.encode("ascii")+b"\t"
                require(all(src_file.readline().startswith(prefix) for _ in range(steps.N)),
                        f"{key} unexpected trial order at {name}")
            require(not src_file.read(1), f"{key} extra trial")
    results = {}
    for case, modes in CASES.items():
        results[case] = {}
        for mode in modes:
            results[case][mode] = replay(key, case, mode, groups[case, mode], traces,
                                          paths, refs, frozen, src, to)
    return results


def compare(models):
    for key, cases in models.items():
        for case, modes in cases.items():
            for mode, row in modes.items():
                # B always starts from D. For pulse, B has to learn the old
                # (restored) profile. Its measured run is in the opposite T.
                other = "T"+row["final_gain"]+key[-2:]
                ref = models[other]["steady"]["B"]
                require(ref["canonical"] and ref["final"] == row["goal"] and
                        ref["offset"] == row["optimal_offset"], f"{key} {other} baseline")
                same = row["final"] == ref["final"] and row["offset"] == ref["offset"]
                row.update(baseline=other, matches_baseline=same, comparable=same and row["canonical"],
                           baseline_demonstrations=ref["demonstrations"], baseline_edits=ref["edits"])
                for field in ("demonstrations", "edits"):
                    row[field+"_minus_B"] = row[field]-ref[field]
                    row["total_"+field+"_minus_B"] = row["total_"+field]-ref[field]
                    row[field+"_less_than_B"] = row[field] < ref[field]
                    row[field+"_equal_B"] = row[field] == ref[field]
                    row[field+"_more_than_B"] = row[field] > ref[field]


def summary(members):
    require(members, "empty group")
    totals = {field: sum(row[field] for row in members)
              for field, value in members[0].items() if type(value) in (bool, int)}
    errors = [row["max_abs_error"] for row in members if row["max_abs_error"] is not None]
    totals.update(untouched_fraction=totals["untouched_paths"]/totals["paths"],
                  retained_fraction=totals["retained_links"]/totals["initial_links"],
                  series=len(members), max_abs_error=max(errors, default=None),
                  min_steps=min(row["demonstrations"] for row in members),
                  max_steps=max(row["demonstrations"] for row in members),
                  statuses=dict(Counter(row["status"] for row in members)),
                  histogram=dict(sorted(Counter(row["demonstrations"] for row in members).items())))
    return totals


def report(models, active):
    compare(models)
    totals, groups, subsets = {}, {}, {}
    for case, modes in CASES.items():
        totals[case], groups[case], subsets[case] = {}, {}, {}
        for mode in modes:
            rows = {k: cases[case][mode] for k, cases in models.items()}
            totals[case][mode] = summary(list(rows.values()))
            groups[case][mode] = {code: summary([v for k, v in rows.items() if k[1:3] == code])
                                  for code in GAINS}
            subsets[case][mode] = {}
            for label, same in (("equal", True), ("different", False)):
                subset = [v for v in rows.values() if v["equal_delays"] == same]
                if subset:
                    subsets[case][mode][label] = summary(subset)
            row = totals[case][mode]
            print(case, mode, {k: row[k] for k in ("series", "aligned", "canonical", "wrong_end",
                  "demonstrations", "edits", "total_demonstrations", "total_edits", "retained_links",
                  "rollback_edits", "learn_edits", "max_abs_error")}, flush=True)
    records = [row for cases in models.values() for modes in cases.values() for row in modes.values()]
    overall = summary(records)
    require(len(models) == 56 and len(records) == 392, "transition coverage")
    return dict(ok=True, active=active, cases=len(models), series=len(records),
                demonstrations=overall["demonstrations"], max_abs_error=overall["max_abs_error"],
                totals=totals, groups=groups, subsets=subsets, models=models,
                notes=["ok denotes successful replay, not necessarily canonical geometry.",
                       "All demonstrations include probes and final confirmation.",
                       "B starts from D, with no prior cost. Other totals include one prior W.",
                       "Pulse compares to steady B at the restored gain in the opposite direction.",
                       "Costs relative to B must be interpreted together with comparable and wrong_end.",
                       "Retained links count the shortest prefix on each branch assuming distal edits.",
                       "Away counts refer to the canonical final vector, including during rollback."])


def main(root, ids):
    active = root.name == "series10"
    require(active or root.name == "domain", "expected domain or work/series10")
    require(not ids or (active and set(ids) <= set(IDS) and len(ids) == len(set(ids))), "invalid subset")
    previous = json.loads((PRIOR/"steps.json").read_text())
    require(previous["ok"], "U05.09 audit failed")
    dest = root/"replay.json"
    if not ids:
        require(not dest.exists(), f"would replace {dest}")
    models = {}
    for key in ids or IDS:
        models[key] = one(root, key, previous, active)
        if ids:
            print(key, [(case, mode, m["status"], m["canonical"], m["demonstrations"], m["edits"],
                         m["max_abs_error"]) for case, rows in models[key].items() for mode, m in rows.items()])
    if ids:
        return
    data = report(models, active)
    if active:
        other = Path("domain")
        integer = json.loads((other/"replay.json").read_text())
        require(integer["ok"] and not integer["active"], "integer replay")
        for key in IDS:
            require((root/key/"steps.tsv").read_bytes() == (other/key/"steps.tsv").read_bytes(),
                    key+" integer/active steps")
            for case, modes in models[key].items():
                for mode, row in modes.items():
                    require(dict(row, max_abs_error=None) == integer["models"][key][case][mode],
                            f"{key} {case} {mode} integer/active replay")
        data["matched_integer"] = data["series"]
    with dest.open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")
    print({k: v for k, v in data.items() if not isinstance(v, (dict, list))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("ids", nargs="*")
    ns = parser.parse_args()
    main(ns.directory, ns.ids)
