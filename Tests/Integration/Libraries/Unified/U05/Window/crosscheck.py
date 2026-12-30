"""Tie the U05.11 trajectory to the measured readout and saved group maps."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from settings import PANELS, centers
from replay import PRIOR, MODES, IDS, require


def read(path):
    report = json.loads(path.read_text())
    require(report["ok"], str(path))
    return report


def audit_commands(active):
    # Example bus: fixed-width, central selector knows the references,
    # no headers or acknowledgement of physical transport. All paths
    # compare the drive locally. Each comparison/ack is reduced and echoed.
    report = {}
    for mode in MODES:
        counts = Counter()
        for key, modes in active["models"].items():
            record = modes[mode]
            history = record["history"]
            for row in history:
                counts["compare"] += int(row["check"] >= 0)
                counts["confirm"] += int(row["ack"] >= 0)
                if row["signal"] is not None:
                    counts["select"] += 1
                    require(0<=row["signal"]<1600 and len(row["arrivals"])==6 and
                            all(0<=a<1600 for a in row["arrivals"]) and
                            all(1<=b<=641 for b in row["before"]), key+" link fields")
        ready = counts["select"]
        flags = counts["compare"]+counts["confirm"]
        totals = active["totals"][mode]
        require((ready, counts["compare"], counts["confirm"]) ==
                (totals["commands"], totals["checks"], totals["ack"]), "message counts")
        # z in [-1599,1599], b in [1,641], h in [0,1599].
        counts["input_bits"] = 6*((12+10)*ready+flags)
        counts["broadcast_bits"] = 11*ready+flags
        counts["total_bits"] = counts["input_bits"]+counts["broadcast_bits"]
        report[mode] = dict(counts)
    return report


def link_models(active, terminal):
    shift = {}
    for key, modes in active["models"].items():
        result = shift.setdefault(key[1:3], Counter())
        observation = terminal["models"][key]
        i = int(key[-2:])
        for mode, row in modes.items():
            record = observation[mode]
            require(row["aligned"] and row["offset"]==record["shift"] and
                    row["final"]==[p[4] for p in record["paths"]], key+mode+" alignment")
            for field in ("trace","back"):
                for j,option in enumerate(("old","k2")):
                    values = record[field]
                    if not values["admitted"][j]:
                        continue
                    a = values["first"][f"shiftP{i}"][j]
                    result[mode+"_"+field+"_"+option] += int(a is not None and 557<=a<=1057)
    return shift


def verify_grid(root, grid, summary):
    names = grid["scenarios"]
    require(len(names)==22 and grid["cells"]==len(IDS)*len(names)*459*419,"cells")
    sensitive = []
    for key,m in grid["models"].items():
        for name,record in m["scenarios"].items():
            for item in record["sensitive_points"]:
                require(not (item[2]<520 and item[4]>1020), "ambiguous across both boundaries")
                sensitive.append([key,name,*item])
    x,y = np.arange(41,500)[:,None],np.arange(81,500)[None,:]
    with np.load(root/"grid.npz") as archive, np.load(PRIOR/"grid.npz") as prior:
        require(set(archive.files)==set(IDS), "map IDs")
        for code in ("12","16"):
            for panel,(start,_) in PANELS.items():
                keys = [f"T{code}{i:02d}" for i in range(start,start+4)]
                arrays = [archive[k] for k in keys]
                dist = np.minimum.reduce([np.maximum(abs(x-a),abs(y-b))
                                          for a,b in centers(start).values()])
                for k,arr in zip(keys,arrays,strict=True):
                    for name,field in (("source","old"),("A00_new_k2","new")):
                        model = grid["models"][k][field]
                        require(np.array_equal(arr[names.index(name)],prior[model][1]),k+name)
                    for mode,owner in grid["models"][k]["aliases"].items():
                        a=names.index(mode+"_new_old")
                        b=names.index(owner+"_new_old")
                        require(np.array_equal(arr[a:a+4], arr[b:b+4]), k+" alias")
                ref = np.minimum.reduce([arr[names.index("A00_new_k2")] for arr in arrays])[dist<=20]
                for j,name in enumerate(names):
                    data = summary["groups"][code][panel][name]
                    if data["admitted"]==0:
                        require(not data["passed"], "refused")
                        continue
                    first = np.minimum.reduce([arr[j] for arr in arrays])
                    silent = first==1600
                    misses = int(((dist<=20)&((first<520)|(first>1020))).sum())
                    far = int(((dist>=60)&~silent).sum())
                    middle = int(((20<dist)&(dist<60)&~silent).sum())
                    require((data["misses"],data["far"],data["intermediate"])==(misses,far,middle),
                            code+panel+name+" decision")
                    require(data["passed"]==(data["admitted"]==4 and not (far or misses)),
                            code+panel+name+" pass")
                    if name.endswith("_new_k2"):
                        w = data["window"]
                        pos = first[dist<=20]
                        require(w["left_misses"]==[int(np.count_nonzero((pos<edge)|(pos>1020)))
                                                    for edge in range(int(ref.min())-1,int(ref.min())+2)]
                                and w["right_misses"]==[int(np.count_nonzero((pos>edge)|(pos<520)))
                                                       for edge in range(int(ref.max())-1,int(ref.max())+2)],
                                code+panel+name+" window")
                    if name in ("source","A00_new_k2"):
                        require(not (misses or far), "baseline")
    return sensitive


def main(root):
    active, terminal, grid, summary = [read(root/(k+".json")) for k in
                                       ("replay","terminal","grid","maps")]
    shift = link_models(active, terminal)
    sensitive = verify_grid(root,grid,summary)
    centers_data = read(Path("domain/centers.json"))
    require(centers_data["samples"]==active["cases"]==56, "center control")
    messages = audit_commands(active)
    episodes = active["demonstrations"]+terminal["checked_trials"]+terminal["first_checked"]
    stats = dict(ok=True, cases=len(IDS), series=active["series"], episodes=episodes,
                 training=active["demonstrations"], calibration=terminal["checked_trials"],
                 firing=terminal["first_checked"], ticks=1600*episodes, cells=grid["cells"],
                 overlaps=grid["overlaps"], sensitive=len(sensitive), structures=grid["structures"])
    with (root/"crosscheck.json").open("x") as out:
        json.dump(dict(stats,messages=messages,shift=shift,sensitive_points=sensitive),out,indent=2)
        out.write("\n")
    print(stats, messages)


if __name__=="__main__":
    main(Path(sys.argv[1]))
