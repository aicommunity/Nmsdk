"""Paired U05.07 comparison, pooling counts only across explicitly named panels."""
from settings import configure
configure()
from pathlib import Path
import json
import sys
import numpy as np
from audit import IDS, PANELS, GAINS, RULES, require, stimuli
from grid import regions, centers, SILENT


def main(root):
    def read(stem):
        return json.loads((root/(stem+".json")).read_text())

    grid, native, audit, growth, controls, fit = map(read, ["grid","summary","audit","growth","verification","steps"])
    require(audit["ok"] and not audit["partial"] and native["ok"] and controls["matched_files"]==264 and fit["ok"], "incomplete audits")
    require(all(set(v["models"])==set(IDS) for v in (grid,audit)), "coverage")
    require(audit["first_checked"]==native["first_checked"], "native coverage")
    require((audit["legacy_subthreshold"],audit["legacy_firing"])==(1368,2088), "U05.06 replay")
    overlaps = boundary = ambiguous = 0
    groups = {}
    print("scheme panel rule admitted misses centers corners remaining far middle Nfar ORcorners ORfar repeats")
    with np.load(root/"grid.npz",allow_pickle=False) as arrays:
        require(set(arrays.files)==set(IDS), "grid identifiers")
        for key in IDS:
            model = audit["models"][key]
            g = grid["models"][key]
            require(g["admitted"]==model["admitted"],"admission")
            wave = arrays[key]
            require(wave.shape==(2,459,419) and (wave>=0).all() and (wave<=SILENT).all(),"grid")
            boundary += sum(g["peak_within_tolerance"])
            ambiguous += sum(g["ambiguous_first_tick"])
            if key[:-2] in ("D","I12","I16") and int(key[-2:])<=12:
                require(g["matched_U05_06"]==model["matched_U05_06"],"old K2")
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
                            f"{key} {k} {label} differs from native")
                    overlaps += 1
        require(overlaps==sum(28*sum(v["admitted"]) for v in audit["models"].values()),"overlap")
        for scheme in GAINS:
            groups[scheme]={}
            for p,panel in enumerate(PANELS):
                _,masks = regions(centers(panel))
                ids = [f"{scheme}{i:02d}" for i in range(4*p+1,4*p+5)]
                def combined(code):
                    return np.minimum.reduce([arrays[code+key[-2:]] for key in ids])
                union = combined(scheme)
                direct = combined("D")
                raw = combined("I"+scheme[1:]) if scheme.startswith(("B","C")) else None
                n = native["groups"][scheme][panel]
                rows = groups[scheme][panel] = []
                for k,rule in enumerate(grid["groups"][scheme][panel]):
                    measured = n[k]
                    require(rule["admitted"]==measured["admitted"],"group")
                    require(rule["positive"]["opportunities"]+rule["far"]["opportunities"]+
                            rule["middle"]["opportunities"]==grid["pairs"],"area")
                    for label in ("corners","positive"):
                        region="centers" if label=="positive" else label
                        require(measured["combined_"+label]["first_timely"]==rule[region]["inside"],
                                "native OR "+label)
                    row = dict(rule=RULES[k], admitted=rule["admitted"], passed=rule["success"],
                               misses=rule["positive"]["misses"], centers=rule["centers"]["misses"],
                               remaining=rule["remaining"]["misses"], corners=rule["corners"]["misses"],
                               far=rule["far"]["false_trials"], far_size=rule["far"]["opportunities"],
                               intermediate=rule["middle"]["hit"],middle_size=rule["middle"]["opportunities"],
                               or_corners=measured["combined_corners"]["first_timely"],
                               or_swaps=measured["combined_negative"]["response"],
                               or_edges=measured["combined_edges"]["response"],
                               or_far=measured["combined_far"]["response"],
                               repeats=measured["combined_all"]["repeat"],
                               axon_links=sum(t[4] for key in ids for t in audit["models"][key]["paths"]))
                    for ref, base in (("vs_D",direct[k]),("vs_fixed",union[0]),
                                      ("vs_I",raw[k] if raw is not None else None)):
                        if base is None:
                            continue
                        delta = row[ref]={}
                        for band in ("positive","far"):
                            a,b = base[masks[band]],union[k][masks[band]]
                            def err(v):
                                return v!=SILENT if band=="far" else (v<520)|(v>1020)
                            delta[band] = dict(corrected=int((err(a)&~err(b)).sum()),
                                               introduced=int((~err(a)&err(b)).sum()))
                    rows.append(row)
                    print(scheme,panel,RULES[k],*(row[q] for q in (
                        "admitted","misses","centers","corners","remaining","far","intermediate",
                        "far_size","or_corners","or_far","repeats")))
    totals = {}
    for name,panels in (("prior",PANELS[:3]),("new",PANELS[3:]),("all",PANELS)):
        totals[name] = {}
        for scheme in GAINS:
            data = totals[name][scheme] = []
            for k,r in enumerate(RULES):
                rows = [groups[scheme][panel][k] for panel in panels]
                counts = {c:sum(row[c] for row in rows) if all(row[c] is not None for row in rows)
                          else None for c in rows[0] if c!="rule" and not c.startswith("vs_")}
                counts["rule"]=r
                data.append(counts)
    # After restoring the terminal design, the main trials should agree
    # sample by sample, including the response after the first spike.
    comparisons = []
    for i in range(1,21):
        for gain in ("12","16"):
            source = root/f"I{gain}{i:02d}"
            for scheme in ("B","C"):
                dest = root/f"{scheme}{gain}{i:02d}"
                for file in ("design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"):
                    require((source/file).read_bytes()==(dest/file).read_bytes(),
                            f"{source.name} {dest.name} {file} final response")
                comparisons.append([source.name,dest.name])
    episodes = (growth["probes"]+audit["checked_trials"]+audit["first_checked"]+
                audit["cold_checked"]+fit["totals"]["demonstrations"])
    reused = (sum(r["probes"] for k,r in growth["models"].items() if int(k[-2:])<=12)
              +audit["legacy_subthreshold"]+audit["legacy_firing"]+controls["reused_models"]
              +fit["totals"]["reused_demonstrations"])
    stats = dict(ok=True,reused=reused,new=episodes-reused,matching_terminal_records=len(comparisons),overlaps=overlaps,near_threshold=boundary,ambiguous_ticks=ambiguous,
                 probe_trials=growth["probes"],episodes=episodes,ticks=episodes*SILENT,
                 grid_pairs=grid["pairs"],cells=len(IDS)*grid["pairs"]*2)
    print(stats)
    with (root/"crosscheck.json").open("x") as f:
        json.dump(dict(stats,groups=groups,totals=totals), f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
