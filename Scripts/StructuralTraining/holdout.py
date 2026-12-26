"""Choose MC10 thresholds on calibration records only. Evaluate in a separate console process."""
import argparse, json, os, subprocess
from collections import defaultdict
from pathlib import Path
from projects import root,demo

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))

def scores(rows):
    groups=defaultdict(list)
    for row in rows:
        if row.get('event') in ('calibration','sweep'):
            groups[row["threshold"]].append(row)
    assert sorted(groups)==[.008,.01,.0115,.012,.014,.016]
    trials=[]
    ids={r['id'] for r in groups[.0115]}
    assert len(ids)==9
    for level,items in sorted(groups.items()):
        assert len(items)==9 and {r['id'] for r in items}==ids
        tp=sum(int(r["class"])-1 in r["native"] for r in items)
        fp=sum(len(r["native"]) for r in items)-tp
        trials.append(dict(threshold=level,tp=tp,fp=fp,tn=18-fp,fn=9-tp,ba=.5*(tp/9+1-fp/18)))
    return trials

def select(rows):
    return max(scores(rows),key=lambda r:(r["ba"],-r["fp"],r["threshold"]))["threshold"]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("build",type=Path)
    parser.add_argument("backend",choices=["Learner","Trainer"])
    parser.add_argument("--probe",default="StructuralSessionProbe.exe")
    args=parser.parse_args()
    build=args.build.resolve()
    out=build/"structural"
    name="MC03"+args.backend
    rows=[json.loads(line) for line in (out/(name+"-matrix.jsonl")).read_text().splitlines()]
    selected=select(rows)
    print("Fixed calibration choice",name,selected,flush=True)
    source=out/(name+"-matrix.panel.json")
    data=json.loads(source.read_text())["dataset"]
    panel=[r for r in data if r["stage"]=="panel"]
    # Encoded Iris 143 duplicates calibration row 102.
    assert len(panel)==29 and not ({r["id"] for r in panel}&{r["id"] for r in data if r["stage"]=="calibration"})
    path=out/(name+"-holdout.jsonl")
    frozen=path.with_suffix(".panel.json")
    frozen.write_text(json.dumps({"dataset":panel}))
    runtime=build/"runtime/Release"
    env=dict(os.environ,PATH=os.pathsep.join(map(str,[runtime,root/"Bin/Platform/Win",qt/"bin",os.environ["PATH"]])),
             NMSDK_STRUCTURAL_PROBE=str(path),NMSDK_PROTOCOL="holdout",NMSDK_PANEL=str(frozen),
             NMSDK_SELECTED_THRESHOLD=str(selected))
    with path.with_suffix(".log").open("wb") as stream:
        subprocess.run([runtime/args.probe,"--config",demo/name/"project.ini"],cwd=runtime,env=env,stdout=stream,
                       stderr=subprocess.STDOUT,check=True,timeout=14400)
    fresh=[json.loads(line) for line in path.read_text().splitlines()]
    assert fresh[-1]["event"]=="passed"
    for key in ["counts","D","S","seconds","steps"]:
        assert rows[1][key]==fresh[1][key]
    assert rows[2]["outputs"]==fresh[2]["outputs"]
    test=[r for r in fresh if r["event"]=="panel"]
    assert len(test)==len(panel) and all(r["threshold"]==selected for r in test)
    print("PASS",name,sum(r["native"]==[int(r["class"])-1] for r in test),"/",len(test))

if __name__=="__main__":
    main()
