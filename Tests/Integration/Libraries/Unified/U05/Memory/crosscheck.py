"""Paired U05.09 comparison, pooling counts only across explicitly named panels."""
from settings import REUSED, configure
configure()
from pathlib import Path
import json
import sys
import numpy as np
from audit import IDS, PANELS, GAINS, RULES, require, stimuli
from grid import regions, centers, SILENT


SETS = {"prior": PANELS[:3], "u08": PANELS[3:5], "new": PANELS[5:], "all": PANELS}


def check_steps(root, fit, audit):
    """Match the stepwise proof to receiver geometry and the frozen prior."""
    bounds = {}
    for line in (root.resolve().parents[1]/"protocol"/"bounds.tsv").read_text(encoding="utf-8-sig").splitlines():
        gain, lo, hi = map(int, line.split("\t"))
        require(0 < lo <= hi < 4*lo and gain not in bounds, "prior interval")
        bounds[gain] = [lo, hi]
    require(set(bounds)=={12,16}, "prior gains")
    models = fit["models"]
    require(set(models)=={key for key in IDS if not key.startswith("D")} and
            set(fit["references"])=={key for key in IDS if key.startswith("D")}, "path coverage")
    for key, m in models.items():
        base = audit["models"]["D"+key[-2:]]["paths"]
        saved = audit["models"][key]["paths"]
        require(m["panel"]==audit["models"][key]["panel"] and m["converged"] and
                m["direct"]==[p[4] for p in base] and m["final"]==[p[4] for p in saved],
                f"{key} saved geometry")
        target = [a-b for a,b in zip(m["final"],m["direct"],strict=True)]
        shifts = m["shifts"]
        clock = max(0, max(1+d-p[4] for d,p in zip(shifts,base,strict=True)))
        n = len(m["history"])
        require(m["offset"]==clock and target==[clock-d for d in shifts] and
                m["edits"]==sum(map(abs,target)) and n==1+max(clock,max(map(abs,target)))
                and n==m["demonstrations"]==m["signals_checked"], f"{key} lower bounds")
        state = bounds[int(key[1:3])]
        lengths = m["direct"]
        for t,h in enumerate(m["history"]):
            left = max(0,clock-t)
            require(h["before"]==lengths and h["offset"]==min(clock,t) and
                    h["next_offset"]==min(clock,t+1) and h["done"]==(t==n-1),
                    f"{key} step {t+1}")
            lengths = h["after"]
            if key.startswith("Q"):
                require(h["signal"]==left.bit_length(), f"{key} demand class")
            else:
                lo,hi = state
                require(h["memory_before"]==state and lo<=left<=hi,
                        f"{key} incoming interval {t+1}")
                if left:
                    bit = int(left >= 2*lo)
                    state = [2*lo-1, hi-1] if bit else [lo-1,min(hi,2*lo-1)-1]
                else:
                    require(state==[0,0], f"{key} clock exhausted")
                    bit = int(t<n-1)
                require(h["signal"]==bit and h["memory_after"]==state,
                        f"{key} outgoing interval {t+1}")
        require(lengths==m["final"] and (key.startswith("Q") or state==[0,0]), f"{key} final state")
    fields = ("demonstrations", "edits", "added", "removed", "shift_steps", "joint_steps",
              "signals_checked", "memory_checked")
    def aggregate(rows):
        return {field:sum(m[field] for m in rows) for field in fields}
    require(all(v==fit["totals"][k] for k,v in aggregate(models.values()).items()), "learning totals")
    old_steps = sum(m["demonstrations"] for key,m in models.items() if key in REUSED)
    require(fit["totals"]["reused_demonstrations"]==old_steps, "reused training")
    learning = {}
    for label, panels in SETS.items():
        learning[label] = {}
        for code in GAINS:
            if code=="D":
                continue
            rows = [m for key,m in models.items() if key[:-2]==code and m["panel"] in panels]
            require(len(rows)==4*len(panels), f"{code} {label} schedule coverage")
            values = aggregate(rows)
            for field,value in values.items():
                require(value==sum(fit["panels"][code][p][field] for p in panels),
                        f"{code} {label} {field}")
            learning[label][code] = dict(values, models=len(rows))
    return learning


def main(root):
    def read(stem):
        return json.loads((root/(stem+".json")).read_text())

    grid, native, audit, growth, controls, fit = map(read, ["grid","summary","audit","growth","verification","steps"])
    require(audit["ok"] and not audit["partial"] and native["ok"] and controls["ok"] and fit["ok"],
            "incomplete audits")
    require((controls["matched_files"],controls["reused_models"],controls["new_models"])==(480,60,80)
            and controls["matched_U05_08"]=={k:k for k in REUSED}, "control files")
    require(len(PANELS)==7 and set(grid["groups"])==set(GAINS) and grid["pairs"]==459*419,
            "grid coverage")
    learning = check_steps(root, fit, audit)
    require(all(set(v["models"])==set(IDS) for v in (grid,audit)), "coverage")
    require(audit["first_checked"]==native["first_checked"], "native coverage")
    require((audit["legacy_subthreshold"],audit["legacy_firing"])==(2280,3480), "U05.08 replay")
    overlaps = boundary = ambiguous = 0
    groups = {}
    print("scheme panel rule admitted misses centers corners remaining far middle Nfar ORcorners ORfar repeats")
    with np.load(root/"grid.npz",allow_pickle=False) as arrays:
        require(set(arrays.files)==set(IDS), "grid identifiers")
        for key in IDS:
            model = audit["models"][key]
            g = grid["models"][key]
            require(g["admitted"]==model["admitted"] and
                    g["thresholds"]==[model["bounds"][0], model["bounds"][3]],f"{key} admission")
            wave = arrays[key]
            require(wave.shape==(2,459,419) and (wave>=0).all() and (wave<=SILENT).all(),"grid")
            boundary += sum(g["peak_within_tolerance"])
            ambiguous += sum(g["ambiguous_first_tick"])
            control = key if key in REUSED else None
            require(g.get("matched_U05_08")==model.get("matched_U05_08")==control,"control map")
            if key.startswith("W"):
                require(np.array_equal(wave,arrays["Q"+key[1:]]), f"{key} Q vs W grid")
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
                raw = combined("Q"+scheme[1:]) if scheme.startswith("W") else None
                require(grid["ids"][scheme][panel]==ids, f"{scheme} {panel} map order")
                n = native["groups"][scheme][panel]
                rows = groups[scheme][panel] = []
                for k,rule in enumerate(grid["groups"][scheme][panel]):
                    measured = n[k]
                    require(rule["rule"]==measured["rule"]==RULES[k] and
                            rule["admitted"]==measured["admitted"],"group")
                    for band,mask in masks.items():
                        cells = union[k][mask]
                        require(rule[band]["opportunities"]==len(cells), f"{panel} {band} size")
                        if rule["admitted"]:
                            inside = int(((cells>=520)&(cells<=1020)).sum())
                            hits = int((cells!=SILENT).sum())
                            require(inside==rule[band]["inside"] and hits==rule[band]["hit"],
                                    f"{scheme} {panel} {band} totals")
                            if band=="far":
                                require(hits==rule[band]["false_trials"], f"{panel} far")
                            elif band!="middle":
                                require(len(cells)-inside==rule[band]["misses"], f"{panel} misses")
                    require(rule["positive"]["opportunities"]+rule["far"]["opportunities"]+
                            rule["middle"]["opportunities"]==grid["pairs"],"area")
                    for label in ("corners","positive"):
                        region="centers" if label=="positive" else label
                        require(measured["combined_"+label]["first_timely"]==rule[region]["inside"],
                                "native OR "+label)
                    row = dict(rule=RULES[k], admitted=rule["admitted"], passed=rule["success"],
                               misses=rule["positive"]["misses"], centers=rule["centers"]["misses"],
                               positive_size=rule["positive"]["opportunities"],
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
                                      ("vs_Q",raw[k] if raw is not None else None)):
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
    for name,panels in SETS.items():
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
    for i in range(1,29):
        for gain in ("12","16"):
            source = root/f"Q{gain}{i:02d}"
            dest = root/f"W{gain}{i:02d}"
            for file in ("design.txt","paths.tsv","threshold.tsv","trace.tsv","cold.tsv"):
                require((source/file).read_bytes()==(dest/file).read_bytes(),
                        f"{source.name} {dest.name} {file} final response")
            comparisons.append([source.name,dest.name])
    episodes = (growth["probes"]+audit["checked_trials"]+audit["first_checked"]+
                audit["cold_checked"]+fit["totals"]["demonstrations"])
    reused = (sum(r["probes"] for k,r in growth["models"].items() if k in REUSED)
              +audit["legacy_subthreshold"]+audit["legacy_firing"]+controls["reused_models"]
              +fit["totals"]["reused_demonstrations"])
    stats = dict(ok=True,reused=reused,new=episodes-reused,matching_terminal_records=len(comparisons),overlaps=overlaps,near_threshold=boundary,ambiguous_ticks=ambiguous,
                 probe_trials=growth["probes"],episodes=episodes,ticks=episodes*SILENT,
                 grid_pairs=grid["pairs"],cells=len(IDS)*grid["pairs"]*2)
    print(stats)
    with (root/"crosscheck.json").open("x") as f:
        json.dump(dict(stats,groups=groups,totals=totals,learning=learning), f,indent=2,allow_nan=False)
        f.write("\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
