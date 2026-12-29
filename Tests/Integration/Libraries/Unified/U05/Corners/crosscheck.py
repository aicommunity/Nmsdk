"""Reconcile actual first spikes with the full grid and report paired errors."""
from pathlib import Path
import json
import sys
import numpy as np
from audit import IDS, PANELS, stimuli, require
from grid import regions, centers, RULES, SILENT


def main(root):
    def read(stem):
        return json.loads((root/(stem+".json")).read_text())

    grid, native, audit, growth, margins = map(read, ["grid","summary","audit","growth","margin"])
    require(audit["ok"] and not audit["partial"] and native["ok"], "incomplete audits")
    require(all(set(v["models"])==set(IDS) for v in (grid,native,audit,growth,margins)), "coverage")
    require(audit["first_checked"]==native["first_checked"], "native coverage")
    require((audit["legacy_subthreshold"],audit["legacy_firing"])==(240,168), "U05.03 replay")
    overlaps = boundary = ambiguous = changed = 0
    groups = {}
    print("panel rule admitted misses corners remaining false Nfar ORcornersStrict changedK1 "
          "ownMargin remainingMargin farMargin")
    with np.load(root/"grid.npz",allow_pickle=False) as arrays:
        require(set(arrays.files)==set(IDS), "grid identifiers")
        for key in IDS:
            model = audit["models"][key]
            g = grid["models"][key]
            require(g["admitted"]==model["admitted"]==native["models"][key]["admitted"],"admission")
            wave = arrays[key]
            require(wave.shape==(3,459,419) and (wave>=0).all() and (wave<=SILENT).all(),"grid")
            boundary += sum(g["peak_within_tolerance"])
            ambiguous += sum(g["ambiguous_first_tick"])
            if int(key[-2:])<=8:
                require(g["matched_U05_03"], "old K1 map")
            levels, names = stimuli(int(key[-2:]))
            for label in names:
                if label.startswith("shift"):
                    continue
                x,y = [np.flatnonzero(np.diff(q.astype(int),prepend=0)>0)[1] for q in levels[label]]
                for k,admitted in enumerate(model["admitted"]):
                    if not admitted:
                        require((wave[k]==SILENT).all(),"refused")
                        continue
                    first = model["first"][label][k]
                    require(int(wave[k,x-41,y-81])==(first if first is not None else SILENT),
                            f"{key} K{k+1} {label} differs from native")
                    overlaps += 1
        require(overlaps==sum(35*sum(v["admitted"]) for v in audit["models"].values()),"overlap")
        for panel in PANELS:
            _,masks = regions(centers(panel))
            ids = grid["ids"][panel]
            n = native["groups"][panel]
            union = np.minimum.reduce([arrays[key] for key in ids])
            rows = groups[panel] = []
            for k,rule in enumerate(grid["groups"][panel]):
                measured = n["rules"][k]
                require(rule["admitted"]==measured["admitted"] and rule["rule"]==RULES[k],"group")
                require(rule["positive"]["opportunities"]+rule["far"]["opportunities"]+
                        rule["ignored"]==grid["pairs"],"area")
                require(measured["combined_corners"]["first_timely"]==rule["corners"]["inside"],
                        "native OR corners")
                require(measured["combined_positive"]["first_timely"]==rule["centers"]["inside"],
                        "native OR targets")
                p = rule["positive"]["misses"]
                f = rule["far"]["false_trials"]
                row = dict(rule=RULES[k], admitted=rule["admitted"], misses=p,
                           remaining=rule["remaining"]["misses"], corners=rule["corners"]["misses"],
                           far=f, far_size=rule["far"]["opportunities"],
                           passed=rule["admitted"]==4 and p==0 and f==0)
                changes = [key for key in ids if grid["models"][key]["thresholds"][k]!=
                           grid["models"][key]["thresholds"][0]]
                row["changed_from_K1"] = changes
                if k==1:
                    changed += len(changes)
                if rule["admitted"]==4 and grid["groups"][panel][0]["admitted"]==4:
                    for m in ("centers","corners","remaining","far"):
                        e = union[:,masks[m]]
                        error = e!=SILENT if m=="far" else (e<520)|(e>1020)
                        row[m+"_vs_K1"] = dict(corrected=int((error[0]&~error[k]).sum()),
                                                introduced=int((~error[0]&error[k]).sum()))
                rows.append(row)
                diagnostics = [margins["models"][key]["margins"][k] for key in ids]
                worst = [min((m[col] for m in diagnostics if m["admitted"]),default=None)
                         for col in ("own","own_remaining","far")]
                print(panel,RULES[k],rule["admitted"],p,row["corners"],row["remaining"],f,
                      row["far_size"],measured["combined_corners"]["strict"],len(changes),*worst)
    totals = {}
    for name,panels in (("replication",PANELS[:2]),("new",PANELS[2:])):
        data = totals[name] = []
        for k,r in enumerate(RULES):
            rows = [groups[panel][k] for panel in panels]
            counts = {c:sum(row[c] for row in rows) if all(row[c] is not None for row in rows)
                      else None for c in ("admitted","misses","remaining","corners","far","far_size","passed")}
            counts.update(rule=r, changed=sum(len(row["changed_from_K1"]) for row in rows))
            data.append(counts)
            print(name,counts)
    episodes = growth["probes"]+audit["checked_trials"]+audit["first_checked"]+audit["cold_checked"]
    stats = dict(ok=True,overlaps=overlaps,near_threshold=boundary,ambiguous_ticks=ambiguous,
                 probe_trials=growth["probes"],episodes=episodes,ticks=episodes*SILENT,
                 grid_pairs=grid["pairs"],cells=len(IDS)*grid["pairs"]*3,changed_K2=changed)
    print(stats)
    with (root/"crosscheck.json").open("x") as f:
        json.dump(dict(stats,groups=groups,totals=totals), f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
