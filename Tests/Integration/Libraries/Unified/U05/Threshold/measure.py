"""Report prespecified native outcomes, separately from first-crossing diagnostics."""
import json
from pathlib import Path
import sys
import numpy as np
from audit import (IDS, N, TOL, calibration, require, stimuli, traces)


POS = [f"refP{i}" for i in range(1, 5)]
NEG = [f"refN{i}" for i in range(1, 5)]
PROBES = POS + NEG


def spike_row(name, wave):
    fronts = np.flatnonzero(np.diff(wave.astype(np.int8), prepend=0) == 1).tolist()
    delta = 37 if name.startswith("shift") else 0
    early = sum(t < 520+delta for t in fronts)
    late = sum(t > 1020+delta for t in fronts)
    inside = len(fronts)-early-late
    return dict(fronts=fronts, response=int(bool(fronts)), timely=int(inside>0),
                strict=int(inside==1 and len(fronts)==1 and not wave[-1]),
                repeat=max(0, len(fronts)-1), early=early, late=late, truncated=int(wave[-1]))


def totals(rows):
    counts = {k: sum(row[k] for row in rows) if rows else None
              for k in ("response", "timely", "strict", "early", "late", "repeat", "truncated")}
    return dict(evaluated=len(rows), **counts)


def summarize(rows, pooled):
    fields = {k: [] for k in ("own", "other", "negative", "shift", "small", "large")}
    for i, responses in rows.items():
        fields["own"].append(responses[f"refP{i}"])
        fields["other"].extend(responses[p] for p in POS if p != f"refP{i}")
        fields["negative"].extend(responses[p] for p in NEG)
        fields["shift"].append(responses[f"shiftP{i}"])
        for line in "AB":
            for sign in "-+":
                fields["small"].append(responses[f"{line}{sign}5"])
                fields["large"].append(responses[f"{line}{sign}32"])
    overall = totals(sum(fields.values(), []))
    by_field = {key: totals(values) for key, values in fields.items()}
    combined = {k: spike_row(k, pooled[k]) for k in PROBES} if rows else {}
    pos = totals([combined[k] for k in POS if rows])
    neg = totals([combined[k] for k in NEG if rows])
    success = (len(rows)==4 and pos["strict"]==4 and neg["response"]==0 and
               by_field["own"]["strict"]==4 and by_field["shift"]["strict"]==4)
    return dict(admitted=len(rows), refused=4-len(rows), success=success, rows=by_field,
                all_trials=overall, combined=combined, combined_positive=pos, combined_negative=neg)


def main(root):
    audit = json.loads((root/"audit.json").read_text())
    require(audit["ok"] and audit["checked_models"]==len(IDS)==28, "audit incomplete")
    saved = root.parent/"prediction01"
    predicted = json.loads((saved/"prediction.json").read_text())
    predicted_sweep = json.loads((saved/"sweep.json").read_text())
    sweep = json.loads((root/"sweep.json").read_text())
    require(set(predicted)==set(IDS), "missing predictions")
    out = dict(groups={}, models={}, max_bounds_error=0., max_partial_error=0.,
               predicted_grid_matches=sweep["groups"]==predicted_sweep["groups"],
               predicted_subset_matches=sweep["native"]==predicted_sweep["native"])
    print("group rule admitted own! shift! other neg small large ORpos! ORneg early late repeat pass")
    for group in "IFDSRAH":
        pooled = [{n: np.zeros(N, dtype=bool) for n in PROBES} for _ in range(2)]
        rows = [{}, {}]
        paired = {}
        for i in range(1, 5):
            ident = f"{group}{i:02d}"
            levels, _, refs, moved = stimuli(i)
            bounds = calibration(root/ident/"threshold.tsv", 6)
            active = sweep["admitted"][ident]
            labels = sorted(refs | moved)
            names = set(levels) | {f"k{k}_{n}" for k in (0, 1) if active[k] for n in labels}
            data = traces(root/ident/"trace.tsv", names)
            partial = [float(data[f"drop{j}"][:, 2].max()) for j in range(1, 7)]
            old = predicted[ident]
            e = float(max(abs(np.array(old["bounds"])-bounds)))
            p = float(max(abs(np.array(old["partial"])-partial)))
            require(e<=TOL and p<=TOL, f"{ident} advance prediction mismatch {e}, {p}")
            out["max_bounds_error"] = max(out["max_bounds_error"], e)
            out["max_partial_error"] = max(out["max_partial_error"], p)
            stored = out["models"][ident] = dict(bounds=bounds, omissions=partial, output={},
                                                 gap=bounds[4]-bounds[3], gap_exceeds_tolerance=bounds[4]-bounds[3]>TOL)
            for k in (0, 1):
                if not active[k]:
                    continue
                native = rows[k][i] = {}
                for n in labels:
                    y = data[f"k{k}_{n}"][:,3].astype(bool)
                    native[n] = spike_row(n, y)
                    if n in pooled[k]:
                        pooled[k][n] |= y
                stored["output"][f"K{k}"] = native
            if all(active):
                paired[i] = {n: [r[i][n]["response"] for r in rows] for n in labels}
        diag = {}
        for field, names in (("negative", NEG), ("small", [x+y+"5" for x in "AB" for y in "+-"]),
                             ("large", [x+y+"32" for x in "AB" for y in "+-"])):
            transitions = [pair[n] for pair in paired.values() for n in names]
            diag[field] = {f"{a}{b}": transitions.count([a,b]) for a in range(2) for b in range(2)}
            require(diag[field]["01"]==0, "new response")
        results = [summarize(rows[k], pooled[k]) for k in (0,1)]
        out["groups"][group] = dict(rules=results, paired=diag)
        for k,r in enumerate(results):
            field, alls = r["rows"], r["all_trials"]
            print(group, k, r["admitted"], field["own"]["strict"], field["shift"]["strict"],
                  *(field[f]["response"] for f in ("other", "negative", "small", "large")),
                  r["combined_positive"]["strict"], r["combined_negative"]["response"],
                  alls["early"], alls["late"], alls["repeat"], r["success"])
    require(sum(r["all_trials"]["evaluated"] for g in out["groups"].values()
                for r in g["rules"]) == audit["first_checked"], "trial count")
    for k in ("max_bounds_error", "max_partial_error", "predicted_grid_matches", "predicted_subset_matches"):
        print(k, out[k])
    with (root/"summary.json").open("x") as f:
        json.dump(out, f, indent=2, allow_nan=False)
        f.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
