"""Run automated Qt interactions, capture native widgets and check the archive in a fresh process."""
import shutil, argparse, datetime, json, os, subprocess, time
from pathlib import Path
from projects import root,demo

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))

parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("cases",nargs="*")
parser.add_argument("--windows",action="store_true",help="Use native Qt Windows platform")
args=parser.parse_args()
build=args.build.resolve()
runtime=build/"runtime/Release"
out=build/"structural"/("gui-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
out.mkdir(exist_ok=True,parents=True)
print(out,flush=True)
cases={
 "smoke":("Learner","smoke",1366,768,1,"ru"),
 "series":("Learner","series",1366,768,1,"ru"),
 "repeat":("Learner","repeat",1366,768,1,"ru"),
 "docked":("Learner","host",1366,768,1,"ru"),
 "narrow":("Learner","geometry",1120,640,1,"ru"),
 "medium":("MC03Learner","open",1920,1080,1.25,"ru"),
 "large":("MC04Trainer","open",2560,1440,1.5,"en"),
 "compare":("Learner","compare",1366,768,1,"en"),
 "cancel":("Learner","cancel",1366,768,1,"ru"),
 "trainer":("Trainer","test",1920,1080,1.25,"ru"),
 "mc":("MC01Learner","test",1366,768,1,"ru"),
 "spike":("SpikeLearner","test",1366,768,1,"en"),
 "legacy":("MC02Trainer","open",1366,768,1,"ru"),
 "menu":("Learner","menu",1366,768,1,"ru"),
 "pca":("PCAReplay","open",1366,768,1,"ru"),
}
results=[]
selected=args.cases or list(cases)
cases["research"]=("Learner","research",1366,768,1,"ru")
cases["research-native"]=cases["research"]
cases["repeat-host"]=("Learner","repeat-host",1366,768,1,"ru")
for name in selected:
    folder,scenario,w,h,dpi,lang=cases[name]
    case=out/name
    case.mkdir()
    model="NClassifier" if folder.startswith("MC") else "NSpikeClassifier" if folder.startswith("Spike") else "NPCAClassifier" if folder=="PCAReplay" else "NNeuron"+folder
    env=dict(os.environ,PATH=os.pathsep.join(map(str,[runtime,root/"Bin/Platform/Win",qt/"bin",os.environ["PATH"]])),
             QT_PLUGIN_PATH=str(qt/"plugins"),QT_QPA_FONTDIR="C:/Windows/Fonts",
             QT_SCALE_FACTOR=str(dpi),QT_QPA_PLATFORM="windows" if args.windows or name in ("menu","research-native") else "offscreen",
             NMSDK_GUI_OUT=str(case),NMSDK_TYPE=model,NMSDK_SCENARIO=scenario,NMSDK_TRAINING_LANGUAGE=lang,
             NMSDK_WIDTH=str(round(w/dpi)),NMSDK_HEIGHT=str(round(h/dpi)))
    config=case/"StructuralTraining"/folder/"project.ini"
    shutil.copytree(demo/folder,config.parent)
    if scenario=="menu":
        shutil.copytree(demo/"MC03Learner",case/"StructuralTraining/MC03Learner")
    if folder=="PCAReplay":
        shutil.copytree(demo/folder,case/"PCAReplay")
        config=case/"PCAReplay/Project.ini"
    def run(exe,cfg,log):
        with (case/log).open("wb") as file:
            return subprocess.run([runtime/exe,"--config",cfg],cwd=runtime,env=env,stdout=file,stderr=subprocess.STDOUT,timeout=1800).returncode
    t=time.monotonic()
    print("start",name,flush=True)
    rc=run(os.environ.get("GUI_DRIVER","StructuralGuiProbe.exe"),config,"gui.log")
    log=case/"qa.txt"
    report=log.read_text(encoding="utf-8").splitlines() if log.exists() else ["no event log"]
    ok=not rc and report[-1]=="PASS"
    if ok and (case/"archive").is_dir():
        env.update(NMSDK_STRUCTURAL_PROBE=str(case/"replay.jsonl"),NMSDK_PROTOCOL="replay")
        rc=run("StructuralSessionProbeDiagnostic.exe",case/"archive/final/project.ini","replay.log")
        ok=not rc
        if ok:
            replay=[json.loads(line) for line in (case/"replay.jsonl").read_text().splitlines()]
            archived=json.loads((case/"archive/experiment.json").read_text(encoding="utf8"))
            ok=(replay[0]["D"]==archived["final"]["lengths"] and not replay[0]["training"]
                and abs(replay[0]["threshold"]-archived["settings"]["threshold"])<1e-10)
    result=dict(name=name,component=model,width=w,height=h,scale=dpi,language=lang,platform=env["QT_QPA_PLATFORM"],
                seconds=round(time.monotonic()-t,2),rc=rc,passed=ok,log=report)
    results.append(result)
    (out/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
    print(name,rc,ok,report[-1],flush=True)
raise SystemExit(int(not all(x["passed"] for x in results)))
