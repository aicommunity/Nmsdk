"""Join the growth, native and grid audits. Preserve distinct selection/test outcomes."""
from pathlib import Path
import json
import sys
import numpy as np
from audit import IDS, stimuli, require
from grid import GROUPS, PANELS, TICKS


def main(root):
    def read(name):
        return json.loads((root/(name+".json")).read_text())

    grid, native, audit, growth = [read(k) for k in ("grid","summary","audit","growth")]
    require(audit["ok"] and not audit["partial"] and native["ok"], "incomplete audits")
    require(all(set(v["models"])==set(IDS) for v in (grid,native,audit,growth)),"coverage")
    require(audit["first_checked"]==native["first_checked"],"firing coverage")
    overlaps = boundary = ambiguous = 0
    with np.load(root/"grid.npz",allow_pickle=False) as arrays:
        require(set(arrays.files)==set(IDS),"grid identifiers")
        for key in IDS:
            model = audit["models"][key]
            g = grid["models"][key]
            require(g["admitted"]==model["admitted"],"admission")
            wave = arrays[key]
            require(wave.shape==(2,459,419) and (wave>=0).all() and (wave<=TICKS).all(), "grid")
            require((wave[1]>=wave[0]).all(),"K1 earlier than K0")
            boundary += sum(g["peak_within_tolerance"])
            ambiguous += sum(g["ambiguous_first_tick"])
            levels, names = stimuli(int(key[-2:]))
            for label in names:
                if label.startswith("shift"):
                    continue  # endpoints also change
                middle = [int(np.flatnonzero(np.diff(q.astype(int),prepend=0)>0)[1])
                          for q in levels[label]]
                x,y = middle
                for k,th in enumerate(g["thresholds"]):
                    if th==1:
                        require((wave[k]==TICKS).all(),"refusal")
                        continue
                    first = model["first"][label][k]
                    require(int(wave[k,x-41,y-81])==(first if first is not None else TICKS),
                            f"{key} K{k} at {label} differs from native")
                    overlaps += 1
    require(overlaps==sum(20*sum(v["admitted"]) for v in audit["models"].values()), "overlap")
    groups = {}
    print("group panel K0/K1: misses,far10; misses,far20; single>=32; cost d,s,a,probes")
    for group in GROUPS:
        groups[group] = {}
        for panel,(start,_) in PANELS.items():
            n = native["groups"][group][panel]
            counts = n["resources"]
            probes = sum(growth["models"][f"{group}{idx:02d}"]["probes"] for idx in range(start,start+4))
            info = groups[group][panel] = dict(probes=probes, resources=counts, rules=[])
            for k,rule in enumerate(grid["groups"][group][panel]):
                require(rule["admitted"]==n["rules"][k]["admitted"], "group coverage")
                result = {}
                for width in ("10","20"):
                    pos,far = rule[width]["positive"],rule[width]["far"]
                    require(pos["opportunities"]+far["opportunities"]+rule[width]["ignored"]
                            ==grid["pairs"],"area")
                    result[width] = [pos["misses"],far["false_trials"]]
                    result[width+"_pass"] = rule["admitted"]==4 and result[width]==[0,0]
                result["single32"] = rule["single"][">=32"]["hit"]
                info["rules"].append(result)
                print(group,panel,k,result["10"],result["20"],result["single32"],
                      counts["dendrite_segments"],counts["contacts"],counts["axon_links"],probes)
    episodes = growth["probes"]+audit["checked_trials"]+audit["first_checked"]+audit["cold_checked"]
    stats = dict(ok=True, overlaps=overlaps, near_threshold=boundary, ambiguous_ticks=ambiguous,
                 probe_trials=growth["probes"], episodes=episodes, ticks=episodes*TICKS,
                 grid_pairs=grid["pairs"], cells=len(IDS)*grid["pairs"]*2)
    print(stats)
    with (root/"crosscheck.json").open("x") as f:
        json.dump(dict(stats,groups=groups),f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
