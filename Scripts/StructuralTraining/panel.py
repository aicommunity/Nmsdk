"""Release panel regression. Use probe.py --gui and --scenarios after building NeuroModeler."""
import argparse
import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
from projects import root, demo

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))

parser = argparse.ArgumentParser()
parser.add_argument("build", type=Path)
parser.add_argument("cases", nargs="*")
parser.add_argument("--windows", action="store_true")
args = parser.parse_args()
build = args.build.resolve()
runtime = build/"runtime/Release"
out = build/"structural"/("panel-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
out.mkdir(parents=True)
print(out, flush=True)
cases = {}
for host in ("standalone", "embedded"):
    for n, (lang, theme) in enumerate([("ru","light"),("en","dark"),("ru","dark"),("en","light")]):
        for i, scale in enumerate((100,125,150,200)):
            cases[f"{host}-{lang}-{theme}-{scale}"] = (host,lang,theme,scale,[920,480,810,400][i],(i+n)%3-1)
results = []
for name in args.cases or cases:
    host,lang,theme,scale,width,side=cases[name]
    case=out/name
    source=case/"StructuralTraining/Learner"
    shutil.copytree(demo/"Learner",source)
    embedded=host=="embedded"
    env=dict(os.environ,STUDY_MANUAL=str(root/"Bin/Help"),PATH=os.pathsep.join(map(str,[runtime,root/"Bin/Platform/Win",qt/"bin",os.environ["PATH"]])),
             QT_PLUGIN_PATH=str(qt/"plugins"),QT_QPA_FONTDIR="C:/Windows/Fonts",
             QT_SCALE_FACTOR=str(scale/100),QT_QPA_PLATFORM="windows" if args.windows else "offscreen",
             NMSDK_TRAINING_LANGUAGE=lang,SC_MODE="cli",SC_COUNT="2",SC_DIR=str(case),
             PANEL_WIDTH=str(width),PANEL_SIDE=str(side),NMSDK_GUI_OUT=str(case),
             NMSDK_TYPE="NNeuronLearner",NMSDK_SCENARIO="panel")
    if scale==150 and theme=="light" and lang=="ru":env["PANEL_SWEEP"]="1"
    if scale==125 and lang=="ru":env["PANEL_KEYS"]="1"
    if theme=="dark":env["PANEL_DARK"]="1"
    if scale==100 and lang=="ru" and theme=="light":env["PANEL_FINISH"]="1"
    if scale in (100,200):env["PANEL_PAGES"]="1"
    exe=os.environ.get("GUI_DRIVER","StructuralGuiProbe.exe") if embedded else os.environ.get("STUDY_DRIVER","ScenarioProbe.exe")
    flags=["--config",str(source/"project.ini")]
    if not embedded:flags+=["--scenario","structural-training"]
    with (case/"driver.log").open("wb") as stream:
        try:
            rc=subprocess.run([runtime/exe,*flags],env=env,cwd=runtime,
                stdout=stream,stderr=subprocess.STDOUT,timeout=140).returncode
        except subprocess.TimeoutExpired:rc=-1
    log=case/("qa.txt" if embedded else "events.txt")
    lines=log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    passed=rc==0 and bool(lines) and lines[-1]=="PASS"
    print(name,rc,lines[-1:] or "no log",flush=True)
    results.append(dict(case=name,platform=env["QT_QPA_PLATFORM"],side=side,passed=passed,rc=rc,events=lines))
    (out/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf8")
    if not passed:break
raise SystemExit(int(not all(r["passed"] for r in results)))
