"""Audit U05.13 prefix queries against U05.12. Run on the comparison server.

From U05-13: python3 tools/check_queries.py work/queries.tsv work/check_queries.json
The input is checked before any recognition or return maps are opened.
"""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
from itertools import product
import json
from pathlib import Path

import numpy as np


DEADLINES = (*range(540, 641), 1020)
GAINS = ("12", "16")
GUARDS = {"P": 0, "G": 2}
MODES = ("A00", "N20", "M20")
FULL = {"A": 0, "U": 0, "C": 1, "P": 5, "G": 5}
SAMPLES = {"regular": "new_k2", "shift12": "shift12", "shift73": "shift73"}
PANELS = {"old": (104, 301, 191, 477), "edge": (101, 284, 186, 479),
          "equal": (132, 363, 242, 458), "new01": (151, 422, 195, 330),
          "new02": (121, 423, 190, 295), "new03": (168, 424, 230, 355),
          "new04": (111, 269, 199, 471)}
REQUESTS = tuple(product(DEADLINES, FULL, "NM"))
FIELDS = "key deadline order guard n slack h growth edits repr".split()


def require(condition, context):
    if not condition:
        raise ValueError(context)


def table(file, sep="\t"):
    with file.open(encoding="utf-8-sig", newline="") as src:
        reader = csv.DictReader(src, delimiter=sep)
        for row in reader:
            require(None not in row and None not in row.values(), f"{file}:{reader.line_num}")
            yield row


def index(rows, columns):
    result = {}
    for row in rows:
        key = tuple(row[name] for name in columns.split())
        require(key not in result, f"duplicate row {key}")
        result[key] = row
    return result


def vector(encoded):
    return tuple(map(int, encoded.split(",")))


def clocks(folder, reference):
    """Enumerate feasible final trees directly, without median or midpoint formulas."""
    trials = list(table(folder/"steps.tsv"))
    first = trials[0]
    start, event = vector(first["before"]), vector(first["arrivals"])
    initial = int(first["c"])
    refs = tuple(map(int, reference.read_text(encoding="utf-8-sig").split()))
    require(len(start) == len(event) == len(refs) == 6, folder)
    # Subtract the current relay counts once to recover pre-relay arrival times.
    incoming = tuple(a-b for a, b in zip(event, start))
    feasible = {}
    for h in range(1600-max(refs)):
        goal = tuple(r+h-u for r, u in zip(refs, incoming))
        if min(goal) < 1 or max(goal) > 641:
            continue
        changes = [abs(b-a) for a, b in zip(start, goal)]
        feasible[h] = (3+max(abs(initial-h), *changes), sum(changes), goal)
        if len(feasible) == 21:
            break
    low = min(feasible)
    owners = {}
    for mode in MODES:
        steps = [t for t in trials if t["mode"] == mode]
        h = int(steps[-1]["next"])
        owners.setdefault(h, mode)
        growth, edits, goal = feasible[h]
        require(growth == len(steps) <= 40 and steps[-1]["status"] == "aligned", (folder, mode))
        actual_edits = 0
        c, paths = initial, start
        for n, t in enumerate(steps, 1):
            require(int(t["t"]) == n and int(t["c"]) == c and vector(t["before"]) == paths
                    and vector(t["arrivals"]) == tuple(p+u for p, u in zip(paths, incoming)),
                    (folder, mode, n, "input"))
            # Reconstruct the entire monotone unit schedule from the endpoint.
            k = max(0, n-2)
            c = initial+max(-k, min(k, h-initial))
            after = tuple(b+max(-k, min(k, a-b)) for b, a in zip(start, goal))
            actual_edits += sum(abs(b-a) for b, a in zip(paths, after))
            require(int(t["next"]) == c and vector(t["after"]) == after
                    and t["signal"] == (str(h) if n == 3 else "NA"), (folder, mode, n, "step"))
            paths = after
        require(actual_edits == edits and paths == goal, (folder, mode, "cost"))

    # Precompute the optimum at *every* possible final allowance, including ties.
    optimal = {}
    for order, s in product("NM", range(21)):
        def rank(h):
            growth, edits, _ = feasible[h]
            return (growth, edits, h) if order == "N" else (edits, growth, h)
        optimal[order, s] = min((h for h in feasible if h-low <= s), key=rank)
    return feasible, owners, optimal


def caps(times, deadline, guard):
    # A missing or unusable observation rules out any extra shift.
    widths = [20]
    for t in times:
        available = max(0, deadline-guard-t) if 520 <= t <= 1020 else 0
        widths.append(min(widths[-1], available))
    return widths


def check_transition(old, direct, key, queries):
    folder = old/key
    feasible, owners, optimal = clocks(folder, direct/("D"+key[-2:])/"reference.tsv")
    label, *values = (folder/"probes.tsv").read_text(encoding="utf-8-sig").split()
    times = list(map(int, values))
    require(label == key and len(times) == 5 and all(0 <= t <= 1600 for t in times), key)
    saved = index(table(folder/"choices.tsv"), "deadline strategy order")
    require(len(saved) == len(REQUESTS), key+" choice coverage")
    decisions = {}
    for d, strategy, order in REQUESTS:
        guard = GUARDS.get(strategy, 0)
        widths = caps(times, d, guard)
        full = 0 if strategy == "A" else widths[FULL[strategy]]
        h = optimal[order, full]
        growth, edits, final = feasible[h]
        owner = owners[h]
        old_row = saved[str(d), strategy, order]
        require((int(old_row["offset"]), int(old_row["slack"]), old_row["mode"],
                 int(old_row["steps"]), int(old_row["edits"]), vector(old_row["final"])) ==
                (h, full, owner, growth, edits, final), (key, d, strategy, order, "U05.12"))

        n = FULL[strategy]
        if strategy in GUARDS:
            # For an unfinished prefix, keep all allowances 0..bound. An
            # unread missing event can force zero. After probe five only
            # the measured allowance remains. Test every earlier prefix too.
            n = next(i for i, bound in enumerate(widths)
                     if i == 5 or len({optimal[order, s] for s in range(bound+1)}) == 1)
            row = queries.pop((key, str(d), order, str(guard)))
            expected = (key, d, order, guard, n, widths[n], h, growth, edits, owner)
            require(tuple(row) == tuple(FIELDS) and tuple(row.values()) == tuple(map(str, expected)),
                    (key, d, strategy, order, row, expected))
        decisions[d, strategy, order] = (owner, growth, edits, n, h-min(feasible))
    return decisions


def cost(rows, strategy):
    growth = sum(r[1] for r in rows)
    probes = sum(r[3] for r in rows)
    calibration = len(rows)*14
    full = FULL[strategy]*len(rows)
    gate = FULL[strategy]*sum(r[3] > 0 for r in rows)
    return dict(cases=len(rows), growth=growth, edits=sum(r[2] for r in rows),
                extra_links=6*sum(r[4] for r in rows), calibration=calibration,
                probes=probes, full_probes=full, gate_probes=gate,
                saved_without_queries=full-gate, saved_by_stopping=gate-probes,
                total=probes+growth+calibration, full_total=full+growth+calibration,
                gate_total=gate+growth+calibration,
                **{f"n{i}": sum(r[3] == i for r in rows) for i in range(6)})


def masks(cycle):
    x, y = np.ogrid[41:500, 81:500]
    dist = np.full((459, 419), 1600)
    regular = np.zeros_like(dist, dtype=bool)
    for a, b in zip(cycle, cycle[1:]+cycle[:1]):
        u, v = abs(x-a), abs(y-b)
        radius = np.maximum(u, v)
        dist = np.minimum(dist, radius)
        regular |= (radius <= 20) & (radius > 0) & (np.minimum(u, v) < 20)
    require(regular.sum() == 6704 and (dist <= 20).sum() == 6724, cycle)
    return regular, dist <= 20, dist >= 60


def check_panel(gain, panel, arrays, plans, maps, results, returns):
    """Check U05.12 homogeneous panels and evaluate actual mixed panels."""
    regular, positive, far = masks(PANELS[panel])
    index_of = {s: i for i, s in enumerate(maps["scenarios"])}

    @lru_cache(maxsize=None)
    def group(modes, variant):
        first = np.minimum.reduce([a[index_of[m+"_"+variant]] for m, a in zip(modes, arrays)])
        ticks = first[positive]
        misses = int(((ticks < 520) | (ticks > 1020)).sum())
        false = int((first[far] < 1600).sum())
        stats = dict(misses=misses, silent=int((ticks == 1600).sum()), far=false,
                     passed=int(not misses and not false))
        return first[regular], ticks, stats

    variants = (*SAMPLES.values(), "back_old", "back_k2")
    for mode, variant in product(MODES, variants):
        stats = group((mode,)*4, variant)[2]
        saved = maps["groups"][gain][panel][mode+"_"+variant]
        require(saved["admitted"] == 4 and all(saved[k] == stats[k] for k in ("misses", "far", "passed")),
                (gain, panel, mode, variant, stats))

    def representatives(d, strategy, order):
        return tuple(p[d, strategy, order][0] for p in plans)

    for d, strategy, order in REQUESTS:
        modes = representatives(d, strategy, order)
        free = representatives(d, "U", order)
        for sample, variant in SAMPLES.items():
            idx = int(sample != "regular")
            base = group(("A00",)*4, variant)[idx]
            unbounded = group(free, variant)[idx]
            pair = group(modes, variant)
            first = pair[idx]
            silent, early = first == 1600, first < 520
            late = (first > d) & ~silent
            timely = ~(late | early | silent)
            base_ok = (base >= 520) & (base <= d)
            prevented = timely & (unbounded > d) & (unbounded < 1600)
            tally = results[gain, d, strategy, order, sample]
            tally.update(size=len(first), silent=int(silent.sum()), early=int(early.sum()),
                         late=int(late.sum()), added=int((late & base_ok).sum()),
                         prevented=int(prevented.sum()), ok_groups=int(timely.all()),
                         far=pair[2]["far"])
        if strategy in GUARDS or strategy == "A":
            for variant in ("back_old", "back_k2"):
                # The return window stays 520..1020 across all deadlines.
                returns[gain, d, strategy, order, variant].update(group(modes, variant)[2])
    group.cache_clear()


def recognition(old, decisions):
    saved = json.loads((old/"maps.json").read_text())
    require(saved["ok"] and saved["ambiguous_unique"] == 0, "U05.12 map audit")
    results, returns = defaultdict(Counter), defaultdict(Counter)
    with np.load(old/"grid.npz", allow_pickle=False) as archive:
        require(set(archive.files) == set(decisions), "U05.12 map keys")
        for gain in GAINS:
            for j, panel in enumerate(PANELS):
                keys = [f"T{gain}{i:02d}" for i in range(4*j+1, 4*j+5)]
                check_panel(gain, panel, [archive[k] for k in keys], [decisions[k] for k in keys],
                            saved, results, returns)
    prices = {}
    for gain in GAINS:
        plans = [p for k, p in decisions.items() if k[1:3] == gain]
        for request in REQUESTS:
            prices[(gain, *request)] = cost([p[request] for p in plans], request[1])

    verified = set()
    for row in table(old/"deadlines.csv", ","):
        key = row["gain"], int(row["deadline"]), row["strategy"], row["order"]
        item = (*key, row["sample"])
        require(item in results and item not in verified and int(row["refused"]) == 0, item)
        for field, value in results[item].items():
            if field != "far":
                require(int(row[field]) == value, (item, field, row[field], value))
        for field in ("growth", "edits", "extra_links", "calibration", "total", "probes"):
            value = prices[key][("full_" if field in ("total", "probes") else "")+field]
            require(int(row[field]) == value, (item, field, row[field], value))
        verified.add(item)
    require(len(verified) == len(results) == 6120, "deadline coverage")
    return prices, results, returns


def aggregate(items):
    result = Counter()
    for row in items:
        result.update(row)
    return result


def summarize(prices, responses, returns, gains, deadlines, strategy, order):
    pairs = list(product(gains, deadlines))
    def totals(s):
        return aggregate(prices[g, d, s, order] for g, d in pairs)
    ref, values = totals("A"), totals(strategy)
    require(sum(values[f"n{i}"] for i in range(6)) == values["cases"] and
            sum(i*values[f"n{i}"] for i in range(6)) == values["probes"], "probe accounting")
    values["partial"] = sum(values[f"n{i}"] for i in range(1, 5))
    for level in ("n0", "partial", "n5"):
        values[level+"_fraction"] = values[level]/values["cases"]
    values["saved_fraction"] = 1-values["probes"]/values["full_probes"]
    # Costs below are differences of complete runs, not measured wall time.
    for field in ("growth", "edits", "total"):
        values["A_"+field] = ref[field]
        values[field+"_minus_A"] = values[field]-ref[field]
    reaction = {}
    for sample in SAMPLES:
        def count(s):
            return aggregate(responses[g, d, s, order, sample] for g, d in pairs)
        row, baseline = count(strategy), count("A")
        row["A_late"], row["A_silent"] = baseline["late"], baseline["silent"]
        reaction[sample] = row
    back = {}
    for variant in ("back_old", "back_k2"):
        def restored(s):
            return aggregate(returns[g, d, s, order, variant] for g, d in pairs)
        row, baseline = restored(strategy), restored("A")
        row["A_misses"] = baseline["misses"]
        row["deadlines_different_from_A"] = sum(
            returns[g, d, strategy, order, variant] != returns[g, d, "A", order, variant]
            for g, d in pairs)
        back[variant] = row
    return dict(cost=values, response=reaction, restored=back)


def main(args):
    queries = index(table(args.queries), "key deadline order guard")
    expected = len(GAINS)*28*len(DEADLINES)*len(GUARDS)*2
    require(len(queries) == expected, "adaptive query count")
    decisions = {}
    for gain, i in product(GAINS, range(1, 29)):
        key = f"T{gain}{i:02d}"
        decisions[key] = check_transition(args.old, args.direct, key, queries)
    require(not queries, "unverified adaptive queries")
    prices, responses, returns = recognition(args.old, decisions)
    report = dict(ok=True, matched=expected, checked_choices=len(decisions)*len(REQUESTS),
                  checked_deadline_rows=len(responses), histogram="n0..n5 count transitions",
                  gate="Omit all probes where the initial decision is fixed, else pay for five.",
                  restored_window=[520, 1020], repeated="Each deadline counts the same inputs again.")
    for name, deadlines in (("range", DEADLINES[:-1]), ("wide", DEADLINES[-1:])):
        report[name] = {}
        for direction, gains in (("12", ("12",)), ("16", ("16",)), ("both", GAINS)):
            rows = report[name][direction] = {}
            for strategy, order in product(GUARDS, "NM"):
                row = summarize(prices, responses, returns, gains, deadlines, strategy, order)
                rows[strategy+order] = row
                if direction == "both":
                    print(name, strategy+order, dict(row["cost"]))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")
    print("verified", expected, "adaptive decisions and", len(responses), "deadline rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queries", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--direct", type=Path, default=Path("../U05-09/work/series09"))
    parser.add_argument("--old", type=Path, default=Path("../U05-12/work/series12"))
    main(parser.parse_args())
