"""Evaluate the frozen U05.12 choices. No model selection or threshold fitting here."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys
import numpy as np

from replay import DEADLINES, STRATEGIES, ORDERS, MODES, IDS, require, probes
from settings import PANELS, centers

SAMPLES = ("regular", "shift12", "shift73")
FEE = {"A": 0, "U": 0, "C": 1, "P": 5, "G": 5}


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_choices(root, key):
    # The integer choices were locked before running any held-out stimuli.
    path = Path("domain")/key/"choices.tsv"
    require(path.read_bytes() == (root/key/"choices.tsv").read_bytes(), key+" frozen selection")
    with path.open() as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    data = {(int(r["deadline"]),r["strategy"],r["order"]):r for r in rows}
    require(len(data)==len(rows)==len(DEADLINES)*len(STRATEGIES)*len(ORDERS),key+" coverage")
    return data


def panel_points(start, regular):
    # The four squares are disjoint. The rows below also preserve ownership.
    mask = [(a,b) for a in range(-20,21) for b in range(-20,21)
            if not regular or ((a,b)!=(0,0) and (abs(a),abs(b))!=(20,20))]
    offsets = np.array(mask)
    points = np.vstack([offsets+[x-41,y-81] for x,y in centers(start).values()])
    require(np.unique(points,axis=0).shape==points.shape and
            len(points)==(6704 if regular else 6724), "disjoint squares")
    return tuple(points.T)


def evaluate(gain, panel, start, sample, archive, models, scenarios, decisions, observed, totals, audit):
    keys = [f"T{gain}{i:02d}" for i in range(start,start+4)]
    index = panel_points(start, sample=="regular")
    variant = "new_k2" if sample=="regular" else sample
    # Slices are taken from the recomputed maps, never by shifting the control.
    tables = {}
    admitted = {}
    for key in keys:
        full = archive[key]
        for mode in MODES:
            name = mode+"_"+variant
            tables[key,mode] = full[scenarios.index(name)][index]
            admitted[key,mode] = bool(models[key]["scenarios"][name]["admitted"])

    def select(modes):
        return np.minimum.reduce([tables[k,m] for k,m in zip(keys,modes,strict=True)])

    control = select(["A00"]*4)
    if sample=="regular":
        # Calibrate the interpretation of slack using A00 after all decisions.
        # Full one-tick safety on the owner's square requires every first event
        # of the unshifted receiving neuron to lie in [520, D-1].
        for j,key in enumerate(keys):
            own = tables[key,"A00"].reshape(4,-1)[j]
            t = observed[key]
            require(admitted[key,"A00"], "earliest refusal")
            possible = bool(((own>=520)&(own<1600)).all())
            row = dict(key=key,center=t[0],probes=t,latest=int(own.max()),covered=possible)
            for strategy in "CPG":
                selected = t[:1] if strategy=="C" else t
                valid = all(520<=tick<=1020 for tick in selected)
                grant = [d for d in DEADLINES[:-1] if int(decisions[key][d,strategy,"N"]["slack"])>0]
                safe = [d for d in DEADLINES[:-1] if possible and int(own.max())<d]
                row[strategy]=dict(valid=valid, granted=len(grant), safe=len(safe),
                                   excessive=len(set(grant)-set(safe)), withheld=len(set(safe)-set(grant)))
            audit.append(row)

    for d in DEADLINES:
        base_ok = (control>=520)&(control<=d)
        for order in ORDERS:
            free = select([decisions[k][d,"U",order]["mode"] for k in keys])
            free_late = (free>d)&(free<1600)
            for strategy in STRATEGIES:
                rows = [decisions[k][d,strategy,order] for k in keys]
                modes = [r["mode"] for r in rows]
                refused = sum(not admitted[k,m] for k,m in zip(keys,modes,strict=True))
                first = select(modes)
                ok = (first>=520)&(first<=d)
                silent = first==1600
                early = first<520
                late = (first>d)&~silent
                passed = not refused and bool(ok.all())
                added = int((late&base_ok).sum())
                prevented = int((free_late&ok).sum())
                excess = [int(r["offset"])-int(decisions[k][d,"A",order]["offset"])
                          for r,k in zip(rows,keys,strict=True)]
                cost = sum(int(r["steps"]) for r in rows)
                fees = len(rows)*FEE[strategy]
                values = dict(size=len(first), silent=int(silent.sum()), early=int(early.sum()),
                              late=int(late.sum()), added=added, prevented=prevented,
                              ok_groups=int(passed), probes=fees, growth=cost,
                              edits=sum(int(r["edits"]) for r in rows), extra_links=6*sum(excess),
                              calibration=14*len(rows), total=cost+fees+14*len(rows),
                              refused=refused, delayed_models=sum(v>0 for v in excess),
                              shifts_granted=sum(int(r["slack"])>0 for r in rows),
                              baseline_late=int(((control>d)&(control<1600)).sum()),
                              baseline_fail_groups=int(not base_ok.all()),
                              added_fail_groups=int(base_ok.all() and not passed),
                              late_groups=int(late.any()), new_late_groups=int(added>0))
                require(values["silent"]+values["early"]+values["late"]+int(ok.sum())==len(first),
                        panel+" partition")
                totals.setdefault((gain,sample,d,strategy,order),Counter()).update(values)


def summarize(rows):
    # Totals across deadlines count a point more than once. Also provide
    # the number of distinct deadlines and their worst added count.
    totals = {}
    for r in rows:
        if r["deadline"]==1020:
            continue
        key = "_".join((r["gain"],r["sample"],r["strategy"],r["order"]))
        out = totals.setdefault(key, Counter())
        out.update({k:v for k,v in r.items() if isinstance(v,int) and k!="deadline"})
        out["deadlines"] += 1
        out["deadlines_with_added"] += int(bool(r["added"]))
        out["deadlines_all_ok"] += int(r["ok_groups"]==7)
        out["worst_added"] = max(out["worst_added"],r["added"])
    for k,out in totals.items():
        require(out["deadlines"]==101, k+" deadline coverage")
        a,u = (totals[k[:-3]+s+k[-2:]] for s in ("A","U"))
        for field in ("edits","growth"):
            gap = a[field]-u[field]
            out[field+"_change_from_A"] = out[field]-a[field]
            out[field+"_saving_retained"] = ((a[field]-out[field])/gap if gap>0 else None)
        out["total_change_from_A"] = out["total"]-a["total"]
    return totals


def main(root):
    grid = json.loads((root/"grid.json").read_text())
    replay = json.loads((root/"replay.json").read_text())
    require(grid["ok"] and replay["ok"] and replay["matched_integer"]==168,"checks")
    observed = probes(Path("protocol/probes.tsv"), IDS)
    decisions = {key:read_choices(root,key) for key in IDS}
    totals, audit = {}, []
    with np.load(root/"grid.npz",allow_pickle=False) as archive:
        for gain in ("12","16"):
            for name,(start,_) in PANELS.items():
                for sample in SAMPLES:
                    evaluate(gain,name,start,sample,archive,grid["models"],grid["scenarios"],
                             decisions,observed,totals,audit)
    rows = [dict(gain=g,sample=s,deadline=d,strategy=k,order=o,**v)
            for (g,s,d,k,o),v in sorted(totals.items())]
    require(len(rows)==6120 and len(audit)==56,"deadlines")
    summary = summarize(rows)
    grants = {}
    for strategy in "CPG":
        values = [r[strategy] for r in audit]
        grants[strategy] = {field:sum(v[field] for v in values) for field in values[0]}
        grants[strategy]["models_over"] = sum(v["excessive"]>0 for v in values)
        grants[strategy]["models_under"] = sum(v["withheld"]>0 for v in values)
    data = dict(ok=True, rows=len(rows), coverage=sum(r["covered"] for r in audit),
                deadlines=list(DEADLINES), totals=summary, grants=grants, probes=audit)
    write_csv(root/"deadlines.csv",rows)
    with (root/"deadlines.json").open("x") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")
    print("deadlines",len(rows),"owner coverage",data["coverage"],"grants",grants)
    for k,v in summary.items():
        if "regular" in k:
            print(k,*(v[n] for n in ("added","prevented","deadlines_with_added","worst_added",
                                    "growth","edits","total","extra_links")))


if __name__=="__main__":
    main(Path(sys.argv[1]))
