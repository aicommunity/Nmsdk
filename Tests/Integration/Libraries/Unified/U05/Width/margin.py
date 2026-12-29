"""Post hoc feasibility. No threshold or structure from this diagnostic is fitted."""
from pathlib import Path
import json
import sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from grid import (GROUPS, PANELS, BRANCHES, ADDRESSES, AXES, TOL, centers, distances,
                  line_table, read_paths, require)


def assess(root, key, center, far_mask, radius):
    paths = read_paths(root/key/"paths.tsv")
    a,b = [line_table(address, paths) for address in ADDRESSES]
    x,y = center
    ix,iy = x-AXES[0].start, y-AXES[1].start
    v = (a[ix-radius:ix+radius+1,None,:]+b[None,iy-radius:iy+radius+1,:])/BRANCHES
    require(v.shape[:2]==(2*radius+1,2*radius+1),"positive square")
    p = v[:,:,520:1021].max(axis=2)
    u = float(p.min())
    weakest = np.unravel_index(p.argmin(), p.shape)
    early = float(v[:,:,:520].max())
    # Rows with identical permissible y form Cartesian products A x B.
    # Within one product, maximize the two contributions separately at each tick.
    masks, groups = np.unique(far_mask,axis=0,return_inverse=True)
    strongest = None
    for j, mask in enumerate(masks):
        rows = np.flatnonzero(groups.ravel()==j)
        cols = np.flatnonzero(mask)
        if not len(cols):
            continue
        peak = (a[rows].max(axis=0)+b[cols].max(axis=0))/BRANCHES
        t = int(peak.argmax())
        r,s = rows[a[rows,t].argmax()],cols[b[cols,t].argmax()]
        require(far_mask[r,s] and (a[r,t]+b[s,t])/BRANCHES==peak[t],"far maximum")
        point = (float(peak[t]),int(r)+AXES[0].start,int(s)+AXES[1].start,t)
        if strongest is None or point[0]>strongest[0]:
            strongest = point
    bounds = np.loadtxt(root/key/"threshold.tsv").reshape((2,3))
    low = max(early, strongest[0])
    strict = max(low, float(bounds[1,0]))
    return dict(weakest=[u,x+int(weakest[0])-radius,y+int(weakest[1])-radius],
                strongest=strongest, early=early, gap=u-low, omission_gap=u-strict,
                used=[bool(low<th<=u and th<1.) for th in bounds[:,2]])


def work(task):
    root, group, panel = task
    originals = centers(panel)
    d,_ = distances(originals)
    results = {}
    for radius in (10,20):
        rows = {}
        for j,c in enumerate(originals):
            key = f"{group}{PANELS[panel][0]+j:02d}"
            rows[key] = assess(root,key,c,d>=3*radius,radius)
        groups = list(rows.values())
        results[str(radius)] = dict(models=rows, min_gap=min(m["gap"] for m in groups),
                                    feasible=sum(m["gap"]>TOL for m in groups),
                                    with_omissions=sum(m["omission_gap"]>TOL for m in groups),
                                    satisfied=[sum(m["used"][k] for m in groups) for k in (0,1)])
    return group,panel,results


def main(root):
    tasks = [(root,g,p) for g in GROUPS for p in PANELS]
    report = {}
    with ProcessPoolExecutor(max_workers=4) as pool:
        for group,panel,rows in pool.map(work,tasks):
            report.setdefault(group,{})[panel] = rows
            for r in rows.values():
                print(group,panel,r["feasible"],r["with_omissions"],r["satisfied"],r["min_gap"])
    with (root/"margin.json").open("x") as f:
        json.dump(report,f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
