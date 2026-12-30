"""Reconstruct U05.12 independent optima, unit growth and probe-based choices.

Run on user-X99 from the study directory with domain or work/series12.
Only the three measured paths per transition enter the trajectory totals.
"""
import argparse
import csv
import json
from pathlib import Path

import prior_replay as recovery
import steps
from prior_replay import BUDGET, FIELDS, GAINS, IDS, PRIOR, VECTORS
from steps import delays, plus, require, target, verify_trial
from window_replay import REFERENCE, candidates, summary


MODES = ("A00", "N20", "M20")
DEADLINES = (*range(540, 641), 1020)
STRATEGIES = "AUCPG"
ORDERS = "NM"
CHOICE_FIELDS = "deadline strategy order slack mode offset steps edits final".split()


def probes(path, ids):
    observed = {}
    with path.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.reader(src, delimiter="\t"):
            require(len(row) == 6 and row[0] not in observed, f"{path} probe rows")
            times = list(map(int, row[1:]))
            require(all(0 <= t <= steps.N for t in times), f"{path} invalid probe time")
            observed[row[0]] = times
    require(set(observed) == set(ids), f"{path} transition IDs")
    return observed


def check_probes(folder, key, expected):
    """Verify all five measured times directly against the pre-growth traces."""
    i = int(key[-2:])
    names = [f"refP{i}", *(f"corner{i}_{d}" for d in ("mm", "mp", "pm", "pp"))]
    all_names = [*names, f"refN{i}", f"shiftP{i}", "edge1"]
    traces = steps.audit.read_traces(folder/"before.tsv", all_names, header=False)
    actual = [next(iter(steps.onsets(traces[name][:, 5])), steps.N) for name in names]
    require(actual == probes(folder/"probes.tsv", [key])[key] == expected,
            key+" pre-growth traces, measured probes and integer reference differ")


def slack(deadline, strategy, observed):
    if strategy in ("A", "U"):
        return 0 if strategy == "A" else 20
    selected = observed[:1] if strategy == "C" else observed
    if not all(520 <= tick <= 1020 for tick in selected):
        return 0
    allowance = deadline-max(selected)-(2 if strategy == "G" else 0)
    return min(20, max(0, allowance))


def optimum(options, order, width):
    """Enumerate all shifts in the permitted interval, including both ends."""
    first = options[0]["h"]
    feasible = [row for row in options if row["h"] <= first+width]
    primary, secondary = (("demonstrations", "edits") if order == "N"
                          else ("edits", "demonstrations"))
    require(order in ORDERS and 0 <= width <= 20, "choice domain")
    best = min(feasible, key=lambda row: (row[primary], row[secondary], row["h"]))
    tied = [row for row in feasible if row[primary] == best[primary]]
    both = [row for row in tied if row[secondary] == best[secondary]]
    high = feasible[-1]["h"]
    info = dict(width=width, upper_offset=high, margin=high-best["h"],
                candidates=len(feasible), optima=len(tied), tied=len(tied) > 1,
                last_optimum=tied[-1]["h"], joint_optima=len(both),
                secondary_changed=best["h"] != tied[0]["h"], selected_offset=best["h"],
                minimum_edits=min(row["edits"] for row in feasible),
                minimum_demonstrations=min(row["demonstrations"] for row in feasible))
    return best, info


def check_choices(folder, options, observations, models):
    # A shift uniquely fixes the endpoint and the unit-speed schedule.
    # Resolve the earliest measured representative only after enumerating
    # the optima for the requested order, even when N and M are identical.
    owner = {}
    for mode in MODES:
        row = models[mode]
        require(row["aligned"], f"{folder} unconfirmed {mode}")
        owner.setdefault(row["offset"], mode)
    schedule = ((d, strategy, order) for d in DEADLINES for strategy in STRATEGIES
                for order in ORDERS)
    count = 0
    with (folder/"choices.tsv").open(encoding="utf-8-sig", newline="") as src:
        rows = csv.reader(src, delimiter="\t")
        require(next(rows, None) == CHOICE_FIELDS, f"{folder} choices schema")
        for actual, (d, strategy, order) in zip(rows, schedule, strict=True):
            width = slack(d, strategy, observations)
            choice, _ = optimum(options, order, width)
            h = choice["h"]
            require(h in owner, f"{folder} no measured trajectory for shift {h}")
            mode = owner[h]
            row = models[mode]
            require((row["demonstrations"], row["edits"], row["final"]) ==
                    (choice["demonstrations"], choice["edits"], choice["final"]),
                    f"{folder} {mode} representative mismatch")
            expected = [str(d), strategy, order, str(width), mode, str(h),
                        str(choice["demonstrations"]), str(choice["edits"]),
                        ",".join(map(str, choice["final"]))]
            require(actual == expected, f"{folder} choices line {rows.line_num} "
                    f"recorded {actual}, expected {expected}")
            count += 1
    return count


def read_log(folder):
    groups = {mode: [] for mode in MODES}
    labels = []
    with (folder/"steps.tsv").open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, delimiter="\t")
        require(reader.fieldnames == FIELDS, f"{folder} schema")
        previous = -1
        for row in reader:
            where = f"{folder} line {reader.line_num}"
            mode = row["mode"]
            require(row["case"] == "steady" and mode in MODES and
                    None not in row and None not in row.values(), where+" case or fields")
            position = MODES.index(mode)
            require(previous <= position <= previous+1, where+" mode order")
            previous = position
            for name in VECTORS:
                row[name] = list(map(int, row[name].split(",")))
                require(len(row[name]) == 6, where+" vector "+name)
            for name in ("t", "check", "ack", "c", "next"):
                row[name] = int(row[name])
            row["signal"] = None if row["signal"] == "NA" else int(row["signal"])
            groups[mode].append(row)
            require(row["t"] == len(groups[mode]) <= BUDGET, where+" numbering")
            labels.append(f"steady_{mode}_{row['t']:02d}")
    require(all(groups.values()), f"{folder} missing modes")
    return groups, labels


def replay(key, mode, history, traces, paths, refs, frozen, src, to, options):
    # A00 has exactly one feasible clock, independently of order.
    best, info = optimum(options, "M" if mode == "M20" else "N", int(mode[1:]))
    h, goal = best["h"], best["final"]
    first = options[0]["h"]
    origin, initial = frozen[src]["final"], frozen[src]["offset"]
    source = target(int(key[-2:]))
    worst = 0.

    def at(k):
        # Reconstruct each state from the independent endpoint and elapsed
        # work steps. No measured decision feeds back into the reference.
        clock = initial+max(-k, min(h-initial, k))
        lengths = [x+max(-k, min(y-x, k)) for x, y in zip(origin, goal, strict=True)]
        return clock, lengths

    for n, actual in enumerate(history, 1):
        name = f"steady_{mode}_{n:02d}"
        c, before = at(max(0, n-3))
        if traces is None:
            fronts = frozen[to]["stem"]
        else:
            fronts, err = verify_trial(name, traces[name], source, GAINS[to], paths, before)
            require(err <= 1e-10 and fronts == frozen[to]["stem"], f"{key} {name} active arrivals")
            worst = max(worst, err)
        arrivals = plus(fronts, before)
        require(all(0 <= a < steps.N for a in arrivals), f"{key} {name} missing contact")
        phase = "probe" if n <= 2 else "learn"
        ack = -1
        if n >= 3 and c == h:
            ack = int(all(a == r+c for a, r in zip(arrivals, refs, strict=True)))
        status = "aligned" if ack == 1 else "budget" if n == BUDGET else "running"
        next_c, after = at(max(0, n-2)) if status == "running" else (c, before)
        expected = dict(case="steady", mode=mode, t=n, gain=to, phase=phase,
                        check=-1 if n == 1 else 0, signal=h if n == 3 else None,
                        ack=ack, c=c, next=next_c, before=before, arrivals=arrivals,
                        after=after, status=status)
        require(actual == expected, f"{key} {name} recorded {actual}, expected {expected}")
        require((status != "running") == (n == len(history)), f"{key} {name} termination")

    aligned = status == "aligned"
    stats = recovery.costs(history, origin, after, goal, delays(paths))
    require(stats["checks"] == len(history)-1 and stats["probes"] == 2 and
            stats["signals"] == 1 and stats["reverse_edits"] == stats["direction_changes"] == 0,
            f"{key} {mode} observations and monotone schedule")
    require(len(history) == min(BUDGET, best["demonstrations"]) and
            aligned == (best["demonstrations"] <= BUDGET), f"{key} {mode} budget")
    if aligned:
        require(after == goal and next_c == h and stats["edits"] == best["edits"] and
                stats["final_links"] == best["links"], f"{key} {mode} endpoint and cost")
    stats.update(info)
    stats.update(mode=mode, start_gain=src, final_gain=to, status=status, aligned=aligned,
                 refused=not aligned, canonical=aligned and h == first, start=origin,
                 initial_offset=initial, final=after, offset=next_c, goal=goal,
                 optimal_offset=first, extra_offset=h-first, extra_links=sum(goal)-options[0]["links"],
                 expected_edits=best["edits"], expected_demonstrations=best["demonstrations"],
                 prior_edits=frozen[src]["edits"], prior_demonstrations=frozen[src]["demonstrations"],
                 total_edits=frozen[src]["edits"]+stats["edits"],
                 total_demonstrations=frozen[src]["demonstrations"]+len(history),
                 max_abs_error=worst if traces is not None else None, history=history)
    return stats


def one(root, key, previous, active, observed):
    folder = root/key
    paths, refs, frozen, src, to = recovery.pair(key, previous)
    options = candidates(refs, frozen, src, to)
    groups, labels = read_log(folder)
    traces = None
    if active:
        check_probes(folder, key, observed)
        path = folder/"iterations.tsv"
        traces = steps.audit.read_traces(path, labels, header=False)
        with path.open("rb") as stream:
            for label in labels:
                prefix = label.encode("ascii")+b"\t"
                require(all(stream.readline().startswith(prefix) for _ in range(steps.N)),
                        f"{key} unexpected record order at {label}")
            require(not stream.read(1), f"{key} extra record")
    models = {mode: replay(key, mode, groups[mode], traces, paths, refs, frozen, src, to, options)
              for mode in MODES}
    baseline = models["A00"]
    control = recovery.read_log(REFERENCE/key)[0]["steady", "P"]
    for row, old in zip(baseline["history"], control, strict=True):
        expected = baseline["optimal_offset"]-row["c"] if row["phase"] == "learn" else None
        require(dict(row, mode="P", signal=expected) == old, f"{key} A00 vs P at {row['t']}")
    for mode, row in models.items():
        same = (row["offset"], row["final"]) == (baseline["offset"], baseline["final"])
        row.update(different_from_A00=not same, comparable=row["aligned"] and baseline["aligned"])
        for field in ("demonstrations", "edits"):
            delta = row[field]-baseline[field]
            row[field+"_minus_A00"] = delta
            for tag, flag in (("less", delta < 0), ("equal", delta == 0), ("more", delta > 0)):
                row[field+"_"+tag+"_A00"] = row["comparable"] and flag
        if row["comparable"]:
            require(row["extra_links"] == len(refs)*row["extra_offset"], key+" common shift")
    return models, check_choices(folder, options, observed, models)


def main(root, ids):
    active = root.name == "series12"
    require(active or root.name == "domain", "expected domain or work/series12")
    require(not ids or (active and set(ids) <= set(IDS) and len(ids) == len(set(ids))), "invalid subset")
    previous = json.loads((PRIOR/"steps.json").read_text())
    require(previous["ok"], "U05.09 audit failed")
    observed = probes(Path("protocol/probes.tsv"), IDS)
    dest = root/"replay.json"
    if not ids:
        require(not dest.exists(), f"would replace {dest}")
    models, choices = {}, 0
    for key in ids or IDS:
        models[key], checked = one(root, key, previous, active, observed[key])
        choices += checked
    all_rows = [r for modes in models.values() for r in modes.values()]
    overall = summary(all_rows)
    matched = 0
    if active:
        other = Path("domain")
        integer = json.loads((other/"replay.json").read_text())
        require(integer["ok"] and not integer["active"] and set(integer["models"]) == set(IDS),
                "integer replay")
        for key in models:
            for file in ("steps.tsv", "choices.tsv"):
                require((root/key/file).read_bytes() == (other/key/file).read_bytes(),
                        key+" integer/active "+file)
            for mode, row in models[key].items():
                require(dict(row, max_abs_error=None) == integer["models"][key][mode],
                        f"{key} {mode} integer/active replay")
                matched += 1
        require(ids or choices == integer["choices"], "integer/active decisions")
    if ids:
        print(dict(partial=ids, matched_integer=matched, choices=choices,
                   max_abs_error=overall["max_abs_error"]))
        return
    require(len(models) == 56 and len(all_rows) == 168 and
            choices == len(models)*len(DEADLINES)*len(STRATEGIES)*len(ORDERS), "series coverage")
    totals, groups = {}, {}
    for mode in MODES:
        totals[mode] = summary([rows[mode] for rows in models.values()])
        groups[mode] = {to: summary([rows[mode] for key, rows in models.items() if key[1:3] == to])
                        for to in GAINS}
        print(mode, {k: totals[mode][k] for k in ("aligned", "demonstrations", "edits", "added",
                    "removed", "untouched_paths", "final_links", "commands", "checks", "ack",
                    "extra_offset_histogram", "max_abs_error")})
    data = dict(ok=True, active=active, cases=len(models), series=len(all_rows), matched_integer=matched,
                matched_P=len(models), choices=choices, demonstrations=overall["demonstrations"],
                max_abs_error=overall["max_abs_error"], totals=totals, groups=groups,
                overall=overall, models=models,
                notes=["Each choice reuses a measured trajectory and is counted separately.",
                       "Adaptive demonstrations include two stability probes and confirmation.",
                       "Prior W, deadline probes and K2 are outside adaptive demonstrations.",
                       "The prior W training is counted once per trajectory in total_* fields.",
                       "Optima count ties on the primary cost. Joint optima use both costs."])
    with dest.open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")
    print({k: v for k, v in data.items() if not isinstance(v, (dict, list))})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("ids", nargs="*", help="active read-only verification of selected IDs")
    args = parser.parse_args()
    main(args.directory, args.ids)
