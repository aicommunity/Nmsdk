"""Independent group counts and paired checks on the saved first-response arrays."""
from collections import Counter
import json
from itertools import product
from pathlib import Path
import numpy as np

from check_queries import PANELS, require


ROOT = Path("work/series13")
SCENARIOS = list(product("KRJ", ("00", "10", "01", "20", "02", "11", "back")))
SIGNS = list(product((-20, 20), repeat=2))


def compare(groups, x, y, checks):
    """Build the union of squares directly; distance below 60 excludes far inputs."""
    positive = np.zeros((459, 419), dtype=bool)
    far = np.ones_like(positive)
    for u, v in zip(x, y, strict=True):
        positive[u-20:u+21, v-20:v+21] = True
        far[max(0, u-59):u+60, max(0, v-59):v+60] = False
    require(positive.sum() == 4*41**2 and not (far & positive).any(), "positive mask")
    middle = ~(positive | far)
    results = {}
    for j, (arm, pattern) in enumerate(SCENARIOS):
        row = groups[j]
        tp = row[positive]
        ok = (tp >= 520) & (tp <= 1020)
        ref = groups[SCENARIOS.index(("R", pattern))][positive]
        rok = (ref >= 520) & (ref <= 1020)
        pair = Counter(positive=len(tp), misses=int((~ok).sum()),
                       silent=int((tp == 1600).sum()), early=int((tp < 520).sum()),
                       late=int(((tp > 1020) & (tp < 1600)).sum()),
                       far=int((row[far] < 1600).sum()), middle=int((row[middle] < 1600).sum()),
                       middle_size=int(middle.sum()), far_size=int(far.sum()))
        target = checks[arm][pattern]
        require(all(target[k] == v for k, v in pair.items()), (arm, pattern, pair))
        pair.update(corrected=int((~rok & ok).sum()), introduced=int((rok & ~ok).sum()),
                    delayed=int((ok & rok & (tp > ref)).sum()), earlier=int((ok & rok & (tp < ref)).sum()),
                    unchanged=int((ok & rok & (tp == ref)).sum()))
        require(target["vs_R"]["miss_introduced"] == pair["introduced"] and
                pair["delayed"]+pair["earlier"]+pair["unchanged"]+pair["corrected"] ==
                len(tp)-pair["misses"], "paired outcome")
        results[arm+pattern] = pair
    return results


def main():
    report = json.loads((ROOT/"maps13.json").read_text())
    control = json.loads((ROOT/"test.json").read_text())
    fit = json.loads((ROOT/"train.json").read_text())
    require(all(r["ok"] for r in (report, control, fit)), "prior checks")
    require(report["scenarios"] == list(map(list, SCENARIOS)), "axis order")
    count, overlaps, worst = 0, 0, 0.
    totals = {}
    with np.load(ROOT/"grid13.npz", allow_pickle=False) as arrays:
        for code in ("12", "16"):
            total = totals[code] = {a+p: Counter() for a,p in SCENARIOS}
            for panel_index, (name, cycle) in enumerate(PANELS.items()):
                x = [v-41 for v in cycle]
                y = [v-81 for v in cycle[1:]+cycle[:1]]
                first = np.full((len(SCENARIOS), 459, 419), 1600, dtype=np.int16)
                for local in range(4):
                    key = f"T{code}{4*panel_index+local+1:02d}"
                    data = arrays[key]
                    np.minimum(first, data, out=first)
                    for j, (a, p) in enumerate(SCENARIOS):
                        design = fit["models"][key]
                        native = control["models"][key]
                        t = design["old_threshold"] if p == "back" else design["arms"][a]["threshold"]
                        details = report["models"][key][a][p]
                        require(t == details["threshold"] and
                                details["step"] == design["arms"][a]["step"], key+" threshold")
                        for sign, (dx, dy) in enumerate(SIGNS):
                            pt = x[local]+dx, y[local]+dy
                            require(data[j][pt] == native["first"][a][p][sign], key+" corner")
                            item = details["corners"][("mm", "mp", "pm", "pp")[sign]]
                            worst = max(worst, abs(item["peak"]-native["peaks"][a][p][sign]))
                            overlaps += 1
                rows = compare(first, x, y, report["groups"][code][name])
                for k, pair in rows.items():
                    total[k].update(pair)
                    count += 1
            for a, p in SCENARIOS:
                row = total[a+p]
                stats = report["totals"][code][a][p]
                for field in ("positive", "early", "late", "silent", "misses", "far", "middle"):
                    require(row[field] == stats[field], (code, a, p, field))
    require(count == 294 and overlaps == 4704 and worst <= 1e-10, "comparison coverage")
    result = dict(ok=True, groups=count, corners=overlaps, max_peak_error=worst)
    print(result)
    with (ROOT/"compare.json").open("x") as out:
        json.dump(dict(result, totals=totals), out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
