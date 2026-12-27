"""Run scenario acceptance with a Release driver in the existing build tree."""
import argparse, datetime, json, os, shutil, subprocess
from pathlib import Path
from projects import root,demo

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))
parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("cases",nargs="*")
parser.add_argument("--windows",action="store_true")
args=parser.parse_args()
build=args.build.resolve()
runtime=build/"runtime/Release"
out=build/"structural"/("sc-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
out.mkdir(exist_ok=True,parents=True)
print(out,flush=True)
cases={"default":(2,1),"roundtrip":(2,1),"legacy":(2,1),"wizard":(2,1),"designer":(2,1),"dark":(4,1.25),"large":(8,1.5),"compact":(2,2),
       "cli":(2,1),"config":(2,1),"remember":(2,1),"auto":(2,1)}
projects={"cli":"MC03Learner","mcTrainer":"MC03Trainer","spikeLearner":"SpikeLearner","spikeTrainer":"SpikeTrainer","pca":"PCAReplay"}
cases.update({key:(2,1) for key in projects})
cases.update(third=(3,1),missing=(2,1))
results=[]
selected=list(args.cases or cases)
for case,required in [("legacy","roundtrip"),("auto","remember")]:
    if case in selected and required not in selected[:selected.index(case)]:
        selected.insert(selected.index(case),required)
for case in selected:
    folder=out/case
    folder.mkdir()
    (folder/"StructuralTraining").mkdir()
    n,scale=cases[case]
    n=max(n,3)
    env=dict(os.environ,PATH=os.pathsep.join(map(str,[runtime,root/"Bin/Platform/Win",qt/"bin",os.environ["PATH"]])),
             QT_PLUGIN_PATH=str(qt/"plugins"),QT_QPA_FONTDIR="C:/Windows/Fonts",
             QT_SCALE_FACTOR=str(scale),QT_QPA_PLATFORM="windows" if args.windows or case in ("roundtrip","wizard","missing","pca","legacy") else "offscreen",
             NMSDK_TRAINING_LANGUAGE="en" if case=="large" else "ru",SC_MODE="cli" if case in projects else case,SC_PROJECT=projects.get(case,""),SC_COUNT=str(n),SC_DIR=str(folder),NMSDK_LAB_HOME=str(folder/"Lab"),NMSDK_LAB_ASSETS=str(root/"Bin/Configs/NeuronLab"))
    for name in {"Learner","Trainer",projects.get(case,"MC03Learner")}:
        if case!="missing":shutil.copytree(demo/name,folder/"StructuralTraining"/name)
    flags=["--select-scenario"]
    if case in ("default","auto"):flags=[]
    if case=="legacy":
        source=next((out/"roundtrip").rglob("experiment.json")).parent
        shutil.copytree(source,folder/"legacy")
        (folder/"legacy/final/Interface.xml").write_text("<Interface />\n",encoding="utf-8")
    if case=="config" or case in projects:
        flags=["--config",str(folder/"StructuralTraining"/projects.get(case,"MC03Learner")/"project.ini")]
        if case in projects:flags.extend(["--scenario","structural-training"])
    print("start",case,flush=True)
    with (folder/"driver.log").open("wb") as stream:
        try:
            rc=subprocess.run([runtime/"ScenarioProbe.exe",*flags],env=env,cwd=runtime,
                stdout=stream,stderr=subprocess.STDOUT,timeout=180).returncode
        except subprocess.TimeoutExpired:rc=-1
    log=folder/"events.txt"
    events=log.read_text(encoding="utf-8").replace(folder.as_posix(),"<case>").splitlines() if log.exists() else ["no events"]
    good=rc==0 and events[-1]=="PASS"
    print(case,rc,events[-1],flush=True)
    results.append(dict(case=case,scale=scale,cards=n,platform=env["QT_QPA_PLATFORM"],passed=good,rc=rc,events=events))
    (out/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
    if not good:break
raise SystemExit(int(not all(r["passed"] for r in results)))
