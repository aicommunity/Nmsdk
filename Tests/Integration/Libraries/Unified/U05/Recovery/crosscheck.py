"""Tie the U05.10 trajectory to the measured readout and saved group maps."""
from collections import Counter
import json
from pathlib import Path
import sys
import numpy as np
from settings import PANELS, centers
from replay import PRIOR, CASES, IDS, require


def read(path):
    report = json.loads(path.read_text())
    require(report["ok"], str(path))
    return report


def commands(rows):
    # 'rollback_checks' in replay refers to the post-update tests.
    # R also tests at the end of the second probe before the first reset.
    decisions = vector_tests = checks = acks = 0
    values = Counter()
    for row in rows:
        mode = row["mode"]
        history = row["history"]
        for n,h in enumerate(history):
            checks += int(h["check"] >= 0)
            acks += int(h["ack"] >= 0)
            if h["phase"] == "learn":
                values[h["signal"]] += 1
            if mode=="R" and (h["phase"]=="rollback" or
                              (h["phase"]=="probe" and h["check"]==0)):
                decisions += 1
                vector_tests += int(h["next"]==0)
        require(row["checks"]==len(history)-1 and row["signals"]==row["learn"] and
                row["acknowledgments"]==row["zero_signals"] and
                row["rollback_checks"]==row["rollback"], "exchange counts")
    require(decisions==sum(r["rollback"]+1 for r in rows if r["mode"]=="R"), "reset tests")
    return dict(checks=checks, commands=sum(values.values()), values=dict(sorted(values.items())),
                acknowledgments=acks, reset_tests=decisions, reset_path_comparisons=vector_tests)


def link_models(active,terminal):
    require(active["matched_integer"]==active["series"]==392 and not terminal["partial"],"coverage")
    require(set(active["models"])==set(terminal["models"])==set(IDS),"IDs")
    control = read(PRIOR/"steps.json")["models"]
    shift = {}
    for key, scenarios in active["models"].items():
        observation = terminal["models"][key]
        for case, modes in scenarios.items():
            for mode,row in modes.items():
                policy = "C" if mode=="C" and observation["separate"] else "P"
                if case=="steady":
                    end = observation[policy]
                    expected,clock = [p[4] for p in end["paths"]], end["shift"]
                else:
                    old = control[observation["old"]]
                    expected,clock = old["final"],old["offset"]
                require(row["final"]==expected and row["offset"]==clock, key+" endpoint "+case+mode)
                require(row["aligned"] and row["canonical"]==(clock==row["optimal_offset"]),
                        key+" agreement")
                if mode=="P":
                    require(row["demonstrations"]==row["minimum_demonstrations"] and
                            row["edits"]==row["shortest_edits"] and row["reverse_edits"]==0,
                            key+" P minimum")
                if case=="steady" and mode=="C":
                    require(row["wrong_end"]==observation["separate"],key+" C excess")
        result = shift.setdefault(key[1:3], Counter())
        i = int(key[-2:])
        for policy in ("P","C"):
            record = observation[policy] or observation["P"]
            for field in ("trace","back"):
                for j,option in enumerate(("old","k2")):
                    values = record[field]
                    if not values["admitted"][j]:
                        continue
                    a = values["first"][f"shiftP{i}"][j]
                    result[policy+"_"+field+"_"+option] += int(a is not None and 557<=a<=1057)
    return shift


def verify_grid(root, grid, summary):
    names = grid["scenarios"]
    require(len(names)==10 and grid["cells"]==len(IDS)*len(names)*459*419,"cells")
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
                    for name,field in (("source","old"),("P_new_k2","new")):
                        model = grid["models"][k][field]
                        require(np.array_equal(arr[names.index(name)],prior[model][1]),k+name)
                    if not grid["models"][k]["separate"]:
                        require(np.array_equal(arr[2:6],arr[6:]),k+" C alias")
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
                    if name in ("source","P_new_k2"):
                        require(not (misses or far), "baseline")
    return sensitive


def main(root):
    active, terminal, grid, summary = [read(root/(k+".json")) for k in
                                       ("replay","terminal","grid","maps")]
    shift = link_models(active, terminal)
    sensitive = verify_grid(root,grid,summary)
    centers_data = read(Path("domain/centers.json"))
    require(centers_data["samples"]==active["cases"]==56, "center control")
    messages = {case:{m:commands([row[case][m] for row in active["models"].values()])
                      for m in modes} for case,modes in CASES.items()}
    for gain in ("12","16"):
        for panel,values in summary["groups"][gain].items():
            if values["C_new_k2"]["admitted"]<4:
                print("partial C",gain,panel)
    episodes = active["demonstrations"]+terminal["checked_trials"]+terminal["first_checked"]
    stats = dict(ok=True, cases=len(IDS), series=active["series"], episodes=episodes,
                 training=active["demonstrations"], calibration=terminal["checked_trials"],
                 firing=terminal["first_checked"], ticks=1600*episodes, cells=grid["cells"],
                 overlaps=grid["overlaps"], sensitive=len(sensitive), separate=grid["separate"])
    with (root/"crosscheck.json").open("x") as out:
        json.dump(dict(stats,messages=messages,shift=shift,sensitive_points=sensitive),out,indent=2)
        out.write("\n")
    print(stats)


if __name__=="__main__":
    main(Path(sys.argv[1]))
