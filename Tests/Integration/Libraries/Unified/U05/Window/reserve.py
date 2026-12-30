"""Post hoc explanation for the equality of the one- and twenty-tick results.

Read the raw per-line delays, not the choices stored by the learner.
Test the marginal cost of the first and second extra tick on all centers.
"""
from pathlib import Path
import json
import numpy as np


def hist(a):
    values, freq = np.unique(a, return_counts=True)
    return {str(k): int(n) for k, n in zip(values, freq, strict=True)}


def require(ok, what):
    if not ok:
        raise ValueError(what)


def check(inputs, results, old, new):
    # Because the old paths were aligned, the new arrivals relative
    # to the minimal new clock can be recovered without their lengths.
    old_h = inputs["offset"+old].astype(int)
    h = inputs["offset"+new].astype(int)
    delay = inputs["shifts"+new].astype(int) - inputs["shifts"+old].astype(int)
    residual = delay + (old_h-h)[:, None]
    early = np.column_stack((residual, old_h-h))
    spread = early.min(axis=1) + early.max(axis=1)
    votes = (residual > 0).sum(axis=1)
    second = (residual > 1).sum(axis=1)
    e = votes > 3
    t = spread >= 2
    require(np.max(second) <= 3 and np.max(spread) <= 3, "second tick could improve")
    inc = np.abs(residual-1).sum(axis=1)-np.abs(residual).sum(axis=1)
    gain = np.abs(early).max(axis=1)-np.abs(early-1).max(axis=1)
    require(np.array_equal(inc, 6-2*votes) and np.array_equal(gain==1, t), "marginal costs")
    for width in ("01","20"):
        for code, selected in (("E", e), ("T", t)):
            prefix = code+width+new
            require(np.array_equal(results[prefix+"offset"], h+selected), "clock")
            require(np.array_equal(results[prefix+"edits"]-results["A00"+new+"edits"],
                                   np.where(selected, inc, 0)), "edits")
            require(np.array_equal(results[prefix+"steps"]-results["A00"+new+"steps"],
                                   np.where(selected, -gain, 0)), "steps")
    return dict(cases=len(h), positive=hist(votes), above_one=hist(second),
                extreme_sum=hist(spread), first_better_edits=int(e.sum()),
                first_faster=int(t.sum()), both=int((e&t).sum()),
                edits_delta_E=hist(inc[e]), edits_delta_T=hist(inc[t]),
                time_delta_E=hist(-gain[e]), time_delta_T=hist(-gain[t]))


folder = Path("domain")
with np.load("../U05-07/domain/domain.npz") as inputs, np.load(folder/"centers.npz") as results:
    for coord in ("x","y"):
        require(np.array_equal(inputs[coord], results[coord]), "coordinates")
    for row in json.loads((folder/"centers.json").read_text())["directions"].values():
        require(row["feasible_candidates_20"] == {"21":len(inputs["x"])}, "wide interval")
    data = {new:check(inputs,results,old,new) for old,new in (("12","16"),("16","12"))}
with (folder/"reserve.json").open("x") as out:
    json.dump(dict(ok=True, post_hoc=True, directions=data),out,indent=2)
    out.write("\n")
print(data)
