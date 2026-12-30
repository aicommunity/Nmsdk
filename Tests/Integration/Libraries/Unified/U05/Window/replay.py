"""Independent U05.11 audit of observed choices, trajectories and costs on user-X99.

Run from the study directory with either domain or work/series11. The initial
state and input events come from U05.09. U05.10 P is a check after replay.
"""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

import prior_replay as recovery
import steps
from prior_replay import BUDGET, FIELDS, GAINS, IDS, PRIOR, VECTORS
from steps import delays, difference, distance, plus, require, target, verify_trial


MODES = ("A00", "E01", "T01", "E20", "T20")
REFERENCE = Path("../U05-10/domain")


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
            require(row["t"] == len(groups[mode]) <= BUDGET, where+" presentation number")
            labels.append(f"steady_{mode}_{row['t']:02d}")
    require(all(groups.values()), f"{folder} missing modes")
    return groups, labels


def candidates(refs, frozen, src, to):
    """Enumerate feasible endpoints without using the selector or its formulas."""
    origin = frozen[src]["final"]
    initial = frozen[src]["offset"]
    # At contact j the target time is refs[j]+h, so the required number
    # of links is this time minus the output onset of the active segment.
    prefix = difference(refs, frozen[to]["stem"])
    rows = []
    for h in range(642-max(prefix)):
        final = [b+h for b in prefix]
        if max(refs)+h >= steps.N or not all(1 <= b <= 641 for b in final):
            continue
        if rows and h > rows[0]["h"]+20:
            break
        changes = difference(final, origin)
        work = max(map(abs, changes+[h-initial]))
        rows.append(dict(h=h, final=final, edits=distance(origin, final),
                         demonstrations=work+3, links=sum(final)))
    require(rows and rows[0]["h"] == frozen[to]["offset"] and
            rows[0]["final"] == frozen[to]["final"], "first feasible endpoint vs W")
    return rows


def choose(options, mode):
    width = int(mode[1:])
    first = options[0]["h"]
    feasible = [row for row in options if row["h"] <= first+width]
    metric = {"A": "h", "E": "edits", "T": "demonstrations"}[mode[0]]
    best = min(row[metric] for row in feasible)
    tied = [row for row in feasible if row[metric] == best]
    # Shortest total length and largest right margin both break ties
    # in favour of the smallest h.
    choice = min(tied, key=lambda row: row["h"])
    high = feasible[-1]["h"]
    require(choice["links"] == min(row["links"] for row in tied), mode+" tie")
    selection = dict(width=width, upper_offset=high, margin=high-choice["h"],
                     candidates=len(feasible), optima=len(tied), tied=len(tied) > 1,
                     last_optimum=tied[-1]["h"], selected_offset=choice["h"],
                     minimum_edits=min(row["edits"] for row in feasible),
                     minimum_demonstrations=min(row["demonstrations"] for row in feasible))
    return choice, selection


def replay(key, mode, history, traces, paths, refs, frozen, src, to, options):
    choice, info = choose(options, mode)
    origin = frozen[src]["final"]
    initial = frozen[src]["offset"]
    h, goal = choice["h"], choice["final"]
    first = options[0]["h"]
    source = target(int(key[-2:]))
    worst = 0.
    # At work step k a unit-speed schedule moves by at most k towards
    # the independently found endpoint. This does not read back the
    # learner's current lengths, commands or convergence flag.
    def at(k):
        diff = h-initial
        clock = initial+max(-k, min(diff, k))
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
    require(len(history) == min(BUDGET, choice["demonstrations"]) and
            aligned == (choice["demonstrations"] <= BUDGET), f"{key} {mode} deadline")
    if aligned:
        require(after == goal and next_c == h and stats["edits"] == choice["edits"] and
                stats["final_links"] == choice["links"], f"{key} {mode} endpoint and cost")
    stats.update(info)
    stats.update(mode=mode, start_gain=src, final_gain=to, status=status, aligned=aligned,
                 refused=not aligned, canonical=aligned and h == first, start=origin,
                 initial_offset=initial, final=after, offset=next_c, goal=goal,
                 optimal_offset=first, extra_offset=h-first, extra_links=sum(goal)-options[0]["links"],
                 expected_edits=choice["edits"], expected_demonstrations=choice["demonstrations"],
                 prior_edits=frozen[src]["edits"], prior_demonstrations=frozen[src]["demonstrations"],
                 total_edits=frozen[src]["edits"]+stats["edits"],
                 total_demonstrations=frozen[src]["demonstrations"]+len(history),
                 max_abs_error=worst if traces is not None else None, history=history)
    return stats


def one(root, key, previous, active):
    folder = root/key
    paths, refs, frozen, src, to = recovery.pair(key, previous)
    options = candidates(refs, frozen, src, to)
    groups, labels = read_log(folder)
    traces = None
    if active:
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
            if mode.startswith("E"):
                require(row["edits"] <= baseline["edits"], key+" E bound")
            if mode.startswith("T"):
                require(row["demonstrations"] <= baseline["demonstrations"], key+" T bound")
    return models


def summary(rows):
    out = recovery.summary(rows)
    for field in ("extra_offset", "selected_offset", "margin", "optima"):
        out[field+"_histogram"] = dict(sorted(Counter(r[field] for r in rows).items()))
    out["commands"] = out["signals"]
    out["ack"] = out["acknowledgments"]
    return out


def main(root, ids):
    active = root.name == "series11"
    require(active or root.name == "domain", "expected domain or work/series11")
    require(not ids or (active and set(ids) <= set(IDS) and len(ids) == len(set(ids))), "invalid subset")
    previous = json.loads((PRIOR/"steps.json").read_text())
    require(previous["ok"], "U05.09 audit failed")
    dest = root/"replay.json"
    if not ids:
        require(not dest.exists(), f"would replace {dest}")
    models = {key: one(root, key, previous, active) for key in ids or IDS}
    all_rows = [r for modes in models.values() for r in modes.values()]
    overall = summary(all_rows)
    matched = 0
    if active:
        other = Path("domain")
        integer = json.loads((other/"replay.json").read_text())
        require(integer["ok"] and not integer["active"] and set(integer["models"]) == set(IDS),
                "integer replay")
        for key in models:
            require((root/key/"steps.tsv").read_bytes() == (other/key/"steps.tsv").read_bytes(),
                    key+" integer/active steps")
            for mode, row in models[key].items():
                require(dict(row, max_abs_error=None) == integer["models"][key][mode],
                        f"{key} {mode} integer/active replay")
                matched += 1
    if ids:
        print(dict(partial=ids, matched_integer=matched, max_abs_error=overall["max_abs_error"]))
        return
    require(len(models) == 56 and len(all_rows) == 280, "series coverage")
    totals, groups = {}, {}
    for mode in MODES:
        totals[mode] = summary([rows[mode] for rows in models.values()])
        groups[mode] = {to: summary([rows[mode] for key, rows in models.items() if key[1:3] == to])
                        for to in GAINS}
        print(mode, {k: totals[mode][k] for k in ("aligned", "demonstrations", "edits", "added",
                    "removed", "untouched_paths", "final_links", "commands", "checks", "ack",
                    "extra_offset_histogram", "max_abs_error")})
    data = dict(ok=True, active=active, cases=len(models), series=len(all_rows), matched_integer=matched,
                matched_P=len(models), demonstrations=overall["demonstrations"],
                max_abs_error=overall["max_abs_error"], totals=totals, groups=groups,
                overall=overall, models=models,
                notes=["Signals count absolute clocks sent once on presentation 3.",
                       "Checks compare successive input timings after local delay removal.",
                       "Acks test equality when the clock equals the selected offset.",
                       "Margin concerns the feasible clock interval, not the output crossing.",
                       "Comparisons with A00 count wins and losses among jointly aligned runs.",
                       "The prior W training is counted once per trajectory in total_* fields."])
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
