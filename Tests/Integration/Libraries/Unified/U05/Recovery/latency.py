"""Post hoc timing audit of the nonminimal C endpoints, relative to P."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np

N = 1600
TOL = 1e-10


def require(ok, label):
    if not ok:
        raise ValueError(label)


def trace(folder, kind):
    records = {}
    with (folder/(kind+".tsv")).open() as stream:
        for line in stream:
            label, tick, *values = line.rstrip().split("\t")
            require(len(values)==6, label)
            series = records.setdefault(label, [])
            require(int(tick)==len(series), label)
            series.append(tuple(map(float,values)))
    require(all(len(s)==N for s in records.values()), str(folder))
    return {k:np.array(v) for k,v in records.items()}


def shifted_traces(folder):
    a,b = folder/"P", folder/"C"
    earlier,later = [np.loadtxt(f/"paths.tsv",dtype=int) for f in (a,b)]
    require(np.array_equal(earlier[:,:4],later[:,:4]), "common attachments")
    differences = later[:,4]-earlier[:,4]
    delta = int(differences[0])
    require((differences==delta).all() and 0<delta<N, "uniform delay")
    same = (a/"threshold.tsv").read_bytes()==(b/"threshold.tsv").read_bytes()
    peak = 0.
    totals = Counter()
    unexpected = []
    for kind in ("trace","back"):
        p,c = (trace(f,kind) for f in (a,b))
        require(set(p)==set(c), "common records")
        for label,x in p.items():
            y = c[label]
            require(np.array_equal(x[:,:4],y[:,:4]), "drive")
            error = float(np.max(np.abs(x[:-delta,4]-y[delta:,4])))
            peak = max(peak,error)
            equal = np.array_equal(x[:-delta,5],y[delta:,5])
            if not equal or error>TOL:
                unexpected.append([kind,label,error,equal])
            totals["records"] += 1
            totals["observed_ticks"] += N-delta
            totals["pairs_with_spikes"] += int(x[:,5].any())
            totals["early_spikes"] += int(y[:delta,5].sum())
            totals["clipped_spikes"] += int(x[-delta:,5].sum())
    return dict(delta=delta, same_thresholds=same, max_error=peak, discrepancies=unexpected, **totals)


def direction(a,b,delta):
    both = (a<N)&(b<N)
    return dict(responses=int(both.sum()), shifted=int(((b-a==delta)&both).sum()),
                lost=int(((a<N)&(b==N)).sum()), gained=int(((a==N)&(b<N)).sum()),
                unequal=int((a!=b).sum()))


def main(root, partial):
    keys = sorted(p.name for p in root.glob("T*") if (p/"C").is_dir())
    rows = {k:shifted_traces(root/k) for k in keys}
    summary = dict(pairs=len(rows), max_error=max(m["max_error"] for m in rows.values()),
                   same_thresholds=sum(m["same_thresholds"] for m in rows.values()),
                   discrepancies=sum(len(m["discrepancies"]) for m in rows.values()))
    for field in ("records","observed_ticks","pairs_with_spikes","early_spikes","clipped_spikes"):
        summary[field] = sum(m.get(field,0) for m in rows.values())
    print(summary)
    if partial:
        return
    grid = json.loads((root/"grid.json").read_text())
    require(grid["ok"] and len(keys)==grid["separate"], "C coverage")
    names = grid["scenarios"]
    count = {}
    with np.load(root/"grid.npz") as archive:
        for k,r in rows.items():
            cells = archive[k].astype(int)
            r["maps"] = {}
            for name in ("new_old","new_k2","back_old","back_k2"):
                i,j = names.index("P_"+name),names.index("C_"+name)
                require(all(grid["models"][k]["scenarios"][names[m]]["admitted"] for m in (i,j)),
                        "K2 coverage for timing")
                v = direction(cells[i],cells[j],r["delta"])
                r["maps"][name] = v
                count.setdefault(name,Counter()).update(v)
    print(count)
    with (root/"latency.json").open("x") as out:
        json.dump(dict(ok=True, **summary,maps=count,models=rows),out,indent=2)
        out.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]),"--partial" in sys.argv)
