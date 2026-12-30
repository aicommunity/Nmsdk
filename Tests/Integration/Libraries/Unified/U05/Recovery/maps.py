"""U05.10 first crossings on user-X99. Run after terminal.py.

python3 tools/maps.py work/series10
T1213 denotes target 13 after a change from F=1.6 to F=1.2.
Each NPZ entry is indexed by (scenario, x-41, y-81) in SCENARIOS order.
1600 denotes no response or refusal. Always consult admission separately.
The control is U05.09 W at the gain actually used for the map.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path

from settings import PANELS, configure
configure()
import audit
import grid
from grid import AXES, SHAPE, SILENT, TOL, require
import numpy as np


PRIOR = Path("../U05-09/work/series09")
GAINS = {"12": 1.2, "16": 1.6}
OTHER = {"12": "16", "16": "12"}
SCENARIOS = ("source", "before", "P_new_old", "P_new_k2", "P_back_old", "P_back_k2",
             "C_new_old", "C_new_k2", "C_back_old", "C_back_k2")
SETS = {"prior": tuple(PANELS)[:3], "u08": tuple(PANELS)[3:5],
        "new": tuple(PANELS)[5:], "all": tuple(PANELS)}
IDS = tuple(f"T{code}{i:02d}" for code in GAINS for i in range(1, 29))
BANDS = ("positive", "middle", "far")
SPLIT = ("centers", "corners", "remaining")


def readout(folder, gain, i, old_only=False):
    """Reuse the U05.09 equation and scan. A single K2 never uses D's threshold."""
    own = audit.centers(i)[i]
    targets = list(audit.centers(i).values())
    paths = audit.check_paths(folder, i)
    thresholds = grid.read_thresholds(folder/"threshold.tsv")
    if old_only:
        thresholds = np.array([thresholds[1], 1.])
    a, b = [grid.line_table(addr, paths, GAINS[gain]) for addr in grid.ADDRESSES]
    first, near, sensitive, scanned = grid.first_maps(a, b, thresholds)
    checks = grid.check_maps(paths, targets, own, a, b, thresholds, first, GAINS[gain])
    rows = []
    for j in range(1 if old_only else 2):
        th = float(thresholds[j])
        cells = []
        if sensitive[j]:
            # Only cells where a bounded perturbation can change the first
            # crossing require a second scan to recover both possible limits.
            bounds = np.array([th-TOL, th+TOL])
            low, high = grid.first_maps(a, b, bounds)[0]
            ix, iy = np.nonzero(low != high)
            require(len(ix)==sensitive[j] and np.all(low<=first[j]) and np.all(first[j]<=high),
                    f"{folder} first-crossing margins")
            for x,y in zip(ix, iy):
                drives = {addr:grid.line_inputs(addr,GAINS[gain])[pos]
                          for addr,pos in zip(grid.ADDRESSES,(x,y),strict=True)}
                full, _ = grid.predict(paths,drives)
                joined = (a[x]+b[y])/grid.BRANCHES
                err = float(np.max(np.abs(full-joined)))
                require(err<=TOL, f"{folder} sensitive-point potential")
                checks["max_predict_error"] = max(checks["max_predict_error"],err)
                spikes = np.flatnonzero(full>=th)
                tick = int(spikes[0]) if spikes.size else SILENT
                lo, exact, hi = int(low[x,y]), int(first[j,x,y]), int(high[x,y])
                require(lo<=tick<=hi and lo<SILENT, f"{folder} sensitive-point timing")
                cells.append([AXES[0][x], AXES[1][y], lo, exact, hi, tick, float(joined[lo]-th)])
        rows.append(dict(gain=gain, threshold=th, admitted=th<1., scanned_ticks=scanned,
                         peak_within_tolerance=near[j], ambiguous_first_tick=sensitive[j],
                         sensitive_points=cells, **checks))
    return first[:len(rows)], rows, paths


def overlap(i, row, j, first, meta, name):
    """The owner shift moves end points too and has no corresponding grid cell."""
    require(row["admitted"][j]==meta["admitted"] and row["thresholds"][j]==meta["threshold"],
            f"{name} threshold or admission")
    events, _ = audit.stimuli(i)
    labels = [f"refP{i}", f"refN{i}", "edge1", *(f"corner{i}_{d}" for d in ("mm","mp","pm","pp"))]
    require(set(row["first"])==set(labels+[f"shiftP{i}"]), f"{name} stimulus list")
    checked = 0
    for label in labels:
        tick = row["first"][label][j]
        if not meta["admitted"]:
            require(tick is None, f"{name} {label} response despite refusal")
            continue
        x,y = [np.flatnonzero(np.diff(q.astype(int), prepend=0)>0)[1] for q in events[label]]
        actual = int(first[x-AXES[0].start, y-AXES[1].start])
        require(actual==(tick if tick is not None else SILENT), f"{name} {label} {actual} vs {tick}")
        checked += 1
    return checked


def compute(task):
    root, key, record = task
    new, i = key[1:3], int(key[-2:])
    old = OTHER[new]
    source, target = f"W{old}{i:02d}", f"W{new}{i:02d}"
    require(record["old"]==source and record["new"]==target, f"{key} direction")
    separate = record["separate"]
    require(separate==(root/key/"C").is_dir() and separate==(record["C"] is not None),
            f"{key} C folder")
    maps, entries = {}, {}

    def add(name, array, row, trials=None, column=0):
        row["overlaps"] = overlap(i,trials,column,array,row,key+" "+name) if trials else 0
        row["control"] = source if row["gain"]==old else target
        maps[name], entries[name] = array, row

    for name,gain in (("source",old), ("before",new)):
        first, meta, initial = readout(PRIOR/source, gain, i, old_only=True)
        add(name, first[0], meta[0], record["before"] if name=="before" else None)
    destination = audit.check_paths(PRIOR/target, i)
    target_th = grid.read_thresholds(PRIOR/target/"threshold.tsv")[1]
    require(entries["source"]["admitted"] and target_th<1., f"{key} W control not admitted")
    for policy in ("P","C"):
        for direction,gain,field in (("new",new,"trace"), ("back",old,"back")):
            prefix = policy+"_"+direction+"_"
            if policy=="C" and not separate:
                for option in ("old","k2"):
                    alias = "P_"+direction+"_"+option
                    maps[prefix+option] = maps[alias]
                    entries[prefix+option] = dict(entries[alias], alias=alias, overlaps=0)
                continue
            first, meta, paths = readout(root/key/policy, gain, i)
            require(all(p[:4]==q[:4] for p,q in zip(paths, initial, strict=True)),
                    f"{key} {policy} altered dendrite or contacts")
            require(meta[0]["threshold"]==entries["source"]["threshold"], f"{key} old K2")
            if policy=="P":
                require(paths==destination and meta[1]["threshold"]==target_th,
                        f"{key} P terminal geometry or K2 differs from {target}")
            for j,option in enumerate(("old","k2")):
                add(prefix+option, first[j], meta[j], record[policy][field], j)
    require(tuple(maps)==SCENARIOS, f"{key} scenario coverage")
    stack = np.stack(list(maps.values()))
    return key, stack, dict(old=source, new=target, separate=separate, scenarios=entries)


def timely(x):
    return (x>=520) & (x<=1020)


def difference(base, observed, masks):
    """First-tick differences and changes in prescribed decisions are distinct."""
    changed = base != observed
    a, b = base<SILENT, observed<SILENT
    timing = changed & a & b
    out = dict(different=int(changed.sum()), timing_only=int(timing.sum()),
               lost_response=int((a & ~b).sum()), gained_response=int((b & ~a).sum()),
               max_tick_difference=int(np.max(np.abs(base[timing]-observed[timing]),initial=0)))
    require(out["different"]==out["timing_only"]+out["lost_response"]+out["gained_response"],
            "tick partition")
    for band in BANDS:
        out["different_"+band] = int((changed & masks[band]).sum())
    for name,band,left,right in (("miss","positive",~timely(base),~timely(observed)),
                                 ("false","far",a,b)):
        out[name+"_introduced"] = int((masks[band] & ~left & right).sum())
        out[name+"_corrected"] = int((masks[band] & left & ~right).sum())
        out[name+"_both"] = int((masks[band] & left & right).sum())
    return out


def uncertainty(ticks, rows, masks):
    """A later neuron can be uncertain even when the group time is stable."""
    low, high = ticks.copy(), ticks.copy()
    for r, entry in enumerate(rows):
        for x,y,a,t,b,_,_ in entry["sensitive_points"]:
            u,v = x-AXES[0].start, y-AXES[1].start
            require(ticks[r,u,v]==t, "sensitivity coordinate")
            low[r,u,v],high[r,u,v] = a,b
    earliest,latest = low.min(axis=0), high.min(axis=0)
    return dict(ambiguous_first_tick=int((earliest!=latest).sum()),
                ambiguous_far=int((masks["far"] & ((earliest<SILENT)!=(latest<SILENT))).sum()),
                ambiguous_positive=int((masks["positive"] & (timely(earliest)!=timely(latest))).sum()))


def group(ticks, rows, reference, masks, name):
    first = ticks.min(axis=0)
    admitted = sum(m["admitted"] for m in rows)
    hit = first < SILENT
    miss = ~timely(first)
    item = dict(admitted=admitted, refused=4-admitted, overlaps=sum(r["overlaps"] for r in rows),
                positive_size=int(masks["positive"].sum()), far_size=int(masks["far"].sum()),
                middle_size=int(masks["middle"].sum()),
                peak_within_tolerance=sum(m["peak_within_tolerance"] for m in rows),
                ambiguous_model_ticks=sum(m["ambiguous_first_tick"] for m in rows),
                **uncertainty(ticks,rows,masks))
    for k in ("positive",*SPLIT):
        item["misses" if k=="positive" else k] = int((miss & masks[k]).sum()) if admitted else None
    item["far"] = int((hit & masks["far"]).sum()) if admitted else None
    item["intermediate"] = int((hit & masks["middle"]).sum()) if admitted else None
    item["passed"] = admitted==4 and item["misses"]==0 and item["far"]==0
    if admitted:
        require(item["misses"]==sum(item[k] for k in SPLIT), name+" positives")
        base = reference.min(axis=0)
        diff = item["vs_control"] = difference(base,first,masks)
        require(item["misses"]==diff["miss_introduced"]+diff["miss_both"] and
                item["far"]==diff["false_introduced"]+diff["false_both"], name+" transitions")
        # Individual cells carry timing only. The classification target is
        # defined for the first event across the entire four-neuron group.
        item["different_model_cells"] = int((ticks!=reference).sum())
    else:
        item.update(vs_control=None,different_model_cells=None)
    return first, item


def write_errors(writer, code, panel, name, ticks, first, distances, masks, item):
    if not item["admitted"]:
        return
    invalid = ((masks["positive"] & ~timely(first)) | (masks["far"] & (first<SILENT)))
    require(int(invalid.sum())==item["misses"]+item["far"], "error file coverage")
    for i,j in zip(*np.nonzero(invalid)):
        kind = "far" if masks["far"][i,j] else next(k for k in SPLIT if masks[k][i,j])
        writer.writerow((code,panel,name,kind,AXES[0][i],AXES[1][j],distances[i,j],first[i,j],
                         *ticks[:,i,j]))


def aggregate(rows):
    result = {}
    for key in rows[0]:
        values = [row[key] for row in rows]
        if any(v is None for v in values):
            result[key] = None
        elif isinstance(values[0],dict):
            result[key] = aggregate(values)
        else:
            result[key] = (max if key=="max_tick_difference" else sum)(values)
    return result


def compare(models, arrays, writer):
    groups, totals = {}, {}
    with np.load(PRIOR/"grid.npz",allow_pickle=False) as archive:
        for code in GAINS:
            panels = groups[code] = {}
            for panel,(start,_) in PANELS.items():
                ids = [f"T{code}{i:02d}" for i in range(start,start+4)]
                dist,masks = grid.regions(grid.centers(panel))
                stack = np.stack([arrays[k] for k in ids])
                references = {field:np.stack([archive[models[k][field]][1] for k in ids])
                              for field in ("old","new")}
                rows = panels[panel] = {}
                unions = {}
                for index,name in enumerate(SCENARIOS):
                    entries = [models[k]["scenarios"][name] for k in ids]
                    field = "old" if name=="source" or "_back_" in name else "new"
                    reference = references[field]
                    require(all(entry["control"]==models[k][field] for k,entry in zip(ids,entries)),
                            name+" reference")
                    ticks = stack[:,index]
                    first,item = group(ticks, entries, reference, masks, name)
                    unions[name], rows[name] = first,item
                    if name.startswith("C_"):
                        alt = "P"+name[1:]
                        item["vs_P"] = difference(unions[alt],first,masks) if item["admitted"] else None
                    if "_new_" in name:
                        item["vs_before"] = difference(unions["before"],first,masks) if item["admitted"] else None
                    if name in ("source","P_new_k2"):
                        require(item["admitted"]==4 and item["different_model_cells"]==0,
                                f"{code} {panel} {name} differs from U05.09")
                    write_errors(writer,code,panel,name,ticks,first,dist,masks,item)
            totals[code] = {label:{s:aggregate([panels[p][s] for p in pack]) for s in SCENARIOS}
                            for label,pack in SETS.items()}
    return groups, totals


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--workers", type=int, choices=range(1,5), default=4)
    cfg = parser.parse_args()
    root = cfg.root
    files = [root/name for name in ("grid.npz","grid.json","maps.json","grid-errors.tsv")]
    require(not any(p.exists() for p in files), "choose clean map output paths")
    require(SHAPE==(459,419) and SILENT==1600 and len(PANELS)==7,"U05.09 grid profile")
    terminal = json.loads((root/"terminal.json").read_text(encoding="utf-8"))
    require(terminal["ok"] and not terminal["partial"] and set(terminal["models"])==set(IDS),
            "terminal coverage")
    arrays,models = {},{}
    jobs = [(root,key,terminal["models"][key]) for key in IDS]
    with ProcessPoolExecutor(max_workers=cfg.workers) as pool:
        for key,ticks,info in pool.map(compute,jobs):
            require(ticks.shape==(len(SCENARIOS),*SHAPE) and
                    (ticks>=0).all() and (ticks<=SILENT).all(), key+" array")
            arrays[key],models[key] = ticks,info
            print(key,"separate",info["separate"],flush=True)

    with files[3].open("x",encoding="utf-8",newline="") as f:
        writer = csv.writer(f, delimiter="\t",lineterminator="\n")
        writer.writerow("final_gain panel scenario kind x y distance first t1 t2 t3 t4".split())
        groups,totals = compare(models,arrays,writer)
    with files[0].open("xb") as f:
        np.savez_compressed(f,**arrays)
    with np.load(files[0],allow_pickle=False) as copy:
        require(set(copy.files)==set(IDS) and all(np.array_equal(copy[k],v) for k,v in arrays.items()),
                "map archive")

    entries = [m["scenarios"][name] for m in models.values() for name in SCENARIOS]
    overlaps = sum(r["overlaps"] for r in entries)
    require(overlaps*8==7*terminal["first_checked"], "terminal non-shift records")
    require(overlaps==7*sum(r["admitted"] for m in models.values() for s,r in m["scenarios"].items()
                            if s!="source" and "alias" not in r),"terminal overlap count")
    pairs = SHAPE[0]*SHAPE[1]
    stats = dict(ok=True, scenarios=SCENARIOS, pairs=pairs, transitions=len(models),
                 separate=sum(m["separate"] for m in models.values()),
                 cells=len(entries)*pairs, overlaps=overlaps,
                 matched_source=len(models), matched_adapted_P=len(models),
                 max_predict_error=max(r["max_predict_error"] for r in entries))
    save(files[1],dict(stats,axes=[[a.start,a[-1]] for a in AXES], shape=SHAPE,
                       silent=SILENT,tolerance=TOL,first_crossing_only=True,
                       sensitive_fields=["x","y","earliest","grid","latest","full","earliest_minus_threshold"],
                       models=models))
    save(files[2],dict(stats,sets=SETS,groups=groups,totals=totals,
                       notes=["Keys 12 and 16 denote the destination gain.",
                              "Source and back use the starting W as control. Other scenarios use the final W.",
                              "B, R and P share the P readout. An absent C uses P, without double-counting direct checks.",
                              "Different counts all unequal first ticks. Timing_only requires both responses.",
                              "Error transitions are from the named reference to the current group.",
                              "Admitted is the number of admitted models. Passed counts successful four-model panels.",
                              "Area totals count an input once per panel. Cell totals include aliases."]))
    for code in GAINS:
        print("final_gain scenario admitted misses far intermediate tick_differences")
        for name,row in totals[code]["all"].items():
            print(code,name,row["admitted"],row["misses"],row["far"],row["intermediate"],
                  (row["vs_control"] or {}).get("different"))
    print(stats)


if __name__=="__main__":
    main()
