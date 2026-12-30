"""Reconstruct the guarded and unguarded U05.09 integer experiments on user-X99."""
import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path("work/series09")
DOMAIN = Path("domain")
MODES = ("W", "G")
LIMIT = 40
FIXED = {"stable": (8, 7), "low": (6, 7), "high": (11, 9),
         "budget37": (37, 7), "budget38": (38, 7), "budget39": (39, 7)}
VARIABLE = {"rise", "fall", "pulse", "confirmW", "confirmG", "alternate", "missing", "switch"}
COUNTS = ("t", "edits", "rollback_edits", "rollback_steps", "checks", "queries", "w", "q")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(path, columns):
    with path.open(encoding="utf-8-sig", newline="") as src:
        rows = csv.reader(src, delimiter="\t")
        require(next(rows) == columns.split(), f"{path}: header")
        for line, row in enumerate(rows, 2):
            require(len(row) == len(columns.split()), f"{path}:{line}: column count")
            yield row


def vector(value):
    return tuple(map(int, value.split(",")))


def inputs():
    """Derive the 56 constant six-path vectors independently of synthetic.tsv."""
    bounds = {}
    for line in Path("protocol/bounds.tsv").read_text().splitlines():
        gain, lo, hi = map(int, line.split())
        bounds[gain] = lo, hi
    require(bounds == {12: (7, 20), 16: (7, 23)}, "calibration")
    cases = {k: (7, 10, (1, 2)) for k in set(FIXED) | VARIABLE}
    controls = {}
    for i in range(1, 29):
        source = ROOT / f"D{i:02d}"
        initial = tuple(int(line.split()[4]) for line in (source/"paths.tsv").read_text().splitlines())
        ref = tuple(map(int, (source/"reference.tsv").read_text().split()))
        require(len(initial) == len(ref) == 6, f"{source}: paths")
        for gain, window in bounds.items():
            suffix = f"{gain}{i:02d}"
            name = "W" + suffix
            with (ROOT / ("Q"+suffix) / "steps.tsv").open() as src:
                row = tuple(map(int, src.readline().split()))
            require(len(row) == 22 and row[:2] == (1, 0) and row[4:10] == initial, name)
            delays = tuple(x-y for x, y in zip(row[10:16], ref, strict=True))
            require(min(delays) >= 0, name)
            cases[name] = (*window, initial)
            controls[name] = delays
    received = {}
    for name, lo, hi, initial in table(DOMAIN/"inputs.tsv", "case lo hi initial"):
        require(name not in received, f"{name}: duplicate input")
        received[name] = int(lo), int(hi), vector(initial)
    require(len(received) == 70 and received == cases, "input coverage, bounds or initial lengths")
    return received, controls


def schedule(name, t, controls):
    if name in controls:
        return controls[name]
    if name in FIXED:
        return FIXED[name]
    if name == "switch":
        return FIXED["high" if t == 1 else "low"]
    if name == "rise" and t >= 6:
        return FIXED["high"]
    if name == "fall" and t >= 9:
        return FIXED["low"]
    if (name == "pulse" and t == 6) or (name == "alternate" and t % 2 == 0):
        return 9, 7
    if (name == "confirmW" and t >= 9) or (name == "confirmG" and t >= 11):
        return 8, 8
    if name == "missing" and t == 6:
        return -1, 7
    return FIXED["stable"]


def reconstruct(name, mode, setting, controls):
    lo, hi, initial = setting
    phase = "probeL" if mode == "G" else "W"
    previous, forced, below = None, False, False
    lower, upper = lo, hi
    shift, links = 0, initial
    for t in range(1, LIMIT+1):
        delta = schedule(name, t, controls)
        current, status = phase, "running"
        check = signal = -1
        if -1 in delta:
            yield t, delta, current, check, signal, shift, links, "missing"
            return
        if mode == "G" and previous is not None:
            check = int(previous != delta)
        previous = delta
        # With constant additive delays the current relay lengths cancel
        # from the remaining demand. Use it as an independent signal oracle.
        need = max(0, max(1+d-b for d, b in zip(delta, initial)) - shift)
        error = tuple(d+b-b0-shift for d, b, b0 in zip(delta, links, initial))
        if phase == "rollback":
            if t < LIMIT:
                links = tuple(b+(b<b0)-(b>b0) for b, b0 in zip(links, initial))
                shift = max(shift-1, 0)
                if not shift and links == initial:
                    phase = "probeL"
        elif check == 1:
            forced = True
            phase = "rollback" if shift or links != initial else "probeL"
        elif phase == "probeL":
            signal = int(need >= lo)
            below = not signal
            phase = "probeU"
        elif phase == "probeU":
            signal = int(need > hi)
            phase = "Q" if forced or below or signal else "W"
            lower, upper = lo, hi
        else:
            if phase == "Q":
                signal = need.bit_length()
                advance, cap = int(bool(signal)), (1 << signal)-1
            elif lower:
                signal = int(need >= 2*lower)
                lower, upper = (2*lower, upper) if signal else (lower, min(upper, 2*lower-1))
                advance, cap = 1, upper
            else:
                signal = int(any(error))
                advance, cap = 0, 0
            if not advance and not any(error):
                status = "aligned"
            elif t < LIMIT:
                proposed = tuple(b+(e<advance)-(e>cap) for b, e in zip(links, error))
                if (phase == "W" and lower > upper) or min(proposed) < 1:
                    status = "range"
                elif max(proposed) > 641:
                    status = "limit"
                else:
                    links = proposed
                    shift += advance
                    if phase == "W":
                        lower, upper = lower-advance, upper-advance
        if t == LIMIT and status == "running":
            status = "budget"
        yield t, delta, current, check, signal, shift, links, status
        if status != "running":
            return


def verify(name, mode, setting, controls, recorded):
    initial = prior = setting[2]
    result = dict.fromkeys(COUNTS, 0)
    expected = reconstruct(name, mode, setting, controls)
    for row, actual in zip(expected, recorded, strict=True):
        t, delta, phase, check, signal, shift, links, status = row
        require(row == actual, f"{name}/{mode}/{t}: expected {row}, found {actual}")
        edits = sum(abs(b-old) for b, old in zip(links, prior, strict=True))
        result["edits"] += edits
        result["checks"] += int(check != -1)
        if phase == "rollback":
            result["rollback_edits"] += edits
            result["rollback_steps"] += int(t < LIMIT and status != "missing")
        if signal != -1:
            result[{"probeL": "queries", "probeU": "queries", "W": "w", "Q": "q"}[phase]] += 1
        prior = links
    h = max(0, max(1+d-b for d, b in zip(delta, initial)))
    target = tuple(b+h-d for b, d in zip(initial, delta))
    optimal = status == "aligned" and shift == h and links == target
    result.update(t=t, shift=shift, links=links, status=status, optimal=optimal)
    if name in controls:
        speed = 1+max(h, max(delta)-h)
        cost = sum(abs(d-h) for d in delta)
        require(optimal and result["edits"] == cost and t == speed+2*(mode == "G"),
                f"{name}/{mode}: constant-delay bound")
    return result


def main():
    settings, controls = inputs()
    traces = {(name, mode): [] for name in settings for mode in MODES}
    columns = "case mode t delta phase check signal shift links status"
    for name, mode, t, delta, phase, check, signal, shift, links, status in table(
            DOMAIN/"synthetic.tsv", columns):
        traces[name, mode].append((int(t), vector(delta), phase, int(check), int(signal),
                                   int(shift), vector(links), status))
    cases = {name: {m: verify(name, m, s, controls, traces[name, m]) for m in MODES}
             for name, s in settings.items()}
    totals = {}
    for mode in MODES:
        rows = [cases[k][mode] for k in controls]
        totals[mode] = {k: sum(row[k] for row in rows) for k in COUNTS}
        totals[mode].update(series=len(rows), optimal=sum(r["optimal"] for r in rows),
                            statuses=dict(Counter(r["status"] for r in rows)))
    summary = dict(ok=True, series=len(traces), steps=sum(map(len, traces.values())), controls=totals)
    with (DOMAIN/"stress.json").open("x", encoding="utf-8") as out:
        json.dump(dict(summary, cases=cases), out, indent=2, allow_nan=False)
        out.write("\n")
    print(summary)


if __name__ == "__main__":
    main()
