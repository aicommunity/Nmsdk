"""Reconstruct U05.09 relay learning, feedback and interval state on user-X99."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from settings import configure

configure()
import audit
import numpy as np
from equations import TOL, predict
from stem import active


N = 1600
ADDR = (12, 73)
CYCLES = ((104, 301, 191, 477), (101, 284, 186, 479), (132, 363, 242, 458),
          (151, 422, 195, 330), (121, 423, 190, 295), (168, 424, 230, 355),
          (111, 269, 199, 471))
NAMES = ("old", "edge", "equal", "new01", "new02", "new03", "new04")
RULES = ("Q", "W")
CODES = tuple(rule+gain for rule in RULES for gain in ("12", "16"))
GAINS = {"12": 1.2, "16": 1.6}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def rows(path, width):
    with path.open(encoding="utf-8-sig", newline="") as src:
        result = [list(map(int, row)) for row in csv.reader(src, delimiter="\t")]
    require(result and all(len(row) == width for row in result), f"{path} expected {width} fields")
    return result


def onsets(level):
    return np.flatnonzero(np.diff(level.astype(np.int8), prepend=0) == 1).tolist()


def target(i):
    panel, pos = divmod(i-1, 4)
    cycle = CYCLES[panel]
    return [20, cycle[pos], 520, 60, cycle[(pos+1) % 4], 520]


def delays(paths):
    return [p.delay for p in paths]


def plus(a, b):
    return [x+y for x, y in zip(a, b, strict=True)]


def difference(a, b):
    return [x-y for x, y in zip(a, b, strict=True)]


def distance(a, b):
    return sum(map(abs, difference(a, b)))


def verify_trial(name, matrix, before, gain, old, current):
    """Reconstruct both physical lines and verify the full potential from rest."""
    drives, after = {}, []
    for j, address in enumerate(ADDR):
        x = matrix[:, j]
        y = matrix[:, j+2]
        raw = bytearray(N)
        expected = before[3*j:3*j+3]
        for t in expected:
            raw[t:t+20] = b"\x01" * 20
        require(np.array_equal(x, np.frombuffer(raw, dtype=np.uint8)) and onsets(x) == expected,
                f"{name} address {address} input")
        drives[address] = active(bytes(raw), gain)
        require(np.array_equal(y, np.frombuffer(drives[address], dtype=np.uint8)),
                f"{name} address {address} segment")
        after.append(onsets(y))
    require(not matrix[:, 5].any() and matrix[:, 4].max() < 1, f"{name} not subthreshold")
    require(all(1 <= d <= 641 for d in current), f"{name} delay range")
    geometry = [p._replace(delay=d) for p, d in zip(old, current, strict=True)]
    v, _ = predict(geometry, drives)
    error = float(np.max(np.abs(matrix[:, 4] - v)))
    require(error <= TOL, f"{name} potential mismatch {error}")
    # Reconstruct the complete transmitted train at each contact. The native
    # learner receives -1 when the input has no unambiguous three-event train.
    assigned = []
    for j, d in enumerate(current):
        delivered = [t+d for t in after[j//3] if t+d < N]
        assigned.append(delivered[j%3]-d if len(delivered) == 3 else -1)
    return assigned, error


def cold(folder, i, gain, paths):
    label = f"refP{i}"
    data = audit.read_traces(folder/"cold.tsv", {label}, header=False)
    return verify_trial(label, data[label], target(i), gain, paths, delays(paths))


def direct(root, i):
    folder = root/f"D{i:02d}"
    paths = audit.check_paths(folder, i)
    before = target(i)
    require([(p.address, p.target_lag) for p in paths] ==
            [(ADDR[j//3], 520-t) for j, t in enumerate(before)], "D path attachment")
    after, error = cold(folder, i, 0., paths)
    ref = plus(before, delays(paths))
    require(before == after and rows(folder/"reference.tsv", 6) == [ref], f"D reference {ref}")
    return paths, ref, dict(panel=NAMES[(i-1)//4], source=before, relays=delays(paths),
                            reference=ref, max_abs_error=error)


def analytical(ref, after):
    # For each path: 1 <= reference + c - output_onset <= 641.
    base = difference(ref, after)
    lower, upper = max(0, 1-min(base)), 641-max(base)
    return lower, [b+lower for b in base], lower <= upper


def initial_bounds(root, code):
    table = rows(root.resolve().parent.parent/"protocol"/"bounds.tsv", 3)
    require(len(table) == 2 and {g for g, _, _ in table} == {12, 16}, "initial bounds coverage")
    require(all(0 < lo <= hi < 4*lo for _, lo, hi in table), "invalid initial bounds")
    return next((lo, hi) for g, lo, hi in table if g == int(code[-2:]))


def check_state(interval, demand, name):
    lo, hi = interval
    require((lo == hi == 0) or (0 < lo <= hi < 4*lo), f"{name} invalid interval {interval}")
    require(lo <= demand <= hi, f"{name} demand {demand} outside {interval}")


def check_iterations(folder, rule, before, gain, old, ref):
    require(rule in RULES, "unexpected update rule")
    steps = rows(folder/"steps.tsv", 22)
    signals = rows(folder/"signals.tsv", 2)
    require(len(signals) == len(steps), "signal coverage")
    interval = None
    if rule == "W":
        interval = initial_bounds(folder.parent, folder.name[:-2])
        memory = rows(folder/"memory.tsv", 5)
        require(len(memory) == len(steps), "memory coverage")
    require(1 <= len(steps) <= 40, "iteration budget")
    labels = [f"iter{n:02d}" for n in range(1, len(steps)+1)]
    traces = audit.read_traces(folder/"iterations.tsv", labels, header=False)
    current, offset = delays(old), 0
    states, errors, after = [], [], None
    for n, (name, row) in enumerate(zip(labels, steps, strict=True), 1):
        observed, error = verify_trial(name, traces[name], before, gain, old, current)
        errors.append(error)
        if -1 not in observed:
            require(after is None or observed == after, f"{name} changing segment onsets")
            after = observed
        contacts = [a+d if a >= 0 else -1 for a, d in zip(observed, current, strict=True)]
        residual = [a-t-offset for a, t in zip(contacts, ref, strict=True)]
        # Use the measured arrivals and the previous interval. The maximum
        # demand is used to audit W's bounds, never to choose W's path edits.
        next_interval = interval
        advancing, cap = False, 0
        if -1 in contacts:
            signal = -1
        else:
            local = [max(0, e-d+1) for d, e in zip(current, residual, strict=True)]
            if rule == "Q":
                signal = max(local).bit_length()
                advancing = signal > 0
                cap = (1 << signal)-1
            else:
                check_state(interval, max(local), name)
                lo, hi = interval
                if lo:
                    # In this phase a zero bit still advances the clock.
                    advancing = True
                    signal = int(any(u >= 2*lo for u in local))
                    low, cap = (2*lo, hi) if signal else (lo, min(hi, 2*lo-1))
                    require(low <= max(local) <= cap < 2*low, f"{name} invalid selected bin")
                    next_interval = low-1, cap-1
                    check_state(next_interval, max(local)-1, name)
                else:
                    # With no remaining shift the bit instead reports work.
                    signal = int(any(residual))
        require(signals[n-1] == [n, signal],
                f"{name} recorded signal {signals[n-1]}, expected {[n, signal]}")
        following, new, status = offset, current[:], 0
        if -1 in contacts:
            status = 2
        elif not any(residual):
            status = 1
        elif n == 40:
            status = 4
        else:
            following += int(advancing)
            for j, e in enumerate(residual):
                if e < int(advancing):
                    new[j] += 1
                elif e > cap:
                    require(current[j] > 1, f"{name} invalid removal")
                    new[j] -= 1
            if max(new) > 641:
                status, following, new = 3, offset, current[:]
        if status:
            next_interval = interval
        if rule == "W":
            fields = [n, *interval, *next_interval]
            require(memory[n-1] == fields, f"{name} memory {memory[n-1]}, expected {fields}")
        done = status == 1
        expected = [n, offset, following, int(done), *current, *contacts, *new]
        require(row == expected, f"{name} recorded {row}, expected {expected}")
        require(bool(status) == (n == len(steps)), f"{name} wrong stopping decision")
        states.append(dict(step=n, offset=offset, next_offset=following, done=done,
                           before=current, contacts=contacts, residual=residual, after=new,
                           signal=signal, signal_recorded=True, max_abs_error=error, status=status))
        if rule == "W":
            states[-1].update(memory_before=interval, memory_after=next_interval)
        current, offset, interval = new, following, next_interval
    return after, current, offset, states, max(errors), status


def costs(history, start, final, goal):
    additions, removals, reverse = [0]*6, [0]*6, [0]*6
    direction, switches = [0]*6, [0]*6
    updates = [s["after"] for s in history]
    prev = start
    for new in updates:
        for j, (a, b, g) in enumerate(zip(prev, new, goal, strict=True)):
            additions[j] += max(b-a, 0)
            removals[j] += max(a-b, 0)
            if a != b:
                switches[j] += int(direction[j]*(b-a) < 0)
                direction[j] = b-a
            # A unit move away from the closed-form solution needs an inverse move later.
            reverse[j] += (abs(b-a) + abs(b-g) - abs(a-g)) // 2
        prev = new
    require(prev == final, "terminal edit state")
    added, removed = sum(additions), sum(removals)
    edits, shortest = added+removed, distance(goal, start)
    require(edits + distance(goal, final) == shortest + 2*sum(reverse), "edit identity")
    return dict(added=added, removed=removed, edits=edits, shortest_edits=shortest,
                reverse_edits=sum(reverse), excess_edits=edits-shortest,
                direction_changes=sum(switches), changes_by_path=switches,
                direct_links=sum(start), final_links=sum(final), distance_to_goal=distance(final, goal),
                added_by_path=additions, removed_by_path=removals, reverse_by_path=reverse)


def verify_schedule(rule, result):
    """Check the closed forms only after independently replaying every decision."""
    shifts, clock = result["shifts"], result["optimal_offset"]
    source, stem = result["source"], result["stem"]
    # U05.05 Fit assumes causal outputs, each before its next input event.
    require(all(0 <= d <= N for d in shifts) and
            all(stem[j] < source[j+1] for j in (0, 1, 3, 4)),
            "outside the U05.05 one-step comparison")
    distance_max = max(abs(d-clock) for d in shifts)
    lower = 1+max(clock, distance_max)
    n = result["demonstrations"]
    result.update(minimum_demonstrations=lower, excess_demonstrations=n-lower)
    result["expected_demonstrations"] = lower
    require(n == lower and result["edits"] == result["shortest_edits"]
            and not result["reverse_edits"] and not result["direction_changes"],
            f"{rule} duration or cost differs from closed form")
    for t, row in enumerate(result["history"]):
        c = min(t, clock)
        require(row["offset"] == c, f"{rule} step {t+1} offset")
        if rule == "W":
            check_state(row["memory_before"], clock-c, f"W step {t+1} before")
            check_state(row["memory_after"], clock-row["next_offset"], f"W step {t+1} after")
        # Schedules may differ in intermediate lengths. For either schedule,
        # all remaining path edits must fit in the remaining optimal time.
        remaining = max(map(abs, difference(result["goal"], row["before"])))
        require(remaining <= lower-1-t, f"{rule} step {t+1} cannot reach the bound")


def check_model(root, code, i, old, ref):
    require(code in CODES and 1 <= i <= 28, "model id")
    folder = root/f"{code}{i:02d}"
    before, gain = target(i), GAINS[code[-2:]]
    after, final, offset, history, error, status = check_iterations(folder, code[0], before, gain, old, ref)
    refusal = folder/"refused.txt"
    n = len(history)
    result = dict(panel=NAMES[(i-1)//4], gain=gain, source=before, stem=after, direct=delays(old),
                  final=final, offset=offset, demonstrations=n, ticks=N*n, history=history,
                  max_abs_error=error, refused=status != 1, status=status, converged=False, minimal=False,
                  signals_checked=sum(r["signal_recorded"] for r in history),
                  memory_checked=sum("memory_before" in r for r in history),
                  shift_steps=sum(r["next_offset"] != r["offset"] for r in history),
                  edit_steps=sum(r["after"] != r["before"] for r in history),
                  joint_steps=sum(r["next_offset"] != r["offset"] and r["after"] != r["before"]
                                  for r in history))
    if after is not None:
        optimal, goal, feasible = analytical(ref, after)
        result.update(shifts=difference(after, before), optimal_offset=optimal, goal=goal, feasible=feasible,
                      **costs(history, delays(old), final, goal))
    if status != 1:
        require(rows(refusal, 1) == [[status]], "refusal sentinel")
        require(not any((folder/f).exists() for f in ("trace.tsv", "threshold.tsv", "cold.tsv")),
                "recognition attempted after refusal")
        return result
    require(not refusal.exists() and after is not None and feasible, "spurious success")
    saved = audit.check_paths(folder, i)
    require([p[:4] for p in old] == [p[:4] for p in saved], "non-relay properties changed")
    require(final == delays(saved), f"saved {delays(saved)} vs last decision {final}")
    restored, cold_error = cold(folder, i, gain, saved)
    arrivals = plus(restored, final)
    converged = restored == after and all(a == b+offset for a, b in zip(arrivals, ref, strict=True))
    result.update(arrivals=arrivals, converged=converged, minimal=goal == final and offset == optimal,
                  max_abs_error=max(error, cold_error))
    verify_schedule(code[0], result)
    return result


def summary(rows):
    totals = {k: sum(m[k] for m in rows if k in m) for k in (
        "converged", "minimal", "demonstrations", "ticks", "added", "removed", "edits",
        "shortest_edits", "reverse_edits", "excess_edits", "direction_changes",
        "direct_links", "final_links", "distance_to_goal", "refused", "shift_steps", "edit_steps",
        "joint_steps", "minimum_demonstrations", "excess_demonstrations", "signals_checked", "memory_checked")}
    totals.update(attempted=len(rows), histogram=dict(sorted(Counter(m["demonstrations"] for m in rows).items())),
                  max_abs_error=max((m["max_abs_error"] for m in rows), default=None))
    return totals


def compare(root, models, errors):
    comparisons = {}
    for gain in GAINS:
        for i in range(1, 29):
            keys = [f"{c}{gain}{i:02d}" for c in RULES]
            if not all(k in models for k in keys):
                continue
            base = models[keys[0]]

            def equal(field):
                return all(models[k].get(field) == base.get(field) for k in keys[1:])

            row = dict(equal_geometry=equal("final"), equal_offset=equal("offset"),
                       equal_stem=equal("stem"), equal_fit=equal("goal") and equal("optimal_offset"),
                       all_aligned=all(models[k]["converged"] for k in keys))
            if row["all_aligned"]:
                for name in ("paths.tsv", "design.txt", "threshold.tsv", "cold.tsv", "trace.tsv"):
                    sample = (root/keys[0]/name).read_bytes()
                    row["equal_"+Path(name).stem] = all((root/k/name).read_bytes() == sample
                                                        for k in keys[1:])
            comparisons[keys[0]] = row
            if not all(row.values()):
                errors[keys[0]+" comparison"] = [k for k, v in row.items() if not v]
    return comparisons


def main(root):
    dest = root/"steps.json"
    require(not dest.exists(), f"destination exists: {dest}")
    references, models, errors = {}, {}, {}
    for i in range(1, 29):
        try:
            old, ref, references[f"D{i:02d}"] = direct(root, i)
        except Exception as exc:
            errors[f"D{i:02d}"] = str(exc)
            continue
        for code in CODES:
            key = f"{code}{i:02d}"
            try:
                row = models[key] = check_model(root, code, i, old, ref)
                if not row["converged"] or not row["minimal"]:
                    errors[key] = "not at the minimum feasible common shift"
            except Exception as exc:
                errors[key] = str(exc)
    try:
        comparisons = compare(root, models, errors)
    except Exception as exc:
        errors["comparison"] = str(exc)
        comparisons = {}
    groups, panels = {}, {}
    for code in CODES:
        records = [row for key, row in models.items() if key[:-2] == code]
        groups[code] = summary(records)
        panels[code] = {p: summary([m for m in records if m["panel"] == p]) for p in NAMES}
        print(code, groups[code])
    totals = summary(list(models.values()))
    reused = [v for k, v in models.items() if k.startswith("Q") and int(k[-2:]) <= 20]
    totals["reused_demonstrations"] = sum(row["demonstrations"] for row in reused)
    totals["fresh_demonstrations"] = totals["demonstrations"] - totals["reused_demonstrations"]
    if totals["signals_checked"] != totals["demonstrations"]:
        errors["signals"] = "missing broadcast records"
    if totals["memory_checked"] != sum(groups[k]["demonstrations"] for k in ("W12", "W16")):
        errors["memory"] = "missing interval records"
    ok = not errors and len(references) == 28 and len(models) == 112 and len(comparisons) == 56
    report = dict(ok=ok, errors=errors, groups=groups, panels=panels, totals=totals,
                  references=references, models=models, comparisons=comparisons,
                  notes=["Demonstrations include the final confirmation. Q on targets 01..20 comes from U05.08.",
                         "Direct growth, threshold calibration, evaluation and cold replay are excluded from this cost.",
                         "One edit changes one relay count by one link. Reverse edits count moves away from the analytic optimum.",
                         "Q and W signals are checked on all steps, W intervals before and after each step.",
                         "Path indices in arrays follow event order on address 12, then address 73."])
    with dest.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print("totals", totals, "comparisons", len(comparisons), "errors", errors)
    require(ok, f"step audit failed, see {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    main(parser.parse_args().directory)
