"""U05.17 independent verification of the common starting structures and transitions."""
import json
from pathlib import Path
import numpy as np
from check17 import CENTERS, CYCLES, events, bounds, CORNERS, NEGATIVE, space
from prior_terminal import audit, projection, check_record, require
from equations import read_paths
import growth

ROOT = Path("work/series17")


def records(path, paths, gain, source):
    rows = audit.read_traces(path, source, header=False)
    worst = 0.
    for name, x in source.items():
        sent, v = projection(paths, gain, x)
        fronts, _, _, err = check_record(name, rows[name], x, sent, v, 1.)
        require(not fronts, str(path))
        worst = max(worst, err)
    return {k: v[:,4] for k, v in rows.items()}, worst


def links(paths):
    return [p.delay for p in paths]


def history(folder, start, target, gain, center, ref, initial, clock, lo=0, hi=0):
    steps = np.loadtxt(folder/"steps.tsv", dtype=int, ndmin=2)
    require(steps.shape[1] == 22 and 1 <= len(steps) <= 40, str(folder))
    labels = [f"iter{n+1:02d}" for n in range(len(steps))]
    data = audit.read_traces(folder/"iterations.tsv", labels, header=False)
    paths = start
    worst = 0.
    edits = 0
    incoming = None
    for n, label in enumerate(labels):
        trial = data[label]
        levels, voltage = projection(paths, gain, center)
        _, _, _, err = check_record(label, trial, center, levels, voltage, 1.)
        worst = max(worst, err)
        rising = [np.flatnonzero(np.diff(col, prepend=0) > 0) for col in levels.T.astype(int)]
        require(all(len(r)==3 for r in rising), label+" assigned events")
        current = np.concatenate(rising)
        if incoming is not None:
            require(np.array_equal(incoming, current), label+" unstable stem")
        incoming = current
        before = np.array(links(paths))
        arrivals = incoming+before
        if n == 0:
            goal = int(max(0, max(incoming-ref+1)))
        old = clock
        done = False
        if initial:
            # Bits for the interval vote come only from the current input and paths.
            errors = arrivals-ref-old
            advance = lo>0
            signal = bool(np.any(errors-before+1 >= 2*lo)) if advance else bool(errors.any())
            if advance:
                if signal:
                    lo *= 2
                else:
                    hi = min(hi, 2*lo-1)
            done = not advance and not signal
            after = before + (errors<int(advance)).astype(int) - (errors>hi).astype(int)
            if advance:
                clock += 1
                lo, hi = lo-1, hi-1
        else:
            # Reconstruct the minimum feasible h directly, then the unit schedule.
            delta = ref+goal-arrivals
            done = n>=2 and old==goal and not delta.any()
            after = before + (np.sign(delta) if n>=2 else 0)
            if n>=2:
                clock += int(np.sign(goal-old))
        actual = np.r_[n+1, old, clock, int(done), before, arrivals, after]
        require(np.array_equal(actual, steps[n]) and done == (n==len(steps)-1),
                (folder, label, actual, steps[n]))
        edits += int(np.abs(after-before).sum())
        paths = [p._replace(delay=int(v)) for p,v in zip(paths, after)]
    require(paths == target and clock == goal, str(folder)+" endpoint")
    return dict(records=len(steps), edits=edits, max_error=worst, clock=clock)


def main():
    # The original growth checker indexes a cycle by the ordinal of its panel.
    growth.CYCLES = tuple(CYCLES.get(4*k+1) for k in range(19))
    space(ROOT)
    limits = {int(k): (int(lo),int(hi)) for k,lo,hi in
              np.loadtxt("protocol/bounds.tsv",dtype=int)}
    require(limits == {12: (7, 20), 16: (7, 23)}, "fixed alignment bounds")
    models = {}
    worst = 0.
    with np.load("../U05-07/domain/domain.npz", allow_pickle=False) as domain:
        for i, point in CENTERS.items():
            space(ROOT)
            stamp = f"{i:02d}"
            base = ROOT
            src = base/("D"+stamp)
            p = read_paths(src/"paths.tsv")
            ref = np.loadtxt(src/"reference.tsv", dtype=int).reshape(-1)
            source = events(i, True)
            center = source["center"]
            raw = np.concatenate([np.flatnonzero(np.diff(col.astype(int), prepend=0)>0)
                                  for col in center])
            ix, = np.flatnonzero((domain["x"]==point[0]) & (domain["y"]==point[1]))
            require(np.array_equal(raw+links(p), ref) and
                    np.array_equal(domain["initial"][ix], links(p)), stamp+" direct")
            verified = growth.check(src)
            _, err = records(src/"center.tsv", p, 0., {"center": center})
            worst = max(worst, err, verified["max_error"])
            models["D"+stamp] = dict(records=verified["probes"]+1, max_error=err,
                                      growth_error=verified["max_error"])
            for code in ("12","16"):
                old = str(28-int(code))
                key = "T"+code+stamp
                name = "W"+code+stamp
                current = base/name
                prior = base/("W"+old+stamp)
                w = read_paths(current/"paths.tsv")
                design = (current/"design.txt").read_text(encoding="utf-8-sig").split()
                require(design[:6] == ["U05W1", "W", "2", "12", "73", "6"] and
                        list(map(int, design[6:])) == [v for path in w for v in path],
                        name+" persisted geometry")
                shift = int(domain["offset"+code][ix])
                shifted = domain["shifts"+code][ix]
                require(w == [b._replace(delay=int(b.delay+shift-t))
                              for b,t in zip(p,shifted,strict=True)], name+" U05.07")
                row = history(current, p, w, int(code)/10, center, ref, True, 0, *limits[int(code)])
                anchor = ["center", *NEGATIVE, *("00"+c for c in CORNERS)]
                peaks, err = records(current/"anchor.tsv", w, int(code)/10,
                                     {k:source[k] for k in anchor})
                lower, upper, threshold, admitted = bounds(peaks, ("00",))
                require(admitted and audit.calibration(current/"threshold.tsv") ==
                        (threshold, lower, upper, threshold), name+" K2")
                worst = max(worst, row["max_error"], err)
                models[name] = dict(row, anchor_error=err, anchor_records=14,
                                    lower=lower, upper=upper, threshold=threshold)
                row = history(ROOT/key, read_paths(prior/"paths.tsv"), w, int(code)/10,
                              center, ref, False, int(domain["offset"+old][ix]))
                require(w==read_paths(ROOT/key/"R00/paths.tsv") and
                        audit.calibration(prior/"threshold.tsv")[3] == float((ROOT/key/"old.tsv").read_text()),
                        key+" target/old threshold")
                models[key] = row
                worst = max(worst, row["max_error"])
    counts = {k: sum(v["records"]+v.get("anchor_records",0)
                     for n,v in models.items() if n[0]==k) for k in "DWT"}
    require(len(models)==100, "20 direct, 40 W, 40 transitions")
    space(ROOT)
    report = dict(ok=True, checked=len(models), counts=counts, max_error=worst,
                  adaptation_edits=sum(v["edits"] for n,v in models.items() if n[0]=="T"))
    print(report)
    with (ROOT/"baseline.json").open("x", encoding="utf-8") as f:
        json.dump(dict(report, models=models), f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main()
